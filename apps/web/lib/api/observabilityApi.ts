import { apiRequest } from "./client";
import {
  ServerObservabilityResponse,
  ComponentProcessesResponse,
} from "./types";

export interface ServerMetricsOptions {
  history?: boolean;
  limit?: number;
}

export const COMPONENT_COLORS: Record<string, string> = {
  "app-archnet-frontend": "#38bdf8", // Sky Blue
  "app-archnet-backend": "#a855f7", // Purple
  "agentcloud-traefik-1": "#10b981", // Emerald Green
  "agentcloud-postgres-1": "#f59e0b", // Amber
  "agentcloud-redis-1": "#ef4444", // Red
  "agentcloud-docker-tester-1": "#ec4899", // Pink
  "agentcloud-backend-1": "#6366f1", // Indigo
  "agentcloud-frontend-1": "#14b8a6", // Teal
  "agentcloud-cloudflared": "#f97316", // Orange
  HOST_SYSTEM: "#94a3b8", // Slate Gray
};

export function getComponentColor(name: string): string {
  if (COMPONENT_COLORS[name]) return COMPONENT_COLORS[name];
  for (const [key, color] of Object.entries(COMPONENT_COLORS)) {
    if (name.includes(key) || key.includes(name)) return color;
  }
  const fallbackColors = [
    "#38bdf8",
    "#a855f7",
    "#10b981",
    "#f59e0b",
    "#ef4444",
    "#ec4899",
    "#14b8a6",
    "#06b6d4",
  ];
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = (hash << 5) - hash + name.charCodeAt(i);
    hash |= 0;
  }
  return fallbackColors[Math.abs(hash) % fallbackColors.length];
}

export const observabilityApi = {
  /**
   * Fetch live and historical host server and multi-component deployment telemetry.
   */
  getServerMetrics: async (
    options: ServerMetricsOptions = {}
  ): Promise<ServerObservabilityResponse> => {
    const history = options.history ?? true;
    const limit = options.limit ?? 60;
    const query = new URLSearchParams({
      history: String(history),
      limit: String(limit),
    });
    return apiRequest<ServerObservabilityResponse>(
      `/observability/server?${query.toString()}`
    );
  },

  /**
   * Fetch live processes for a given component / deployment container.
   */
  getComponentProcesses: async (
    name: string
  ): Promise<ComponentProcessesResponse> => {
    return apiRequest<ComponentProcessesResponse>(
      `/observability/components/${encodeURIComponent(name)}/processes`
    );
  },
};

