```mermaid
graph TD
    %% STYLING
    classDef frontend fill:#0f4c75,stroke:#3282b8,stroke-width:2px,color:#fff
    classDef backend fill:#1f4068,stroke:#e43f5a,stroke-width:2px,color:#fff
    classDef docker fill:#005073,stroke:#107dac,stroke-width:2px,color:#fff
    classDef external fill:#222,stroke:#666,stroke-width:2px,color:#fff
    classDef ai fill:#5b2c83,stroke:#9b59b6,stroke-width:2px,color:#fff

    %% EXTERNAL ENTITIES
    User(("👤 User")):::external
    GitHub[["🐙 GitHub API"]]:::external

    %% PHASE 1: UI & ORCHESTRATION
    subgraph "Phase 1: User Interface & Control Plane"
        UI["💻 Streamlit Dashboard<br/>(Auto-starts background services)"]:::frontend
        Backend{"⚙️ FastAPI Backend<br/>(Port 8000)"}:::backend
        
        UI == "HTTP REST / SSE Stream" ==> Backend
    end

    %% PHASE 2: REPOSITORY ANALYSIS
    subgraph "Phase 2: Ephemeral Analysis"
        Analyzer["🐳 Ephemeral Analyzer Container<br/>(Clones Repo & Detects Stack)"]:::docker
        
        Backend -- "1. Trigger Analysis" --> Analyzer
        Analyzer -. "2. Return JSON Report" .-> Backend
    end

    %% PHASE 3: EXECUTION PIPELINE
    subgraph "Phase 3: Secure Testing Pipeline"
        Tester{"🛠️ Docker-Tester API<br/>(Port 9999)"}:::backend
        Sandbox["🔒 Secure Execution Sandbox<br/>(Runs User Application)"]:::docker
        
        Backend -- "3. Deploy & Test" --> Tester
        Tester == "4. Provision & Monitor" ==> Sandbox
        Sandbox -. "Live Telemetry" .-> Backend
    end

    %% PHASE 4: AI REMEDIATION
    subgraph "Phase 4: Automated Remediation Loop"
        Agent["🤖 Gemini AI Agent<br/>(Fixes Broken Code)"]:::ai
        
        Tester -. "5. Report Failure" .-> Backend
        Backend -- "6. Trigger Fixes" --> Agent
        Agent -- "7. Modify Files via SandboxTools" --> Sandbox
    end

    %% CONNECTIONS
    User -- "Interacts with" --> UI
    Backend == "Auth & Sync Repos" ==> GitHub
```