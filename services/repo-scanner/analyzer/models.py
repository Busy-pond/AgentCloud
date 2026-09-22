"""
models.py
---------
Pydantic models for repository analysis results.

The primary output shape is now component-centric:

    RepositoryAnalysis
        .components: list[ComponentInfo]   ← iterate this in consumers
        .repository_type                   ← "single_project" | "monorepo"
        .application_type                  ← "frontend" | "backend" | "full_stack" | "unknown"

Back-compat properties `.frontend` and `.backend` are provided so that
existing callers that read those fields continue to work without changes,
but new code should use `.components` directly.
"""

from typing import Optional, Any
from pydantic import BaseModel, Field, computed_field


class ComponentInfo(BaseModel):
    """
    A single detected application component within the repository.

    Attributes
    ----------
    type : str
        Component category: "frontend" | "backend" | "worker" | "cli".
    root : str
        Path to the component root relative to the repository root.
        "." means the component lives at the repository root itself.
    framework : str | None
        Detected framework name (e.g. "React", "FastAPI").
    package_manager : str | None
        Detected package manager (e.g. "npm", "pip", "go").
    build_command : str | None
        Build script extracted from the manifest (e.g. "vite build").
    start_command : str | None
        Start/dev script extracted from the manifest.
    port : int | None
        Port the component binds to, if detectable.
    confidence : float
        Detection confidence in [0, 1].  Values >= 0.5 are reliable;
        below 0.5 indicates weak evidence.
    score : float
        Raw additive evidence score before normalisation.
    evidence : list[dict]
        Serialised DetectionEvidence objects explaining the classification.
    """

    type: str

    root: str = "."

    framework: Optional[str] = None

    package_manager: Optional[str] = None

    build_command: Optional[str] = None

    start_command: Optional[str] = None

    port: Optional[int] = None

    confidence: float = 0.0

    score: float = 0.0

    evidence: list[dict] = Field(default_factory=list)


class DockerInfo(BaseModel):

    dockerfile: bool = False

    compose: bool = False

    dockerfile_paths: list[str] = Field(default_factory=list)

    compose_paths: list[str] = Field(default_factory=list)


class RepositoryAnalysis(BaseModel):
    """
    Top-level result of analysing a repository.

    Primary fields
    --------------
    repository_type : str
        "single_project" — all components share the same root.
        "monorepo"       — components live in separate sub-directories.

    application_type : str
        Derived from the set of detected component types:
          "frontend"   — only frontend component(s) detected
          "backend"    — only backend component(s) detected
          "full_stack" — both frontend and backend detected
          "unknown"    — no components detected with sufficient confidence

    components : list[ComponentInfo]
        Every detected component, ordered by confidence descending.

    Backwards-compatibility properties
    -----------------------------------
    .frontend  — dict matching the old FrontendInfo shape (or {"detected": False})
    .backend   — dict matching the old BackendInfo shape  (or {"detected": False})
    """

    repository_name: str

    repository_type: str = "single_project"

    application_type: str = "unknown"

    languages: list[str] = Field(default_factory=list)

    components: list[ComponentInfo] = Field(default_factory=list)

    docker: DockerInfo = Field(default_factory=DockerInfo)

    environment_files: list[str] = Field(default_factory=list)

    # ------------------------------------------------------------------
    # Backwards-compatibility shims
    # Consumers that still read analysis.frontend / analysis.backend
    # will continue to get a sensible dict without any code changes.
    # ------------------------------------------------------------------

    @property
    def frontend(self) -> dict[str, Any]:
        fe = next(
            (c for c in self.components if c.type == "frontend"), None
        )
        if fe is None:
            return {"detected": False}
        return {
            "detected": True,
            "framework": fe.framework,
            "path": fe.root,
            "package_manager": fe.package_manager,
            "build_command": fe.build_command,
            "start_command": fe.start_command,
        }

    @property
    def backend(self) -> dict[str, Any]:
        be = next(
            (c for c in self.components if c.type == "backend"), None
        )
        if be is None:
            return {"detected": False}
        return {
            "detected": True,
            "framework": be.framework,
            "path": be.root,
            "package_manager": be.package_manager,
            "start_command": be.start_command,
            "port": be.port,
        }
