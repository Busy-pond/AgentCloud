import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { authApi } from "../../lib/api/authApi";
import { API_BASE_URL } from "../../lib/api/client";

describe("Auth API (authApi.ts)", () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  it("login() sends credentials to /api/auth/login and stores session token", async () => {
    const mockToken = { access_token: "jwt-test-token-xyz", token_type: "bearer" };

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => mockToken,
    });

    const res = await authApi.login({ email: "developer@example.com", password: "securepassword123" });

    expect(global.fetch).toHaveBeenCalledWith(
      `${API_BASE_URL}/api/auth/login`,
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ email: "developer@example.com", password: "securepassword123" }),
      })
    );
    expect(res.access_token).toBe("jwt-test-token-xyz");
    expect(localStorage.getItem("agentcloud_session_token")).toBe("jwt-test-token-xyz");
    expect(authApi.isAuthenticated()).toBe(true);
  });

  it("register() sends payload to /api/auth/register and auto-logs in", async () => {
    const mockUser = {
      id: "user-123",
      email: "newuser@example.com",
      username: "newuser",
      is_active: true,
      created_at: "2026-11-03T10:00:00Z",
    };

    global.fetch = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 201,
        json: async () => mockUser,
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ access_token: "jwt-auto-login-token", token_type: "bearer" }),
      });

    const res = await authApi.register({
      email: "newuser@example.com",
      username: "newuser",
      password: "securepassword123",
    });

    expect(res.email).toBe("newuser@example.com");
    expect(localStorage.getItem("agentcloud_session_token")).toBe("jwt-auto-login-token");
  });

  it("loginGuest() creates local demo session token", () => {
    const res = authApi.loginGuest();
    expect(res.access_token).toContain("demo-session-token");
    expect(authApi.isAuthenticated()).toBe(true);
  });

  it("requestPasswordReset() sends email to /api/auth/forgot-password", async () => {
    const mockResponse = {
      message: "Password reset instructions have been generated.",
      reset_token: "reset-jwt-token-abc",
      reset_url: "/reset-password?token=reset-jwt-token-abc",
    };

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => mockResponse,
    });

    const res = await authApi.requestPasswordReset("user@example.com");

    expect(global.fetch).toHaveBeenCalledWith(
      `${API_BASE_URL}/api/auth/forgot-password`,
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ email: "user@example.com" }),
      })
    );
    expect(res.reset_token).toBe("reset-jwt-token-abc");
    expect(res.reset_url).toContain("/reset-password?token=");
  });

  it("resetPassword() sends token and new password to /api/auth/reset-password", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ message: "Password updated successfully" }),
    });

    const res = await authApi.resetPassword("reset-jwt-token-abc", "NewSecurePassword789!");

    expect(global.fetch).toHaveBeenCalledWith(
      `${API_BASE_URL}/api/auth/reset-password`,
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          token: "reset-jwt-token-abc",
          new_password: "NewSecurePassword789!",
        }),
      })
    );
    expect(res.message).toBe("Password updated successfully");
  });

  it("logout() cleans up storage", () => {
    authApi.loginGuest();
    expect(authApi.isAuthenticated()).toBe(true);
    authApi.logout();
    expect(authApi.isAuthenticated()).toBe(false);
  });
});

