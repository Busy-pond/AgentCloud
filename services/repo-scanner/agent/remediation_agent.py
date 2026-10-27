"""
remediation_agent.py
--------------------
The AI Remediation Agent — Phase 3 of the AgentCloud pipeline.

Migrated to google-genai (new SDK) from deprecated google-generativeai.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

try:
    from google import genai
    from google.genai import types as genai_types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False

from .sandbox_tools import SandboxTools, SandboxToolError
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .models import (
    RemediationResult,
    RemediationStatus,
    ToolCallLog,
    UserActionRequest,
)

logger = logging.getLogger("agentcloud.agent.remediation")


# ---------------------------------------------------------------------------
# Gemini tool declarations (google-genai SDK style)
# ---------------------------------------------------------------------------

def _build_tools() -> "list | None":
    """Build the tool list using the new google-genai types. Returns None if SDK not available."""
    if not GENAI_AVAILABLE:
        return None
    Schema = genai_types.Schema
    Type = genai_types.Type
    FunctionDeclaration = genai_types.FunctionDeclaration
    Tool = genai_types.Tool

    def obj(*props: tuple[str, str, str]) -> Schema:
        """Helper: create an OBJECT schema with named (name, type, description) properties."""
        return Schema(
            type=Type.OBJECT,
            properties={name: Schema(type=getattr(Type, typ), description=desc)
                         for name, typ, desc in props}
        )

    return [
        Tool(function_declarations=[
            FunctionDeclaration(
                name="list_files",
                description="List directory entries inside /workspace/repository. Returns a flat list of relative paths.",
                parameters=obj(("path", "STRING", "Relative path inside the workspace to list. Defaults to '.'")),
            ),
            FunctionDeclaration(
                name="read_file",
                description="Read the content of a file inside the sandbox workspace.",
                parameters=obj(
                    ("path", "STRING", "Relative path to the file inside the workspace."),
                    ("max_lines", "INTEGER", "Maximum number of lines to read. Default 500."),
                ),
            ),
            FunctionDeclaration(
                name="search_files",
                description="Search for a regex pattern across files in the workspace.",
                parameters=obj(
                    ("pattern", "STRING", "Regex pattern to search for."),
                    ("file_pattern", "STRING", "Glob file pattern to restrict search. Default '*'."),
                ),
            ),
            FunctionDeclaration(
                name="write_file",
                description="Create or overwrite a file inside the sandbox workspace.",
                parameters=obj(
                    ("path", "STRING", "Relative path of the file to write."),
                    ("content", "STRING", "Full content to write into the file."),
                ),
            ),
            FunctionDeclaration(
                name="modify_file",
                description="Replace the first occurrence of a target string with a replacement string in a file.",
                parameters=obj(
                    ("path", "STRING", "Relative path to the file."),
                    ("target", "STRING", "Exact string to find and replace."),
                    ("replacement", "STRING", "String to replace the target with."),
                ),
            ),
            FunctionDeclaration(
                name="delete_file",
                description="Delete a file from the sandbox workspace.",
                parameters=obj(("path", "STRING", "Relative path of the file to delete.")),
            ),
            FunctionDeclaration(
                name="run_command",
                description=(
                    "Run ONE command in the repository directory. No shell operators (; | & > $). "
                    "Allowed binaries: ls, cat, grep, find, python, python3, node, npm, pip, git. "
                    "The sandbox has no network access."
                ),
                parameters=obj(
                    ("command", "STRING", "Command line to execute, e.g. 'python -m compileall app'."),
                    ("timeout", "INTEGER", "Timeout in seconds. Default 60."),
                ),
            ),
            FunctionDeclaration(
                name="git_diff",
                description="Return a unified diff of all changes made so far in the sandbox workspace.",
                parameters=Schema(type=Type.OBJECT, properties={}),
            ),
            FunctionDeclaration(
                name="run_analyzer",
                description="Re-run the AgentCloud Deployment Readiness Analyzer. ALWAYS call this as your final action.",
                parameters=Schema(type=Type.OBJECT, properties={}),
            ),
        ])
    ]


# Maximum total tool calls per attempt to prevent runaway loops
MAX_TOOL_CALLS_PER_ATTEMPT = 40
# Circuit breaker: max remediation attempts
MAX_ATTEMPTS = 3


class RemediationUnavailableError(RuntimeError):
    """Raised when a real LLM run is required but Gemini is not configured."""


class RemediationAgent:
    """
    AI Remediation Agent using Google Gemini with native function calling.

    Operates through a strict tool interface — all mutations happen inside
    the sandboxed Docker container via SandboxTools.
    Uses the new google-genai SDK (not deprecated google-generativeai).
    """

    def __init__(self, sandbox_id: str, tools: SandboxTools | None = None, require_llm: bool = False):
        self.sandbox_id = sandbox_id
        self.tools = tools or SandboxTools(sandbox_id)
        self._tool_call_log: list[ToolCallLog] = []
        self._call_sequence = 0
        self._client = None
        self._tools = None
        self._model_name = "gemini-2.5-flash"

        if GENAI_AVAILABLE:
            api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            if api_key:
                self._client = genai.Client(api_key=api_key)
                self._tools = _build_tools()
                logger.info("Gemini client initialized with model: %s", self._model_name)
            else:
                logger.warning("No GEMINI_API_KEY set — agent will run in dry-run mode.")
        else:
            logger.warning("google-genai not installed — agent will run in dry-run mode.")

        if require_llm and self._client is None:
            raise RemediationUnavailableError(
                "AI remediation requires GEMINI_API_KEY and the google-genai package; refusing to dry-run."
            )

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def run(
        self,
        issues: list[dict[str, Any]],
        analysis: dict[str, Any],
        attempt: int = 1,
    ) -> RemediationResult:
        """
        Run the remediation agent for one attempt.

        Parameters
        ----------
        issues      List of ReadinessIssue dicts (all issues from Phase 2).
        analysis    Full DeploymentReadinessAnalysis.model_dump() output.
        attempt     Current attempt number (1–3).
        """
        # 1. Separate agent-resolvable from user-blocked issues
        agent_issues = [i for i in issues if i.get("resolution", {}).get("agent_allowed", False)]
        blocked_issues = [i for i in issues if not i.get("resolution", {}).get("agent_allowed", False)]

        # Compile UserActionRequests for blocked issues
        user_actions = [
            UserActionRequest(
                issue_id=i["id"],
                message=i["message"],
                actions=i.get("resolution", {}).get("actions", []),
                description=i.get("resolution", {}).get("description"),
            )
            for i in blocked_issues
        ]

        if not agent_issues:
            # Nothing for the agent to do — only user-blocked issues
            return RemediationResult(
                sandbox_id=self.sandbox_id,
                status=RemediationStatus.BLOCKED_BY_USER,
                attempt=attempt,
                issues_skipped=[i["id"] for i in blocked_issues],
                user_actions=user_actions,
                tool_calls=[],
            )

        logger.info(
            "[Attempt %d] Starting remediation for %d agent-resolvable issues, %d user-blocked.",
            attempt, len(agent_issues), len(blocked_issues)
        )

        # 2. Run the agent loop (LLM or dry-run)
        if self._client is not None:
            post_analysis, resolved_ids, files_changed, diff = self._run_llm_loop(
                agent_issues, analysis
            )
        else:
            # Dry-run mode: simulate what the agent would do
            post_analysis, resolved_ids, files_changed, diff = self._dry_run(
                agent_issues, analysis
            )

        # 3. Determine final status
        remaining_blocking = 0
        if post_analysis:
            remaining_blocking = post_analysis.get("readiness", {}).get("blocking_count", 0)

        status = (
            RemediationStatus.COMPLETED
            if remaining_blocking == 0
            else RemediationStatus.RUNNING  # More work needed
        )

        if user_actions and status == RemediationStatus.COMPLETED:
            status = RemediationStatus.BLOCKED_BY_USER

        return RemediationResult(
            sandbox_id=self.sandbox_id,
            status=status,
            attempt=attempt,
            issues_resolved=resolved_ids,
            issues_skipped=[i["id"] for i in blocked_issues],
            user_actions=user_actions,
            tool_calls=self._tool_call_log,
            files_changed=files_changed,
            git_diff=diff,
            post_analysis=post_analysis,
        )

    # ------------------------------------------------------------------
    # LLM function-calling loop
    # ------------------------------------------------------------------

    def _run_llm_loop(
        self,
        agent_issues: list[dict[str, Any]],
        analysis: dict[str, Any],
    ) -> tuple[dict | None, list[str], list[str], str]:
        """
        Execute the Gemini function-calling loop (new google-genai SDK).
        """
        user_prompt = build_user_prompt(agent_issues, analysis)
        files_changed: list[str] = []
        tool_call_count = 0
        post_analysis: dict | None = None

        # New SDK: create a chat session
        chat = self._client.chats.create(
            model=self._model_name,
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=self._tools,
            ),
        )

        response = chat.send_message(user_prompt)

        while tool_call_count < MAX_TOOL_CALLS_PER_ATTEMPT:
            # New SDK: function calls are in response.function_calls
            function_calls = response.function_calls

            if not function_calls:
                # Model returned a text response — we're done
                break

            # Execute each tool call and collect results
            tool_results = []
            for fc in function_calls:
                tool_call_count += 1
                self._call_sequence += 1
                name = fc.name
                args = dict(fc.args) if fc.args else {}

                result, success = self._dispatch_tool(name, args)

                # Track file changes
                if name == "write_file" and success:
                    path = args.get("path", "")
                    if path and path not in files_changed:
                        files_changed.append(path)
                elif name == "modify_file" and success:
                    path = args.get("path", "")
                    if path and path not in files_changed:
                        files_changed.append(path)
                elif name == "delete_file" and success:
                    path = args.get("path", "")
                    if path and path not in files_changed:
                        files_changed.append(f"[DELETED] {path}")

                # Capture post-analysis if it was the analyzer tool
                if name == "run_analyzer" and success:
                    try:
                        post_analysis = json.loads(result) if isinstance(result, str) else result
                    except Exception:
                        pass

                # New SDK: use genai_types.Part.from_function_response
                tool_results.append(
                    genai_types.Part.from_function_response(
                        name=name,
                        response={"result": str(result) if not isinstance(result, str) else result},
                    )
                )

            # Send tool results back to the model
            response = chat.send_message(tool_results)

        diff = self._get_final_diff()
        resolved_ids = [i["id"] for i in agent_issues]
        return post_analysis, resolved_ids, files_changed, diff

    # ------------------------------------------------------------------
    # Dry-run fallback (no API key)
    # ------------------------------------------------------------------

    def _dry_run(
        self,
        agent_issues: list[dict[str, Any]],
        analysis: dict[str, Any],
    ) -> tuple[dict | None, list[str], list[str], str]:
        """
        Simulate what the agent would do without calling the LLM.
        This is used for testing / when no API key is configured.
        Records simulated tool calls in the log.
        """
        logger.info("[DRY-RUN] Simulating remediation for issues: %s",
                    [i["id"] for i in agent_issues])

        self._call_sequence += 1
        self._tool_call_log.append(ToolCallLog(
            sequence=self._call_sequence,
            tool_name="list_files",
            arguments={"path": "."},
            result_summary="[DRY-RUN] Would list workspace files",
            success=True,
        ))

        for issue in agent_issues:
            issue_id = issue["id"]
            target_path = issue.get("resolution", {}).get("target_path", "Dockerfile")
            self._call_sequence += 1
            self._tool_call_log.append(ToolCallLog(
                sequence=self._call_sequence,
                tool_name="write_file",
                arguments={"path": target_path, "content": f"# Auto-generated for {issue_id}"},
                result_summary=f"[DRY-RUN] Would write {target_path}",
                success=True,
            ))

        self._call_sequence += 1
        self._tool_call_log.append(ToolCallLog(
            sequence=self._call_sequence,
            tool_name="run_analyzer",
            arguments={},
            result_summary="[DRY-RUN] Would re-run analyzer",
            success=True,
        ))

        resolved_ids = [i["id"] for i in agent_issues]
        return None, resolved_ids, [i.get("resolution", {}).get("target_path", "") for i in agent_issues], ""

    # ------------------------------------------------------------------
    # Tool dispatcher
    # ------------------------------------------------------------------

    def _dispatch_tool(self, name: str, args: dict[str, Any]) -> tuple[Any, bool]:
        """Execute a named tool with arguments. Returns (result, success)."""
        try:
            if name == "list_files":
                result = self.tools.list_files(args.get("path", "."))
                summary = f"Listed {len(result)} entries"
            elif name == "read_file":
                result = self.tools.read_file(args["path"], args.get("max_lines", 500))
                summary = f"Read {len(result.splitlines())} lines from {args['path']}"
            elif name == "search_files":
                result = self.tools.search_files(args["pattern"], args.get("file_pattern", "*"))
                summary = f"Found {len(result)} matches"
                result = json.dumps(result)
            elif name == "write_file":
                result = self.tools.write_file(args["path"], args["content"])
                summary = f"Wrote {args['path']}"
                result = str(result)
            elif name == "modify_file":
                result = self.tools.modify_file(args["path"], args["target"], args["replacement"])
                summary = f"Modified {args['path']}"
                result = str(result)
            elif name == "delete_file":
                result = self.tools.delete_file(args["path"])
                summary = f"Deleted {args['path']}"
                result = str(result)
            elif name == "run_command":
                result = self.tools.run_command(args["command"], args.get("timeout", 60))
                summary = f"Command exit={result['returncode']}"
                result = json.dumps(result)
            elif name == "git_diff":
                result = self.tools.git_diff()
                summary = f"Diff: {len(result.splitlines())} lines"
            elif name == "run_analyzer":
                result = self.tools.run_analyzer()
                summary = f"Analyzer: ready={result.get('readiness', {}).get('deployment_ready', '?')}"
                result = json.dumps(result)
            else:
                result = f"Unknown tool: {name}"
                summary = "Unknown tool"

            self._tool_call_log.append(ToolCallLog(
                sequence=self._call_sequence,
                tool_name=name,
                arguments=args,
                result_summary=summary,
                success=True,
            ))
            return result, True

        except (SandboxToolError, Exception) as e:
            error_msg = str(e)
            logger.error("Tool '%s' failed: %s", name, error_msg)
            self._tool_call_log.append(ToolCallLog(
                sequence=self._call_sequence,
                tool_name=name,
                arguments=args,
                result_summary=f"ERROR: {error_msg}",
                success=False,
            ))
            return f"Tool error: {error_msg}", False

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _extract_post_analysis(self) -> dict | None:
        """Find the last run_analyzer result in the tool log."""
        for call in reversed(self._tool_call_log):
            if call.tool_name == "run_analyzer" and call.success:
                # Result is in the summary — for the real result we'd need to store it
                # In the LLM loop we handle this via the actual return value
                return None  # Will be populated during the loop
        return None

    def _get_final_diff(self) -> str:
        """Get the final git diff from the sandbox."""
        try:
            return self.tools.git_diff()
        except Exception as e:
            logger.warning("Could not get final diff: %s", e)
            return ""


# ---------------------------------------------------------------------------
# Orchestrator: handles the full circuit-breaker retry loop
# ---------------------------------------------------------------------------

class RemediationOrchestrator:
    """
    Wraps RemediationAgent with the circuit-breaker retry loop.

    Attempts remediation up to MAX_ATTEMPTS times. If post-analysis still
    shows blocking issues after MAX_ATTEMPTS, the deployment is marked FAILED.
    """

    def __init__(self, sandbox_id: str, tools: SandboxTools | None = None, require_llm: bool = False):
        self.sandbox_id = sandbox_id
        self.tools = tools
        self.require_llm = require_llm
        self.max_attempts = MAX_ATTEMPTS

    def remediate(
        self,
        issues: list[dict[str, Any]],
        analysis: dict[str, Any],
    ) -> RemediationResult:
        """
        Run the full remediation loop with circuit-breaker protection.

        Parameters
        ----------
        issues      All issues from Phase 2 readiness report.
        analysis    Full DeploymentReadinessAnalysis.model_dump() output.
        """
        result = None

        for attempt in range(1, self.max_attempts + 1):
            logger.info("Remediation attempt %d/%d for sandbox %s",
                        attempt, self.max_attempts, self.sandbox_id)

            agent = RemediationAgent(self.sandbox_id, tools=self.tools, require_llm=self.require_llm)
            result = agent.run(issues, analysis, attempt=attempt)

            if result.status in (
                RemediationStatus.COMPLETED,
                RemediationStatus.BLOCKED_BY_USER,
            ):
                logger.info(
                    "Remediation completed on attempt %d with status: %s",
                    attempt, result.status
                )
                return result

            if result.post_analysis:
                # Refresh issues list from post-analysis for next attempt
                remaining = result.post_analysis.get("readiness", {}).get("issues", [])
                if not remaining:
                    result.status = RemediationStatus.COMPLETED
                    return result
                issues = remaining

        # All attempts exhausted
        if result is not None:
            result.status = RemediationStatus.FAILED
            result.error = (
                f"Remediation failed after {self.max_attempts} attempts. "
                f"Remaining blocking issues: {result.post_analysis.get('readiness', {}).get('blocking_count', '?') if result.post_analysis else 'unknown'}"
            )
        return result
