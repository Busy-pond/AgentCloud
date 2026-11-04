import { apiRequest } from "./client";
import { Project, RepositoryOption } from "./types";

export interface CreateProjectPayload {
  name: string;
  description?: string;
  slug?: string;
  repo_url?: string;
}

export const projectsApi = {
  // List projects
  list: async (): Promise<Project[]> => {
    try {
      // First try /api/projects
      const res = await apiRequest<Array<{
        id: string;
        name: string;
        description?: string;
        status?: string;
        created_at?: string;
        updated_at?: string;
        repositories?: Array<{ name: string; url: string }>;
      }>>("/api/projects");

      return res.map((p) => ({
        id: p.id,
        name: p.name,
        description: p.description || "Cloud deployment project",
        status: (p.status === "ACTIVE" ? "Deployed" : p.status === "FAILED" ? "Failed" : "Processing") as Project["status"],
        updated: p.updated_at ? new Date(p.updated_at).toLocaleDateString() : "Recently",
        repo: p.repositories?.[0]?.url || "",
      }));
    } catch {
      // If /api/projects is unavailable or empty, check /deployments
      try {
        const depRes = await apiRequest<{
          deployments: Array<{
            id: string;
            slug?: string;
            state?: string;
            repository?: { full_name?: string };
            url?: string;
            updated_at?: string;
          }>;
        }>("/deployments");

        if (depRes?.deployments && depRes.deployments.length > 0) {
          return depRes.deployments.map((d) => ({
            id: d.id,
            name: d.repository?.full_name?.split("/")[1] || d.slug || `Project ${d.id.slice(0, 8)}`,
            description: `Automated deployment for ${d.repository?.full_name || d.slug || d.id}`,
            status: (d.state === "RUNNING" ? "Deployed" : d.state === "FAILED" ? "Failed" : "Processing") as Project["status"],
            updated: d.updated_at ? new Date(d.updated_at).toLocaleDateString() : "Just now",
            repo: d.repository?.full_name ? `github.com/${d.repository.full_name}` : "",
            deployment_id: d.id,
            url: d.url,
            state: d.state as any,
          }));
        }
      } catch {
        // Return empty array if backend query fails
      }

      return [];
    }
  },

  // Get project by ID
  getById: async (id: string): Promise<Project> => {
    try {
      const p = await apiRequest<{
        id: string;
        name: string;
        description?: string;
        status?: string;
        created_at?: string;
        repositories?: Array<{ name: string; url: string }>;
      }>(`/api/projects/${id}`);

      return {
        id: p.id,
        name: p.name,
        description: p.description || "",
        status: (p.status === "ACTIVE" ? "Deployed" : "Processing") as Project["status"],
        updated: p.created_at ? new Date(p.created_at).toLocaleDateString() : "Recently",
        repo: p.repositories?.[0]?.url || "",
      };
    } catch {
      // Return project skeleton based on id
      return {
        id,
        name: `Project ${id.slice(0, 8)}`,
        description: "Cloud-native application managed by AgentCloud",
        status: "Processing",
        updated: "Just now",
        repo: "",
      };
    }
  },

  // Create project
  create: async (payload: CreateProjectPayload): Promise<Project> => {
    const res = await apiRequest<{
      id: string;
      name: string;
      description?: string;
      slug?: string;
    }>("/api/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    return {
      id: res.id,
      name: res.name,
      description: res.description || "",
      status: "Processing",
      updated: "Just now",
      repo: payload.repo_url || "",
    };
  },

  // List connected GitHub repositories
  listRepositories: async (): Promise<RepositoryOption[]> => {
    try {
      return await apiRequest<RepositoryOption[]>("/api/repositories");
    } catch {
      return [];
    }
  },
};

