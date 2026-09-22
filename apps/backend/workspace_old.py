import tempfile
import shutil
from pathlib import Path

class Workspace:
    def __init__(self):
        self.path = None

    def create(self):
        self.path = Path(tempfile.mkdtemp(prefix="agentcloud-"))
        return self.path

    def cleanup(self):
        if self.path and self.path.exists():
            shutil.rmtree(self.path, ignore_errors=True)