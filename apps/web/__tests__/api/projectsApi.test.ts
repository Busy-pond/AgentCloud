import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { projectsApi } from "../../lib/api/projectsApi";

describe("Projects API (projectsApi.ts)", () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  it("list() returns mapped projects from /api/projects", async () => {
    const mockProjects = [
      {
        id: "proj-1",
        name: "Test App",
        description: "A test project",
        status: "ACTIVE",
        created_at: "2026-11-01T10:00:00Z",
        updated_at: "2026-11-02T10:00:00Z",
        repositories: [{ name: "repo", url: "github.com/org/repo" }],
      },
    ];

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => mockProjects,
    });

    const list = await projectsApi.list();
    expect(list).toHaveLength(1);
    expect(list[0].id).toBe("proj-1");
    expect(list[0].status).toBe("Deployed");
    expect(list[0].repo).toBe("github.com/org/repo");
  });

  it("list() falls back gracefully to deployment list or default demo projects when API fails", async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error("Network Error"));

    const list = await projectsApi.list();
    expect(list.length).toBeGreaterThanOrEqual(1);
    expect(list[0].id).toBe("agentcloud-demo");
    expect(list[0].name).toBe("FastAPI Production Service");
  });

  it("listRepositories() returns repository list or fallback defaults", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => [
        { id: 1, full_name: "custom/repo", private: false, default_branch: "main" },
      ],
    });

    const repos = await projectsApi.listRepositories();
    expect(repos).toHaveLength(1);
    expect(repos[0].full_name).toBe("custom/repo");
  });
});

