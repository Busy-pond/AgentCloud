from typing import Optional
from pydantic import BaseModel, Field


class FrontendInfo(BaseModel):

    detected: bool = False

    framework: Optional[str] = None

    path: Optional[str] = None

    package_manager: Optional[str] = None

    build_command: Optional[str] = None

    start_command: Optional[str] = None


class BackendInfo(BaseModel):

    detected: bool = False

    framework: Optional[str] = None

    path: Optional[str] = None

    package_manager: Optional[str] = None

    start_command: Optional[str] = None

    port: Optional[int] = None


class DockerInfo(BaseModel):

    dockerfile: bool = False

    compose: bool = False

    dockerfile_paths: list[str] = Field(
        default_factory=list
    )

    compose_paths: list[str] = Field(
        default_factory=list
    )


class RepositoryAnalysis(BaseModel):

    repository_name: str

    languages: list[str] = Field(
        default_factory=list
    )

    frontend: FrontendInfo = Field(
        default_factory=FrontendInfo
    )

    backend: BackendInfo = Field(
        default_factory=BackendInfo
    )

    dependencies: dict = Field(
        default_factory=dict
    )

    apis: list[dict] = Field(
        default_factory=list
    )

    environment_files: list[str] = Field(
        default_factory=list
    )

    docker: DockerInfo = Field(
        default_factory=DockerInfo
    )
