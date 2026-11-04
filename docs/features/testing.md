# Running the Automated Test Suite

We have a centralized bash script that automatically discovers and runs all 20 test files across the 5 test suites in the monorepo. It automatically resolves the correct Python environment.

**Usage (from Git Bash or WSL):**
```mermaid
graph LR
    A[run_all_tests.sh] --> B{Flags?}
    B -->|None| C[Run all suites]
    B -->|--unit| D[Run only unit tests]
    B -->|--verbose| E[Detailed output]
    B -->|--failfast| F[Stop on first failure]
```

| Flag | Command | Description |
|------|---------|-------------|
| *(None)* | `bash scripts/run_all_tests.sh` | Run all test suites across the monorepo |
| `--unit` | `bash scripts/run_all_tests.sh --unit` | Skip integration tests (faster) |
| `--verbose` | `bash scripts/run_all_tests.sh --verbose` | Enable verbose pytest output |
| `--failfast`| `bash scripts/run_all_tests.sh --failfast` | Stop immediately on the first test failure |

---

For exhaustive acceptance criteria, quality gates, and subsystem test matrices across all 6 member domains, see:
👉 **[Product Verification Plan](file:///home/appdev/AgentCloud/docs/PRODUCT_VERIFICATION_PLAN.md)**
