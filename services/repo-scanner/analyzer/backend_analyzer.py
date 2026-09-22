import re
from pathlib import Path


class BackendAnalyzer:

    BACKEND_FRAMEWORKS = {
        "fastapi": "FastAPI",
        "flask": "Flask",
        "django": "Django",
        "express": "Express",
        "nestjs": "NestJS",
        "koa": "Koa",
    }

    def __init__(self, repository_root: Path):

        self.repository_root = repository_root

    def _find_filtered_files(self, pattern: str) -> list[Path]:
        files = []
        for path in self.repository_root.rglob(pattern):
            relative = path.relative_to(self.repository_root)
            if any(part in {"node_modules", ".venv", "venv", ".git", "dist", "build"} for part in relative.parts):
                continue
            files.append(path)
        return files

    def analyze(self) -> dict:

        # 1. Python Analysis
        req_files = self._find_filtered_files("requirements.txt")
        pyproject_files = self._find_filtered_files("pyproject.toml")
        pipfiles = self._find_filtered_files("Pipfile")

        python_framework = None
        python_path = None

        for req in req_files:
            try:
                content = req.read_text(encoding="utf-8").lower()
                for dep, name in self.BACKEND_FRAMEWORKS.items():
                    if re.search(rf"\b{dep}\b", content):
                        python_framework = name
                        python_path = req.parent
                        break
            except Exception:
                continue
            if python_framework:
                break
                
        if not python_framework:
            for pyproject in pyproject_files:
                try:
                    content = pyproject.read_text(encoding="utf-8").lower()
                    for dep, name in self.BACKEND_FRAMEWORKS.items():
                        if dep in content:
                            python_framework = name
                            python_path = pyproject.parent
                            break
                except Exception:
                    continue
                if python_framework:
                    break

        if python_framework:
            return {
                "detected": True,
                "framework": python_framework,
                "path": str(python_path.relative_to(self.repository_root)) if python_path else ".",
                "package_manager": "pip",
                "start_command": None,
                "port": None
            }

        # 2. Node.js Backend Analysis
        package_files = self._find_filtered_files("package.json")
        
        for pkg in package_files:
            try:
                import json
                with pkg.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                
                deps = {}
                deps.update(data.get("dependencies", {}))
                deps.update(data.get("devDependencies", {}))
                
                for dep, name in self.BACKEND_FRAMEWORKS.items():
                    if dep in deps:
                        return {
                            "detected": True,
                            "framework": name,
                            "path": str(pkg.parent.relative_to(self.repository_root)),
                            "package_manager": "npm",
                            "start_command": data.get("scripts", {}).get("start"),
                            "port": None
                        }
            except Exception:
                continue

        return {
            "detected": False
        }
