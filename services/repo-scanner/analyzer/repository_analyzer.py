"""
repository_analyzer.py
-----------------------
Top-level orchestrator for repository analysis.

This module is intentionally thin — all classification logic has been
moved into the component pipeline:

    RootDetector  →  EvidenceCollector  →  [FrontendDetector, BackendDetector]
                                            ↓
                                    ComponentClassifier
                                            ↓
                                    RepositoryAnalysis

The only responsibilities left here are:
  1. Run ComponentClassifier to get the list of components.
  2. Derive repository_type and application_type from the components.
  3. Collect Docker and environment-file metadata (unchanged from v1).
  4. Derive the language list from detected components.
"""

from __future__ import annotations

import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# sys.path bootstrap — makes `python /path/to/repository_analyzer.py` work
# without requiring PYTHONPATH to be set manually.  When this file is run as
# a plain script its parent directory (…/analyzer/) ends up on sys.path, but
# the imports below need the *grandparent* (…/) on sys.path so that
# `from analyzer.X import …` resolves correctly.
# ---------------------------------------------------------------------------
_PACKAGE_PARENT = Path(__file__).resolve().parent.parent
if str(_PACKAGE_PARENT) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_PARENT))

from analyzer.models import RepositoryAnalysis, DockerInfo  # noqa: E402
from analyzer.component_classifier import ComponentClassifier  # noqa: E402


# Directories excluded from Docker / env-file scans
_SCAN_EXCLUDES: frozenset[str] = frozenset({
    "node_modules", ".venv", "venv", "env",
    ".git", "dist", "build", ".next", ".cache",
})


class RepositoryAnalyzer:

    def __init__(self, repository_root: Path) -> None:
        self.repository_root = repository_root

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(self) -> RepositoryAnalysis:

        repository_name = self.repository_root.name

        # --- Component classification (the new pipeline) ---
        components = ComponentClassifier(self.repository_root).classify()

        # Sort by confidence descending so the most confident component
        # appears first in any serialised output.
        components.sort(key=lambda c: c.confidence, reverse=True)

        # --- Derive top-level type fields ---
        detected_types = {c.type for c in components}
        roots_used = {c.root for c in components}

        if "frontend" in detected_types and "backend" in detected_types:
            application_type = "full_stack"
        elif "frontend" in detected_types:
            application_type = "frontend"
        elif "backend" in detected_types:
            application_type = "backend"
        else:
            application_type = "unknown"

        repository_type = (
            "monorepo"
            if len(roots_used) > 1
            else "single_project"
        )

        # --- Languages ---
        languages = self._derive_languages(components)

        # --- Docker & environment files (unchanged logic) ---
        docker = self._analyze_docker()
        environment_files = self._find_environment_files()

        return RepositoryAnalysis(
            repository_name=repository_name,
            repository_type=repository_type,
            application_type=application_type,
            languages=languages,
            components=components,
            docker=docker,
            environment_files=environment_files,
        )

    # ------------------------------------------------------------------
    # Language inference
    # ------------------------------------------------------------------

    def _derive_languages(self, components) -> list[str]:
        languages: set[str] = set()

        for component in components:
            pm = component.package_manager

            if pm in ("npm", "yarn", "pnpm", "bun"):
                languages.add("javascript")
                # If any .tsx / .ts extension evidence present, also add ts
                for ev in component.evidence:
                    val = ev.get("value", "")
                    if ".tsx" in val or ".ts" in val:
                        languages.add("typescript")

            elif pm == "pip":
                languages.add("python")

            elif pm == "go":
                languages.add("go")

            elif pm in ("maven", "gradle"):
                languages.add("java")

            elif pm == "cargo":
                languages.add("rust")

        return sorted(languages)

    # ------------------------------------------------------------------
    # Docker analysis (unchanged from v1)
    # ------------------------------------------------------------------

    def _analyze_docker(self) -> DockerInfo:
        dockerfiles: list[str] = []
        compose_files: list[str] = []

        for path in self.repository_root.rglob("*"):
            relative = path.relative_to(self.repository_root)
            if any(part in _SCAN_EXCLUDES for part in relative.parts):
                continue

            if not path.is_file():
                continue

            if path.name == "Dockerfile":
                dockerfiles.append(
                    str(path.relative_to(self.repository_root))
                )

            if path.name in {"docker-compose.yml", "docker-compose.yaml"}:
                compose_files.append(
                    str(path.relative_to(self.repository_root))
                )

        return DockerInfo(
            dockerfile=bool(dockerfiles),
            compose=bool(compose_files),
            dockerfile_paths=dockerfiles,
            compose_paths=compose_files,
        )

    # ------------------------------------------------------------------
    # Environment file search (unchanged from v1)
    # ------------------------------------------------------------------

    def _find_environment_files(self) -> list[str]:
        result: list[str] = []

        for path in self.repository_root.rglob("*"):
            relative = path.relative_to(self.repository_root)
            if any(part in _SCAN_EXCLUDES for part in relative.parts):
                continue

            if not path.is_file():
                continue

            if path.name in {".env", ".env.example", ".env.sample"}:
                result.append(
                    str(path.relative_to(self.repository_root))
                )

        return result


# ---------------------------------------------------------------------------
# CLI entry point (unchanged)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    _USAGE = (
        "Usage:\n"
        "  python -m analyzer.repository_analyzer <path_to_repository>\n"
        "  python /opt/agentcloud/analyzer/repository_analyzer.py <path_to_repository>\n"
        "\n"
        "Arguments:\n"
        "  <path_to_repository>  Absolute or relative path to the repository root\n"
        "\n"
        "Options:\n"
        "  -h, --help            Show this help message and exit\n"
        "\n"
        "Output:\n"
        "  Prints a JSON object with repository type, components, languages,\n"
        "  Docker metadata, and environment files detected in the repository."
    )

    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(_USAGE)
        sys.exit(0 if sys.argv[1:] and sys.argv[1] in ("-h", "--help") else 1)

    repo_path = Path(sys.argv[1]).resolve()
    if not repo_path.exists() or not repo_path.is_dir():
        print(f"Error: '{sys.argv[1]}' is not a valid directory.", file=sys.stderr)
        print(_USAGE, file=sys.stderr)
        sys.exit(1)

    analyzer = RepositoryAnalyzer(repo_path)
    result = analyzer.analyze()
    print(json.dumps(result.model_dump(), indent=2))
