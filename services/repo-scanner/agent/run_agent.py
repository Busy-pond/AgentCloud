"""
run_agent.py
------------
RunAgent: takes a sandbox with a cloned repository and drives the full
"make it run" loop autonomously.

Sequence
--------
1. Run the analyzer to understand the repo shape.
2. Call detect_commands() to get build + start commands.
3. Execute build steps. If one fails, enter the repair loop.
4. Execute the start command with the health-window pattern.
5. If alive -> success.  If dead -> enter repair loop.
6. Repair loop: give the model the full error context, let it use tools
   to patch files, then re-run the failing step.  Repeat up to
   MAX_REPAIR_CYCLES per failing step.
7. Return a RunResult that is honest about whether it worked, plus a
   full tool-call audit log.

Design notes
------------
* RunAgent does NOT subclass RemediationAgent — it owns a different goal.
  RemediationAgent fixes pre-classified Dockerfile/env issues; RunAgent
  owns the entire "make this run" lifecycle starting from scratch.

* The repair prompt follows the mini-SWE-agent pattern: always give the
  model a concrete next action to take ("run this command and check its
  output"), not vague instructions.

* Before the first repair turn we inject the top-3 most-relevant files
  (entry point + dependency manifest + error-adjacent file) directly into
  the prompt so the model spends fewer tool calls on discovery.  This is
  the SWE-Explore-Bench "file context budget" idea.
"""
from __future__ import annotations

import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Callable

# Bootstrap sys.path for standalone execution and test imports
_HERE = Path(__file__).resolve().parent
_AGENT_ROOT = _HERE.parent
_DOCKER_TESTER_SRC = _AGENT_ROOT.parent.parent / "docker-tester" / "src"

for _p in (_AGENT_ROOT, _DOCKER_TESTER_SRC):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from agent.llm_providers import get_provider, ProviderAdapter
from agent.sandbox_tools import SandboxTools, SandboxToolError
from agent.models import ToolCallLog
from runner.runner import RunResult, StepResult, RepoRunner, detect_commands

logger = logging.getLogger("agentcloud.agent.run_agent")

# ---------------------------------------------------------------------------
# Limits  (tuned for qwen2.5-coder:7b context window)
# ---------------------------------------------------------------------------

MAX_REPAIR_CYCLES: int = 3     # per failing step
MAX_TOOL_CALLS_PER_REPAIR: int = 25
HEALTH_WINDOW_SECONDS: int = 8


# ---------------------------------------------------------------------------
# System prompt  (mini-SWE-agent style: concrete next actions, no vagueness)
# ---------------------------------------------------------------------------

RUN_AGENT_SYSTEM_PROMPT = """\
You are the AgentCloud Run Agent — an expert DevOps engineer operating inside
an isolated Docker sandbox.  The sandbox working directory is
/workspace/repository.

## Your sole goal
Make the repository build and start successfully.

## Operating rules
1. Read before you write.
   Use read_file() or search_files() to understand a file before changing it.

2. After every file change, re-run EXACTLY the command that failed to confirm
   the fix.  Do not skip this step.

3. If a Python dependency is missing, add it to requirements.txt and then run
   pip install -r requirements.txt.  Do not pip install directly.
   For Node, add to package.json and run npm install.

4. Never hallucinate credentials, secrets, or database connection strings.
   If the repo genuinely requires a secret to start, stop and explain clearly
   what the user must set.

5. Stay focused — do not refactor code that is not causing the failure.

6. When you believe the problem is fixed, call run_command with the original
   failing command to confirm before stopping.

7. Server start commands never exit on their own.  Confirm them with a short
   timeout, e.g. run_command(command="python app.py", timeout=10).  If it is
   still running when the timeout hits, the server started successfully.

## Tool reference
list_files(path)                     List directory contents (max depth 2)
read_file(path, max_lines=500)       Read a file
search_files(pattern, file_pattern)  Grep across the repo
write_file(path, content)            Create or fully overwrite a file
modify_file(path, target, replace)   Replace the first occurrence of a string
delete_file(path)                    Remove a file
run_command(command, timeout=60)     Run a shell command in /workspace/repository
git_diff()                           Show all changes made so far
run_analyzer()                       Re-run the readiness analyzer
"""


# ---------------------------------------------------------------------------
# Entry-point helpers
# ---------------------------------------------------------------------------

def _build_initial_context(tools: SandboxTools, failed_command: str,
                           failed_step: StepResult, run_result: RunResult) -> str:
    """
    Build the first-turn user prompt using the SWE-Explore-Bench pre-pass idea:
    inject the top few relevant files into the prompt so the model starts with
    concrete context instead of wasting tool calls on directory listing.

    Files injected (best-effort, silently skipped if not found):
        1. Entry-point file most likely related to the failure
        2. Dependency manifest (requirements.txt / package.json / go.mod)
        3. Any file mentioned in the error traceback
    """
    lines = [
        "The following command failed and you must fix it:",
        "",
        f"  Command : {failed_command}",
        f"  Exit code: {failed_step.exit_code}",
        "",
        "STDOUT (last 800 chars):",
        failed_step.stdout[-800:] or "(empty)",
        "",
        "STDERR (last 800 chars):",
        failed_step.stderr[-800:] or "(empty)",
        "",
        "Repository context:",
        run_result.to_agent_context(),
        "",
    ]

    # Pre-pass: inject relevant files to save discovery tool calls
    _inject_relevant_files(tools, failed_step, lines)

    lines += [
        "",
        "Instructions:",
        "1. Read the relevant files above (or use read_file / search_files if you need more).",
        "2. Identify the root cause of the failure.",
        "3. Fix it by writing or modifying the appropriate file(s).",
        f"4. Confirm the fix by calling: run_command(command={failed_command!r})",
    ]
    return "\n".join(lines)


def _inject_relevant_files(tools: SandboxTools, failed_step: StepResult,
                           lines: list[str]) -> None:
    """Best-effort: read up to 3 relevant files and append them to lines."""
    candidates: list[str] = []

    # 1. Dependency manifests are almost always involved in build failures
    for manifest in ("requirements.txt", "package.json", "go.mod",
                     "Cargo.toml", "pom.xml", "Gemfile"):
        candidates.append(manifest)

    # 2. Common entry points
    for entry in ("app.py", "main.py", "server.py", "index.js",
                  "server.js", "main.go", "main.rs"):
        candidates.append(entry)

    # 3. Files mentioned in the stderr traceback (first .py/.js file reference)
    stderr = failed_step.stderr or ""
    import re
    for match in re.findall(r'["\']?(\w[\w/.-]*\.(py|js|ts|go|rs|rb))["\']?', stderr):
        candidates.append(match[0])

    injected = 0
    seen: set[str] = set()
    for path in candidates:
        if path in seen or injected >= 3:
            break
        seen.add(path)
        try:
            content = tools.read_file(path, max_lines=60)
            lines.append(f"\n--- {path} ---")
            lines.append(content)
            injected += 1
        except Exception:
            pass  # silently skip if file doesn't exist


# ---------------------------------------------------------------------------
# Main class
# ---------------------------------------------------------------------------

class RunAgent:
    """
    Autonomous "make this repository run" agent.

    Parameters
    ----------
    sandbox_id : str
        ID of an already-provisioned Docker sandbox containing the cloned
        repository at /workspace/repository.
    health_window : int
        Seconds to hold the start command before declaring the app healthy.
    """

    def __init__(self, sandbox_id: str,
                 health_window: int = HEALTH_WINDOW_SECONDS) -> None:
        self.sandbox_id = sandbox_id
        self.tools = SandboxTools(sandbox_id)
        self._runner = RepoRunner(self.tools, health_window=health_window)
        self._provider: ProviderAdapter | None = get_provider()
        self._tool_log: list[ToolCallLog] = []
        self._seq = 0

        if self._provider is None:
            logger.warning(
                "[RunAgent] No LLM provider configured — repair loops will "
                "be skipped (dry-run mode)."
            )
        else:
            logger.info("[RunAgent] Provider: %s", self._provider.__class__.__name__)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self) -> RunResult:
        """
        Full autonomous loop: analyze -> build -> start -> health check,
        with LLM-powered repair on any failure.

        Returns
        -------
        RunResult
            result.succeeded is True only when the application process
            survives the full health window.  Always inspect
            result.error_summary for a human-readable failure description.
        """
        # ── 1. Analyze ─────────────────────────────────────────────────
        logger.info("[RunAgent] Analyzing sandbox %s", self.sandbox_id)
        try:
            analysis = self.tools.run_analyzer()
        except SandboxToolError as exc:
            result = RunResult(
                analysis={}, build_steps=[], start_step=None,
                error_summary=f"Analyzer failed: {exc}",
            )
            self._record_trace(result)
            return result

        build_cmds, start_cmd = detect_commands(analysis)
        logger.info("[RunAgent] build_cmds=%s  start_cmd=%r", build_cmds, start_cmd)

        if not start_cmd:
            result = RunResult(
                analysis=analysis, build_steps=[], start_step=None,
                health_ok=False,
                error_summary=(
                    "Could not determine the start command from the repository. "
                    "Add a Procfile, a package.json 'start' script, or a clearly "
                    "named entry point (app.py, main.py, index.js)."
                ),
            )
            self._record_trace(result)
            return result

        # ── 2. Build steps (with per-step repair) ──────────────────────
        build_steps: list[StepResult] = []
        for cmd in build_cmds:
            step = self._runner._exec_timed(cmd, timeout=300)
            build_steps.append(step)

            if not step.succeeded:
                logger.warning("[RunAgent] Build step failed: %s", cmd)
                partial = RunResult(analysis=analysis, build_steps=build_steps,
                                    start_step=None)
                step = self._repair_and_retry(cmd, step, partial, timeout=300)
                build_steps.append(step)

                if not step.succeeded:
                    result = RunResult(
                        analysis=analysis, build_steps=build_steps, start_step=None,
                        health_ok=False,
                        error_summary=(
                            f"Build step failed after {MAX_REPAIR_CYCLES} "
                            f"repair attempt(s): {cmd!r}"
                        ),
                    )
                    self._record_trace(result)
                    return result

        # ── 3. Start the application ────────────────────────────────────
        start_step = self._runner._run_start_step(start_cmd)
        health_ok = start_step.succeeded

        if not health_ok:
            logger.warning("[RunAgent] Start step failed, entering repair loop")
            partial = RunResult(analysis=analysis, build_steps=build_steps,
                                start_step=start_step)
            start_step = self._repair_and_retry(
                start_cmd, start_step, partial,
                retry=lambda: self._runner._run_start_step(start_cmd),
            )
            health_ok = start_step.succeeded

        error_summary = ""
        if not health_ok:
            if start_step.timed_out:
                error_summary = "Start command timed out (process hung at startup)"
            else:
                error_summary = (
                    f"Application exited immediately "
                    f"(exit_code={start_step.exit_code})"
                )

        result = RunResult(
            analysis=analysis,
            build_steps=build_steps,
            start_step=start_step,
            health_ok=health_ok,
            error_summary=error_summary,
        )
        self._record_trace(result)
        return result

    # ------------------------------------------------------------------
    # Repair loop
    # ------------------------------------------------------------------

    def _repair_and_retry(
        self,
        failed_command: str,
        failed_step: StepResult,
        partial_result: RunResult,
        timeout: int = 120,
        retry: Callable[[], StepResult] | None = None,
    ) -> StepResult:
        """
        Give the LLM the structured error context and let it make tool
        calls to fix the repository.  Re-runs the failing command after
        each repair cycle.

        Returns the StepResult of the LAST retry attempt.  ``retry``
        overrides how the command is re-run (the start step uses the
        health-window check, where a timeout means healthy).
        """
        if self._provider is None:
            logger.info("[RunAgent] No provider — skipping repair for %r", failed_command)
            return failed_step

        user_prompt = _build_initial_context(
            self.tools, failed_command, failed_step, partial_result
        )

        logger.info("[RunAgent] Starting repair for: %s", failed_command)
        function_calls = self._provider.send_message(
            user_prompt, RUN_AGENT_SYSTEM_PROMPT
        )
        tool_call_count = 0

        for cycle in range(MAX_REPAIR_CYCLES):
            if not function_calls:
                logger.info("[RunAgent] Model stopped calling tools after cycle %d", cycle)
                break
            if tool_call_count >= MAX_TOOL_CALLS_PER_REPAIR:
                logger.warning("[RunAgent] Tool-call budget exhausted (%d calls)",
                               tool_call_count)
                break

            tool_results: list[dict] = []
            for fc in function_calls:
                tool_call_count += 1
                result_str, success = self._dispatch(fc.name, fc.args)
                tool_results.append({
                    "id": fc.id,
                    "name": fc.name,
                    "result": result_str,
                })

            function_calls = self._provider.send_tool_results(tool_results)

        # Re-run the original failing command after all repair cycles
        logger.info("[RunAgent] Re-running after repair: %s", failed_command)
        if retry is not None:
            return retry()
        return self._runner._exec_timed(failed_command, timeout=timeout)

    # ------------------------------------------------------------------
    # Tool dispatcher  (mirrors RemediationAgent._dispatch_tool exactly)
    # ------------------------------------------------------------------

    def _dispatch(self, name: str, args: dict) -> tuple[str, bool]:
        """Execute one tool call and append to self._tool_log."""
        self._seq += 1
        summary = ""
        try:
            if name == "list_files":
                res = self.tools.list_files(args.get("path", "."))
                summary = f"Listed {len(res)} entries"
                result = json.dumps(res)
            elif name == "read_file":
                result = self.tools.read_file(args["path"], args.get("max_lines", 500))
                summary = f"Read {len(result.splitlines())} lines from {args['path']}"
            elif name == "search_files":
                res = self.tools.search_files(
                    args["pattern"], args.get("file_pattern", "*"))
                summary = f"Found {len(res)} matches"
                result = json.dumps(res)
            elif name == "write_file":
                self.tools.write_file(args["path"], args["content"])
                summary = f"Wrote {args['path']}"
                result = "true"
            elif name == "modify_file":
                self.tools.modify_file(
                    args["path"], args["target"], args["replacement"])
                summary = f"Modified {args['path']}"
                result = "true"
            elif name == "delete_file":
                self.tools.delete_file(args["path"])
                summary = f"Deleted {args['path']}"
                result = "true"
            elif name == "run_command":
                timeout = min(int(args.get("timeout", 60)), 120)
                try:
                    res = self.tools.run_command(args["command"], timeout)
                except SandboxToolError as exc:
                    if "timed out" not in str(exc).lower():
                        raise
                    # A server that is still running when the timeout hits
                    # has started successfully -- tell the model so.
                    summary = f"Still running after {timeout}s"
                    result = (
                        f"The command was still running after {timeout}s and "
                        "was stopped. For a server start command this means "
                        "it STARTED SUCCESSFULLY -- the fix worked."
                    )
                else:
                    summary = f"Command exit={res['returncode']}"
                    result = json.dumps(res)
            elif name == "git_diff":
                result = self.tools.git_diff()
                summary = f"Diff: {len(result.splitlines())} lines"
            elif name == "run_analyzer":
                res = self.tools.run_analyzer()
                summary = f"Analyzer ready={res.get('readiness', {}).get('deployment_ready', '?')}"
                result = json.dumps(res)
            else:
                result = f"Unknown tool: {name}"
                summary = "unknown tool"
                self._tool_log.append(ToolCallLog(
                    sequence=self._seq, tool_name=name,
                    arguments=args, result_summary=summary, success=False))
                return result, False

            self._tool_log.append(ToolCallLog(
                sequence=self._seq, tool_name=name,
                arguments=args, result_summary=summary, success=True))
            return result, True

        except Exception as exc:
            err = str(exc)
            logger.warning("[RunAgent] Tool %r failed: %s", name, err)
            self._tool_log.append(ToolCallLog(
                sequence=self._seq, tool_name=name,
                arguments=args, result_summary=f"ERROR: {err[:200]}", success=False))
            return f"Tool error: {err}", False

    # ------------------------------------------------------------------
    # Trace helper
    # ------------------------------------------------------------------

    def _record_trace(self, result: RunResult) -> None:
        """Non-fatal: write a trace record after every run."""
        try:
            from agent.trace_recorder import record as _record_trace
            diff = self.tools.git_diff()
            _record_trace(self.sandbox_id, result, self._tool_log, diff)
        except Exception as exc:
            logger.warning("[RunAgent] Trace recording failed (non-fatal): %s", exc)
