from pathlib import Path
import shutil
import tempfile
import uuid


class WorkspaceManager:

    @staticmethod
    def create_workspace() -> Path:
        """
        Creates an isolated temporary workspace
        for one repository analysis.
        """

        workspace_id = str(uuid.uuid4())

        workspace = (
            Path(tempfile.gettempdir())
            / "agentcloud"
            / workspace_id
        )

        workspace.mkdir(
            parents=True,
            exist_ok=True
        )

        return workspace

    @staticmethod
    def cleanup(workspace: Path) -> None:
        """
        Removes the workspace after analysis.
        """

        if workspace.exists():
            shutil.rmtree(
                workspace,
                ignore_errors=True
            )
