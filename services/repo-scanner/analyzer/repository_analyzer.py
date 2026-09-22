from pathlib import Path

from analyzer.models import RepositoryAnalysis
from analyzer.structure_analyzer import StructureAnalyzer
from analyzer.frontend_analyzer import FrontendAnalyzer
from analyzer.backend_analyzer import BackendAnalyzer


class RepositoryAnalyzer:

    def __init__(
        self,
        repository_root: Path
    ):

        self.repository_root = repository_root

    def analyze(self) -> RepositoryAnalysis:

        repository_name = (
            self.repository_root.name
        )

        structure = (
            StructureAnalyzer(
                self.repository_root
            ).analyze()
        )

        frontend = (
            FrontendAnalyzer(
                self.repository_root
            ).analyze()
        )

        backend = (
            BackendAnalyzer(
                self.repository_root
            ).analyze()
        )

        docker = self._analyze_docker()

        environment_files = (
            self._find_environment_files()
        )
        
        # Try to infer some languages if possible
        languages = []
        if frontend.get("detected"):
            languages.extend(["javascript", "typescript"])
        if backend.get("detected"):
            if backend.get("package_manager") in ("npm", "yarn", "pnpm", "bun"):
                languages.extend(["javascript", "typescript"])
            elif backend.get("package_manager") == "pip":
                languages.append("python")
                
        # deduplicate
        languages = list(set(languages))

        return RepositoryAnalysis(

            repository_name=
                repository_name,

            languages=languages,

            frontend=frontend,

            backend=backend,

            docker=docker,

            environment_files=
                environment_files,

        )

    def _analyze_docker(self):

        dockerfiles = []

        compose_files = []

        for path in self.repository_root.rglob("*"):
            relative = path.relative_to(self.repository_root)
            if any(part in {"node_modules", ".venv", "venv", ".git", "dist", "build"} for part in relative.parts):
                continue

            if path.is_file():

                if path.name == "Dockerfile":

                    dockerfiles.append(
                        str(
                            path.relative_to(
                                self.repository_root
                            )
                        )
                    )

                if path.name in {
                    "docker-compose.yml",
                    "docker-compose.yaml"
                }:

                    compose_files.append(
                        str(
                            path.relative_to(
                                self.repository_root
                            )
                        )
                    )

        return {
            "dockerfile": bool(dockerfiles),
            "compose": bool(compose_files),
            "dockerfile_paths": dockerfiles,
            "compose_paths": compose_files,
        }

    def _find_environment_files(self):

        result = []

        for path in self.repository_root.rglob("*"):
            relative = path.relative_to(self.repository_root)
            if any(part in {"node_modules", ".venv", "venv", ".git", "dist", "build"} for part in relative.parts):
                continue

            if not path.is_file():
                continue

            if path.name in {
                ".env",
                ".env.example",
                ".env.sample",
            }:

                result.append(
                    str(
                        path.relative_to(
                            self.repository_root
                        )
                    )
                )

        return result

if __name__ == "__main__":
    import sys
    import json
    
    if len(sys.argv) < 2:
        print("Usage: python -m analyzer.repository_analyzer <path_to_repository>")
        sys.exit(1)
        
    repo_path = Path(sys.argv[1]).resolve()
    if not repo_path.exists() or not repo_path.is_dir():
        print(f"Error: {repo_path} is not a valid directory.")
        sys.exit(1)
        
    analyzer = RepositoryAnalyzer(repo_path)
    result = analyzer.analyze()
    print(json.dumps(result.model_dump(), indent=2))

