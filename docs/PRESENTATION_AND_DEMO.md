# Presentation Deck, Architecture Diagrams & Demonstration Script

## 1. Final Presentation Slide Outline

1. **Title Slide:** Adaptive Explainable Multi-Agent AI CTF Solver with Self-Learning Memory and Personalized Training Analytics.
2. **Motivation & Problem Statement:** Limits of single-agent solvers, unsafe shell execution, unverified flags, and absence of pedagogical tutoring.
3. **Research Objectives:** Safe Docker execution, collaborative multi-agent calibration, ChromaDB RAG, 5-method flag verification, XAI coaching, and production DevSecOps.
4. **System Architecture Overview:** Clean Architecture backend, PostgreSQL + ChromaDB, LangGraph workflows, React UI, Prometheus + Grafana.
5. **Security & Isolation Engineering:** CWE-22 archive defense, tool allowlist validator, non-root containers, Fernet encryption, CoT stripping.
6. **Multi-Agent Reasoning & Self-Correction Loop:** 8 domain specialists, weighted Judge consensus, `FailureAnalyzer`, `ReflectionAgent`, and `RetryController`.
7. **Self-Learning RAG & Autonomous Flag Verification:** 7-factor memory ranking and 5 independent verification criteria (zero unverified AI flags).
8. **AI Coach & 8-Domain Learning Analytics:** Beginner/Intermediate/Expert modes, XAI cards, SVG Skill Radar, adaptive paths, MD/HTML/PDF reports.
9. **DevSecOps, Monitoring & Benchmarks:** GitHub Actions CI/CD, `/metrics` Prometheus + Grafana, 175 automated tests, concurrency & evaluation data.
10. **Live Demonstration & Conclusion:** End-to-end solve + tutor walkthrough, comparative evaluation, future work, and Q&A.

---

## 2. Core System Diagrams (Mermaid)

### 2.1 High-Level Deployment & System Architecture Diagram
```mermaid
flowchart TB
    User["User Browser / CTF Learner"] --> Nginx["Nginx Reverse Proxy (80/443 + Security Headers)"]
    Nginx --> FE["Frontend Container (React 18 + Vite)"]
    Nginx --> API["Backend Container (FastAPI + LangGraph Workers)"]
    API --> PG["PostgreSQL 16 (45+ Tables / Alembic 001-010)"]
    API --> Redis["Redis 7 Cache"]
    API --> Chroma["ChromaDB Vector Store (RAG Memories)"]
    API --> Sandbox["Docker Security Tool Sandbox (ctfuser, Non-Root)"]
    API --> LLM["Multi-Provider LLM Layer (OpenAI / Claude / Gemini / DeepSeek / Ollama / Mock)"]
    Prom["Prometheus (15s Scrape /metrics)"] --> API
    Graf["Grafana Dashboards"] --> Prom
```

### 2.2 End-to-End LangGraph Autonomous Solving & Coaching Workflow Diagram
```mermaid
flowchart LR
    S1["1. Solve Challenge (RAG Plan + Phase 6 Tool)"] --> S2["2. Evaluate Results (FlagDetector)"]
    S2 --> S3{"3. Verify Candidate Flag"}
    S3 -->|"Retry Allowed"| S1
    S3 -->|"Verified or Budget Done"| S4["4. Generate Write-up (MD / HTML / PDF)"]
    S4 --> S5["5. Update Memory (Sanitized, No CoT)"]
    S5 --> S6["6. Finish & Metrics"]
    S6 --> C1["AI Coach 6-Node Pipeline -> XAI + 8-Domain Skills + Reports"]
```

### 2.3 Sequence Diagram (Challenge Upload -> Autonomous Solve -> AI Coach)
```mermaid
sequenceDiagram
    actor U as Learner
    participant API as FastAPI Router
    participant LG as LangGraph Solver
    participant Sandbox as ExecutionService
    participant DB as PostgreSQL + ChromaDB
    participant Coach as AI Coach Pipeline

    U->>API: POST /api/v1/challenges/{id}/upload
    API->>DB: Save ChallengeFile & Provision Workspace
    U->>API: POST /api/v1/solver/start/{id}
    API->>LG: Invoke 6-Node Solver StateGraph
    LG->>DB: Query RAG Memories (RetrievalService)
    LG->>Sandbox: Execute Approved Tool (strings/file/readelf)
    Sandbox-->>LG: Normalized stdout + exit_code
    LG->>LG: Independent Multi-Method Flag Verification
    LG->>DB: Persist SolvedChallenge, Writeup (MD/HTML/PDF), Strategy Memory
    API-->>U: Verified Flag + Session Timeline
    U->>API: POST /api/v1/coach/chat ("Why did AI choose this tool?")
    API->>Coach: Run 6-Node Coaching Graph
    Coach-->>U: Grounded XAI Summary (No CoT) + Updated Skill Radar
```

### 2.4 Simplified Database Entity-Relationship (ER) Diagram
```mermaid
erDiagram
    USERS ||--o{ LEARNING_PROFILES : owns
    USERS ||--o{ SKILL_ASSESSMENTS : tracked_in
    USERS ||--o{ COACHING_SESSIONS : conducts
    USERS ||--o{ PROGRESS_REPORTS : receives
    CHALLENGES ||--o{ CHALLENGE_FILES : contains
    CHALLENGES ||--o{ EXECUTION_JOBS : runs
    CHALLENGES ||--o{ SOLVED_CHALLENGES : solved_by
    SOLVED_CHALLENGES ||--o{ SOLUTION_HISTORY : logs
    SOLVED_CHALLENGES ||--o{ VERIFICATION_HISTORY : verifies
    SOLVED_CHALLENGES ||--o{ WRITEUPS : generates
    MEMORY_RECORDS ||--o{ MEMORY_VERSIONS : versions
```

### 2.5 Use Case Diagram (Flowchart Representation)
```mermaid
flowchart LR
    Learner((CTF Learner)) --> UC1["Upload & Analyze Challenge"]
    Learner --> UC2["Run Autonomous Solver & Inspect Flag Verification"]
    Learner --> UC3["Ask AI Coach (Beginner / Intermediate / Expert)"]
    Learner --> UC4["Download Write-ups & Learning Reports (PDF/HTML/MD)"]
    Admin((Platform Admin)) --> UC5["Manage Users, Plugins & Tool Registry"]
    Admin --> UC6["Monitor Grafana Metrics & Trigger Backups"]
```

---

## 3. Complete 14-Stage Live Demonstration Script

Run the automated full-platform demonstration directly from the repository:
```bash
cd backend
.\.venv\Scripts\Activate.ps1
python ..\scripts\demo_e2e.py
```

Or walk through interactively in the Frontend (`http://localhost`):
1. **Challenge Upload:** Create a challenge and upload `vault.bin` containing `HTB{full_platform_demo_verified}`.
2. **Static Analysis & AI Classification:** Inspect extracted ELF/strings evidence and SOC classification confidence score.
3. **Multi-Agent Collaboration & Reflection:** Open **Agent Dashboard** / **Self-Correction Loop** to view specialist JSON assessments and Judge consensus.
4. **Autonomous Solver & Flag Verification:** Open **Autonomous Solver**, enter Challenge ID, click **Start Autonomous Solve**, review timeline transitions, verification badge, and download Markdown/HTML/PDF write-ups.
5. **AI Coach & Personalized Analytics:** Switch to **AI Coach & Learning**, select *Beginner Mode* -> click *"Why did the AI choose this tool?"*, verify zero-CoT XAI breakdown, click **Load Learning Dashboard** to view the 8-Domain SVG Skill Radar, weak/strong areas, recommendations, and export a Weekly PDF Report.
