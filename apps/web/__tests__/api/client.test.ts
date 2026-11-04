import { describe, it, expect, beforeEach, vi, afterEach } from "vitest";
import { apiRequest, ApiError, API_BASE_URL } from "../../lib/api/client";

describe("API Client (client.ts)", () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  it("should make a GET request and parse JSON response", async () => {
    const mockData = { message: "success", status: 200 };
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => mockData,
    });

    const result = await apiRequest<{ message: string; status: number }>("/test-endpoint");

    expect(global.fetch).toHaveBeenCalledWith(
      `${API_BASE_URL}/test-endpoint`,
      expect.objectContaining({
        headers: {
          "Content-Type": "application/json",
        },
      })
    );
    expect(result).toEqual(mockData);
  });

  it("should attach Authorization header when session token exists in localStorage", async () => {
    localStorage.setItem("agentcloud_session_token", "test-bearer-token-123");

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ ok: true }),
    });

    await apiRequest("/secure-endpoint");

    expect(global.fetch).toHaveBeenCalledWith(
      `${API_BASE_URL}/secure-endpoint`,
      expect.objectContaining({
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer test-bearer-token-123",
        },
      })
    );
  });

  it("should handle 204 No Content response", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 204,
    });

    const result = await apiRequest<void>("/no-content-endpoint");
    expect(result).toEqual({});
  });

  it("should throw ApiError with detail message on HTTP failure", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      json: async () => ({ detail: "Deployment resource not found" }),
    });

    await expect(apiRequest("/deployments/non-existent")).rejects.toThrow("Deployment resource not found");
  });

  it("should throw ApiError with status 0 on network disconnect", async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error("Network connection dropped"));

    await expect(apiRequest("/unreachable")).rejects.toThrow("Network connection dropped");
  });
});

