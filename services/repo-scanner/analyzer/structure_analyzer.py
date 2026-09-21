from pathlib import Path


IGNORED_DIRECTORIES = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".cache",
}


class StructureAnalyzer:

    def __init__(self, repository_root: Path):

        self.repository_root = repository_root

    def analyze(self) -> dict:

        files = []
        directories = []

        for path in self.repository_root.rglob("*"):

            relative = path.relative_to(
                self.repository_root
            )

            if any(
                part in IGNORED_DIRECTORIES
                for part in relative.parts
            ):
                continue

            if path.is_file():

                files.append(
                    str(relative)
                )

            elif path.is_dir():

                directories.append(
                    str(relative)
                )

        return {
            "files": files,
            "directories": directories,
        }
