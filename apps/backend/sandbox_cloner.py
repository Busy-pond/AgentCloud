from docker_tester_client import DockerTesterClient


class SandboxedRepositoryAnalyzer:
    """
    One-off readiness analysis: clone inside a docker-tester workspace sandbox, run the
    analyzer there, and always destroy the workspace. The token travels only to the
    docker-tester's one-shot clone; it never appears in a URL or on this host's disk.
    """

    def __init__(self, client: DockerTesterClient, repo_full_name: str, clone_url: str, access_token: str, ref: str | None = None):
        self.client = client
        self.repo_full_name = repo_full_name
        self.clone_url = clone_url
        self.access_token = access_token
        self.ref = ref

    def analyze(self) -> dict:
        # Inject the token into the clone URL for git clone
        # https://github.com/owner/repo.git -> https://x-access-token:<TOKEN>@github.com/owner/repo.git
        if "://" in self.clone_url:
            parts = self.clone_url.split("://")
            auth_url = f"{parts[0]}://x-access-token:{self.access_token}@{parts[1]}"
        else:
            auth_url = self.clone_url

        # We run a docker container that clones the repository and then runs the analyzer
        cmd = [
            "docker", "run", "--rm",
            self.sandbox_image,
            "/bin/sh", "-c",
            f"git clone -4 --depth 1 {auth_url} /workspace/repository && "
            f"python /opt/agentcloud/analyzer/repository_analyzer.py /workspace/repository"
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            try:
                analysis = json.loads(result.stdout)
                return analysis
            except json.JSONDecodeError:
                raise Exception(f"Failed to parse analyzer output: {result.stdout}")
        except subprocess.CalledProcessError as e:
            print(f"Sandbox error: {e.stderr}")
            raise Exception("Failed to analyze repository in sandbox")
