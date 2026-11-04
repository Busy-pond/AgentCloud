import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import RepositoryScannerView from "../../components/scanner/RepositoryScannerView";
import { deploymentsApi } from "../../lib/api/deploymentsApi";
import { ScanReport } from "../../lib/api/types";

vi.mock("../../lib/api/deploymentsApi", () => ({
  deploymentsApi: {
    submitSecrets: vi.fn(),
  },
}));

describe("RepositoryScannerView Component", () => {
  const mockReport: ScanReport = {
    repository_name: "test-org/fastapi-app",
    commit_sha: "c8e2b14",
    deployment_ready: false,
    blocking_count: 1,
    warning_count: 1,
    issues: [
      {
        id: "DOCKERFILE_MISSING",
        category: "Build",
        severity: "error",
        deployment_blocking: true,
        component: "Backend",
        message: "No Dockerfile found in repository root.",
        remediable_by_agent: true,
        target_path: "Dockerfile",
        line_number: 1,
        actions: ["Generate multi-stage Dockerfile"],
      },
      {
        id: "PORT_BINDING_WARNING",
        category: "Networking",
        severity: "warning",
        deployment_blocking: false,
        component: "Server",
        message: "Server bind address is 127.0.0.1.",
        remediable_by_agent: true,
        target_path: "main.py",
        line_number: 20,
        actions: ["Bind to 0.0.0.0"],
      },
    ],
    raw_analysis: {
      components: [
        {
          name: "FastAPI Backend",
          type: "Backend Web Service",
          framework: "FastAPI",
          language: "Python 3.12",
          port: 8000,
          entry_point: "main.py",
        },
      ],
      database: {
        detected: true,
        type: "PostgreSQL 16",
      },
      environment: {
        required_variables: ["DATABASE_URL"],
        missing_variables: ["DATABASE_URL"],
      },
    },
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders framework classification and database detection correctly", () => {
    render(<RepositoryScannerView deploymentId="dep-1" scanReport={mockReport} />);

    expect(screen.getByText("Repository Scanner")).toBeInTheDocument();
    expect(screen.getByText("FastAPI")).toBeInTheDocument();
    expect(screen.getByText("PostgreSQL 16")).toBeInTheDocument();
    expect(screen.getByText(/SHA: c8e2b14/)).toBeInTheDocument();
    expect(screen.getByText("1 Missing")).toBeInTheDocument();
  });

  it("renders issues and filters by severity", () => {
    render(<RepositoryScannerView deploymentId="dep-1" scanReport={mockReport} />);

    expect(screen.getByText("DOCKERFILE_MISSING")).toBeInTheDocument();
    expect(screen.getByText("PORT_BINDING_WARNING")).toBeInTheDocument();

    // Filter by BLOCKER
    const blockerTab = screen.getByRole("button", { name: /BLOCKER/i });
    fireEvent.click(blockerTab);

    expect(screen.getByText("DOCKERFILE_MISSING")).toBeInTheDocument();
    expect(screen.queryByText("PORT_BINDING_WARNING")).not.toBeInTheDocument();

    // Filter by WARNING
    const warningTab = screen.getByRole("button", { name: /^WARNING/i });
    fireEvent.click(warningTab);

    expect(screen.queryByText("DOCKERFILE_MISSING")).not.toBeInTheDocument();
    expect(screen.getByText("PORT_BINDING_WARNING")).toBeInTheDocument();
  });

  it("expands issue details and shows remediation recommendations on click", () => {
    render(<RepositoryScannerView deploymentId="dep-1" scanReport={mockReport} />);

    const issueCard = screen.getByText("DOCKERFILE_MISSING");
    fireEvent.click(issueCard);

    expect(screen.getByText("Recommended Remediation Steps")).toBeInTheDocument();
    expect(screen.getByText("Generate multi-stage Dockerfile")).toBeInTheDocument();
    expect(
      screen.getByText(/This blocker will be autonomously repaired by the Remediation Agent/)
    ).toBeInTheDocument();
  });

  it("opens secrets drawer and submits encrypted secret", async () => {
    vi.mocked(deploymentsApi.submitSecrets).mockResolvedValue({
      keys: ["DATABASE_URL"],
      missing: [],
      state: "CONFIGURATION_READY",
    });

    const onSecretsUpdated = vi.fn();
    render(
      <RepositoryScannerView
        deploymentId="dep-1"
        scanReport={mockReport}
        onSecretsUpdated={onSecretsUpdated}
      />
    );

    const manageSecretsBtn = screen.getByRole("button", { name: /Manage Secrets/i });
    fireEvent.click(manageSecretsBtn);

    expect(screen.getByText("Add Secret Variable")).toBeInTheDocument();

    const keyInput = screen.getByPlaceholderText("e.g. DATABASE_URL");
    const valInput = screen.getByPlaceholderText("postgresql://user:pass@localhost:5432/db");

    fireEvent.change(keyInput, { target: { value: "DATABASE_URL" } });
    fireEvent.change(valInput, { target: { value: "postgresql://localhost:5432/testdb" } });

    const saveBtn = screen.getByRole("button", { name: /Save Secret/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(deploymentsApi.submitSecrets).toHaveBeenCalledWith("dep-1", {
        DATABASE_URL: "postgresql://localhost:5432/testdb",
      });
      expect(onSecretsUpdated).toHaveBeenCalled();
    });
  });
});

