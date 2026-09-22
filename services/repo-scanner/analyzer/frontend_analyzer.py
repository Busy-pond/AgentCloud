import json
from pathlib import Path


class FrontendAnalyzer:

    FRONTEND_FRAMEWORKS = {
        "react": "React",
        "next": "Next.js",
        "vue": "Vue",
        "@angular/core": "Angular",
        "svelte": "Svelte",
    }

    def __init__(self, repository_root: Path):

        self.repository_root = repository_root

    def analyze(self) -> dict:

        package_files = []
        for path in self.repository_root.rglob("package.json"):
            relative = path.relative_to(self.repository_root)
            if any(part in {"node_modules", ".venv", "venv", ".git", "dist", "build"} for part in relative.parts):
                continue
            package_files.append(path)

        for package_file in package_files:

            try:

                with package_file.open("r", encoding="utf-8") as file:

                    package = json.load(file)

            except (json.JSONDecodeError, OSError):

                continue

            dependencies = {}

            dependencies.update(
                package.get(
                    "dependencies",
                    {}
                )
            )

            dependencies.update(
                package.get(
                    "devDependencies",
                    {}
                )
            )

            framework = None

            for dependency, name in (
                self.FRONTEND_FRAMEWORKS.items()
            ):

                if dependency in dependencies:

                    framework = name
                    break

            if framework:

                return {
                    "detected": True,
                    "framework": framework,
                    "path": str(
                        package_file.parent.relative_to(
                            self.repository_root
                        )
                    ),
                    "package_manager":
                        self._detect_package_manager(
                            package_file.parent
                        ),
                    "build_command":
                        package.get(
                            "scripts",
                            {}
                        ).get("build"),
                    "start_command":
                        package.get(
                            "scripts",
                            {}
                        ).get("start"),
                }

        return {
            "detected": False
        }

    def _detect_package_manager(
        self,
        directory: Path
    ) -> str:

        if (directory / "pnpm-lock.yaml").exists():
            return "pnpm"

        if (directory / "yarn.lock").exists():
            return "yarn"

        if (directory / "bun.lockb").exists():
            return "bun"

        return "npm"
