"""
root_detector.py
----------------
Discovers candidate sub-roots within a repository to analyze independently.

A "candidate root" is any directory that:
  - Contains at least one manifest file (package.json, requirements.txt, etc.)
  - Is not a build artifact or dependency cache directory
  - Is no more than MAX_DEPTH levels deep from the repository root

The repo root itself (`.`) is always included as a candidate.

For a flat repo this returns only [`.`].
For a monorepo it might return [`frontend/`, `backend/`, `worker/`].
The component classifier then runs all detectors against each root
independently, deduplicated so that if both `.` and `frontend/` score
as frontend, only the more specific one is kept.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


IGNORED_DIRS: frozenset[str] = frozenset({
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".cache",
    ".turbo",
    "coverage",
    ".pytest_cache",
    "target",
    "vendor",
})

MANIFEST_FILES: frozenset[str] = frozenset({
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "Pipfile",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "Cargo.toml",
    "composer.json",
    "Gemfile",
})

# How many levels deep to search for sub-roots
MAX_DEPTH: int = 2


@dataclass
class CandidateRoot:
    """
    A directory that may be the root of an independent application component.

    Attributes
    ----------
    path : Path
        Absolute path to the candidate directory.
    relative : str
        Path relative to the repository root (e.g. "frontend", ".").
    depth : int
        Directory depth from the repo root (0 = repo root itself).
    signals : list[str]
        Manifest filenames that caused this directory to be selected.
    """

    path: Path
    relative: str
    depth: int
    signals: list[str] = field(default_factory=list)

    def __hash__(self) -> int:
        return hash(self.path)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CandidateRoot) and self.path == other.path


class RootDetector:
    """
    Walks the repository tree up to MAX_DEPTH levels and returns all
    directories that look like independent application roots.

    Parameters
    ----------
    repository_root : Path
        Absolute path to the repository being analysed.
    max_depth : int
        Maximum directory depth to search (default: 2).
    """

    def __init__(
        self,
        repository_root: Path,
        max_depth: int = MAX_DEPTH,
    ) -> None:
        self.repository_root = repository_root
        self.max_depth = max_depth

    def detect(self) -> list[CandidateRoot]:
        """
        Return a list of candidate roots, sorted by depth (shallowest first).
        The repo root is always the first entry.
        """
        candidates: list[CandidateRoot] = []

        # Always include the repo root
        root_signals = self._manifests_in(self.repository_root)
        candidates.append(
            CandidateRoot(
                path=self.repository_root,
                relative=".",
                depth=0,
                signals=root_signals,
            )
        )

        # Walk sub-directories
        self._walk(
            current=self.repository_root,
            depth=1,
            candidates=candidates,
        )

        return candidates

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _walk(
        self,
        current: Path,
        depth: int,
        candidates: list[CandidateRoot],
    ) -> None:
        if depth > self.max_depth:
            return

        try:
            entries = sorted(current.iterdir(), key=lambda e: e.name)
        except PermissionError:
            return

        for entry in entries:
            if not entry.is_dir():
                continue
            if entry.name in IGNORED_DIRS:
                continue

            signals = self._manifests_in(entry)
            if signals:
                relative = str(entry.relative_to(self.repository_root))
                candidates.append(
                    CandidateRoot(
                        path=entry,
                        relative=relative,
                        depth=depth,
                        signals=signals,
                    )
                )

            # Always recurse even if no manifest here — there may be
            # manifests deeper (e.g. packages/app/package.json in a
            # monorepo).
            self._walk(entry, depth + 1, candidates)

    def _manifests_in(self, directory: Path) -> list[str]:
        """Return names of manifest files present in `directory`."""
        return [
            name
            for name in MANIFEST_FILES
            if (directory / name).is_file()
        ]
