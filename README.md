<<<<<<< HEAD
# 🛡️ CTF Solver - Adaptive Explainable Multi-Agent AI CTF Solver

> An AI-powered Capture The Flag (CTF) platform that automatically analyzes
> cybersecurity challenges using multi-agent AI, explainable reasoning,
> self-learning memory, and personalized training analytics.

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red.svg)](https://www.sqlalchemy.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-blue.svg)](https://www.postgresql.org/)
[![JWT](https://img.shields.io/badge/Auth-JWT_RBAC-orange.svg)](https://jwt.io)
[![Storage](https://img.shields.io/badge/Storage-Isolated_Workspaces-blue.svg)](https://github.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture & Design](#architecture--design)
- [Tech Stack](#tech-stack)
- [Phase Status](#phase-status)
- [Challenge & Workspace System (Phase 3)](#challenge--workspace-system-phase-3)
- [Static Analysis & Intelligence Engine (Phase 4)](#static-analysis--intelligence-engine-phase-4)
- [API Documentation & Testing](#api-documentation--testing)
  - [Workspace Folder Structure](#workspace-folder-structure)
  - [Security & Threat Mitigations](#security--threat-mitigations)
- [API Documentation & Testing](#api-documentation--testing)
  - [Interactive Swagger UI](#interactive-swagger-ui)
  - [cURL Command Examples](#curl-command-examples)
- [Project Structure](#project-structure)
- [Development & Verification](#development--verification)

---

## 🎯 Overview

CTF Solver functions as an **autonomous cybersecurity analyst** built on Clean Architecture and SOLID design principles. It provides:

1. **Authentication & RBAC:** JWT authentication, bcrypt hashing, and role guards (`admin`, `student`, `instructor`).
2. **Challenge & Workspace Management:** Multi-format file ingestion (ELF, PE, PCAP, ZIP, TAR, 7z, images), cryptographic integrity hashing (SHA-256/MD5), automatic archive extraction, Zip Slip defense, and isolated directory structures.
3. **Audit Trails:** Immutable logging of security events, challenge creations, uploads, and resets.
4. **Future AI Analysis:** Secure, pre-isolated workspaces ready for specialized LangGraph agents.

---

## 🏗️ Architecture & Design

```
┌────────────────────────────────────────────────────────────────────────┐
│                          FastAPI Web Layer                             │
│     Rate Limiter ──> Access Logger ──> RequestID ──> CORS ──> Router   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                       API v1 Route Handlers                            │
│   ├── /api/v1/auth        (Register, Login, Refresh, Logout)           │
│   ├── /api/v1/users       (Profile /me, RBAC Guards, Admin List)       │
│   ├── /api/v1/challenges  (CRUD, File Uploads, File Tree, Reset)       │
│   └── /api/v1/health      (Live DB Query & Subsystem Health Probe)     │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Dependency Injection (FastAPI Depends)
┌───────────────────────────────────▼────────────────────────────────────┐
│                          Service Layer                                 │
│   ├── ChallengeService: Challenge lifecycle & workspace coordination   │
│   ├── FileUploadService: Ingestion, validation, hashing, extraction   │
│   ├── WorkspaceService: Workspace folder creation, reset, cleanup      │
│   ├── ArchiveService: Safe unpacker (ZIP, TAR, GZ, 7z)                 │
│   ├── ValidationService: Size limits, MIME detection, malware scan hook│
│   └── AuthService / UserService: Authentication & user administration  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                    Unit of Work Pattern (UoW)                          │
│     SqlAlchemyUnitOfWork: Coordinates atomic multi-repo transactions   │
└───────────────────┬────────────────────────────────┬───────────────────┘
                    │                                │
    ┌───────────────▼────────────────┐   ┌───────────▼────────────────┐
    │      ChallengeRepository       │   │   ChallengeFileRepository  │
    │   - Search, filter, relations  │   │   - SHA256 duplicate guard │
    └───────────────┬────────────────┘   └───────────┬────────────────┘
                    │                                │
    ┌───────────────▼────────────────┐   ┌───────────▼────────────────┐
    │      WorkspaceRepository       │   │     ArtifactRepository     │
    │   - Workspace status & state   │   │   - Extracted tool outputs │
    └───────────────┬────────────────┘   └───────────┬────────────────┘
                    │                                │
┌───────────────────▼────────────────────────────────▼───────────────────┐
│                 Storage Abstraction Layer (Pluggable)                  │
│       AbstractStorageProvider <── LocalStorageProvider (S3 / MinIO)    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                     Isolated Challenge Workspaces                      │
│   /workspaces/challenge_{id}/(uploads, analysis, output, logs, ...)    │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Phase Status

| Phase | Description | Status |
|---|---|---|
| **Phase 1** | Project Foundation, Settings, Custom Exceptions, Skeleton | ✅ Complete |
| **Phase 2** | Database Layer, SQLAlchemy 2.0, Alembic, JWT, RBAC, Services, UoW | ✅ Complete |
| **Phase 3** | Secure Challenge Upload & Isolated Workspace Management | ✅ Complete (68 tests passing) |
| **Phase 4** | Static Analysis & Challenge Intelligence Engine | ✅ Complete (93 tests passing) |
| **Phase 5** | Explainable Multi-Agent AI Challenge Classification Engine (LangGraph) | ✅ Complete (113 tests passing) |
| **Phase 6** | Autonomous Security Tool Execution Engine (Docker Sandbox) | ✅ Complete (132 tests passing) |
| **Phase 7** | Autonomous Multi-Agent Cybersecurity Reasoning System | ✅ Complete (141 tests passing) |
| **Phase 8** | Self-Correcting AI Reasoning & Adaptive Strategy Optimization | ✅ Complete (153 tests passing) |
| **Phase 9** | Self-Learning Memory & Retrieval-Augmented Generation (RAG) | ✅ Complete (163 tests passing) |
| **Phase 10** | Autonomous CTF Solving & Verified Flag Validation | ✅ Complete (170 tests passing) |
| **Phase 11** | AI Coach, Explainability & Personalized Learning Analytics | ✅ Complete (175 tests passing) |
| **Phase 12** | Production Deployment, DevSecOps, Monitoring & Research Evaluation | ✅ Complete (179 tests passing) |

---

## 📁 Challenge & Workspace System (Phase 3)

### Workspace Folder Structure
Every challenge provisioned on the platform receives a dedicated directory:
```
/workspaces/
└── challenge_0001/
    ├── uploads/        # Immutable user-submitted raw files (never overwritten)
    ├── analysis/       # Extracted archive contents & decompiled source
    ├── output/         # Tool execution outputs (nmap XML, ghidra projects)
    ├── logs/           # Solver execution and agent step logs
    ├── reports/        # Auto-generated markdown/PDF vulnerability reports
    └── artifacts/      # Captured flags, memory dumps, proof-of-concept files
```

### Security & Threat Mitigations
- **Zip Slip Defense (CWE-22):** Every member in an uploaded archive (ZIP, TAR, GZ, 7z) is resolved against the canonical destination directory via `validate_safe_path()`. Attempted escapes like `../../evil.sh` are immediately blocked with `400 Bad Request`.
- **Decompression Bomb (Zip Bomb) Protection:** Enforces a maximum total uncompressed size limit (default 500 MB) and member file count limit (default 1000 files).
- **MIME & Magic Bytes Inspection:** Inspects binary headers for true format verification (`\x7fELF`, `MZ`, `\xd4\xc3\xb2\xa1` PCAP, `7z\xbc\xaf\x27\x1c`, `PK\x03\x04`, `%PDF-`).
- **Filename Sanitization:** Strips directory separators, null bytes, and non-printable characters via `sanitize_filename()`.
- **Duplicate Upload Prevention:** Computes SHA-256 and MD5 hashes; duplicate files within the same challenge return `409 Conflict`.
- **Malware Scanning Hook:** Pluggable interface capable of integrating with ClamAV or VirusTotal.

---

## 📖 API Documentation & Testing

### Interactive Swagger UI
Open your browser to:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

### cURL Command Examples

#### 1. Register & Login (Obtain Bearer Token)
```bash
# Register
curl -X POST "http://localhost:8000/api/v1/auth/register" \
     -H "Content-Type: application/json" \
     -d '{
       "email": "analyst@ctfsolver.com",
       "username": "analyst",
       "password": "Password123!",
       "full_name": "Security Analyst"
     }'

# Login
curl -X POST "http://localhost:8000/api/v1/auth/login" \
     -H "Content-Type: application/json" \
     -d '{
       "username_or_email": "analyst",
       "password": "Password123!"
     }'
```

#### 2. Create a Challenge (Automatically Provisions Workspace)
```bash
curl -X POST "http://localhost:8000/api/v1/challenges" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "Reverse Engineering Crackme",
       "description": "Find the hidden license key validation routine",
       "difficulty": "medium",
       "expected_category": "reverse",
       "author": "Crackmes.one",
       "source_platform": "Custom",
       "tags": ["x86_64", "anti_debug", "stripped"],
       "points": 250
     }'
```

#### 3. Upload a Binary File
```bash
curl -X POST "http://localhost:8000/api/v1/challenges/1/upload" \
     -H "Authorization: Bearer <TOKEN>" \
     -F "files=@crackme.elf"
```

#### 4. Upload an Archive (ZIP / TAR / 7z) with Auto-Extraction
```bash
curl -X POST "http://localhost:8000/api/v1/challenges/1/upload" \
     -H "Authorization: Bearer <TOKEN>" \
     -F "files=@challenge_bundle.zip"
```

#### 5. Inspect Workspace File Tree
```bash
curl -X GET "http://localhost:8000/api/v1/challenges/1/files" \
     -H "Authorization: Bearer <TOKEN>"
```

#### 6. Reset Challenge Workspace (Preserves Raw Uploads)
```bash
curl -X POST "http://localhost:8000/api/v1/challenges/1/workspace/reset" \
     -H "Authorization: Bearer <TOKEN>"
```

#### 7. Delete Challenge & Physical Workspace
```bash
curl -X DELETE "http://localhost:8000/api/v1/challenges/1" \
     -H "Authorization: Bearer <TOKEN>"
```

---

## 🔍 Static Analysis & Intelligence Engine (Phase 4)

The Challenge Intelligence Engine performs automated, safe static analysis across uploaded files and workspaces to prepare high-quality structured evidence for future multi-agent reasoning.

### Pipeline Architecture

```
Challenge Files Ready
        │
        ▼
File Intelligence Gathering (MetadataService: SHA256, SHA1, MD5, CRC32, MIME, Magic Bytes, Encoding)
        │
        ▼
Mathematical Entropy Scoring (EntropyService: Shannon Entropy, Chunked Variations, Packed Detection)
        │
        ▼
Plugin Matching & Dispatch (AnalyzerRegistry: Strategy Pattern, Applicable Analyzers Filtering)
        │
        ▼
Static Analyzers Execution (File, Strings, Entropy, IOC, HashID, ELF, PE, Binwalk, PDF, Exif, Office, Yara)
        │
        ▼
Evidence & Indicator Extraction (EvidenceService: Severity Scoring, IOCService: CTF Flags, IPs, URLs, Wallets)
        │
        ▼
Result Normalization (Standardized JSON output, Category Likelihood Voting)
        │
        ▼
PostgreSQL Persistence (AnalysisJobs, AnalysisResults, Plugins, Indicators, Evidence, ToolExecutions)
```

### Static Analysis Plugins (Modular & Pluggable)

| Plugin Name | Category | Primary Functionality | Tool / Engine |
|---|---|---|---|
| `file` | `metadata` | File format, MIME type, magic bytes, text/binary classification | `filetype`, magic bytes |
| `strings` | `forensics` | Printable ASCII and UTF-16 strings, security keyword matching | Regex, heuristic scoring |
| `entropy` | `entropy` | Mathematical Shannon entropy (0.0-8.0), sliding window, packer heuristics | `EntropyService` |
| `ioc` | `ioc` | CTF Flags (`flag{}`, `HTB{}`, `picoCTF{}`), IPs, URLs, Domains, Wallets, Secrets | `IOCService` |
| `hashid` | `crypto` | Identifies MD5, SHA1, SHA256, bcrypt, NTLM with Hashcat & John modes | `HashService` |
| `elf` | `binary` | ELF headers, sections, symbols, NX/PIE/Canary/RELRO mitigations | `pyelftools` |
| `pe` | `binary` | Windows PE32/PE32+ headers, section entropy, imported DLLs/APIs, ASLR/DEP | `pefile` |
| `binwalk` | `forensics` | Scans for embedded signatures (ZIP, 7z, GZ, PNG, JPG, ELF, PE, PDF, SQLite) | Pure Python scanner |
| `pdf` | `forensics` | PDF structure, metadata, encryption, dangerous streams (`/JavaScript`, `/Launch`) | Stream & object parser |
| `exif` | `forensics` | Image dimensions, EXIF tags, comments, trailing data detection | Header unpacker |
| `office` | `forensics` | Microsoft Office OpenXML docProps, author, revision, embedded VBA macros | XML parser |
| `yara` | `general` | Heuristic rules for PHP webshells, base64 executables, NOP sleds | Regex pattern matcher |
| `readelf` | `binary` | Disassembles/inspects ELF section headers and program segments | System CLI / pyelftools |
| `objdump` | `binary` | Symbol tables and disassembly inspection | System CLI / pyelftools |

---

### Phase 4 cURL Command Examples

#### 1. Start Static Analysis Job
```bash
curl -X POST "http://localhost:8000/api/v1/analysis/1/start" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"enabled_plugins": ["file", "strings", "entropy", "ioc", "hashid", "binwalk", "elf", "pe"]}'
```

#### 2. Get Analysis Job Status
```bash
curl -X GET "http://localhost:8000/api/v1/analysis/1" \
     -H "Authorization: Bearer <TOKEN>"
```

#### 3. Get Normalized Results from All Plugins
```bash
curl -X GET "http://localhost:8000/api/v1/analysis/1/results" \
     -H "Authorization: Bearer <TOKEN>"
```

#### 4. Get Discovered CTF Flags & Indicators (IOCs)
```bash
curl -X GET "http://localhost:8000/api/v1/analysis/1/iocs?indicator_type=FLAG" \
     -H "Authorization: Bearer <TOKEN>"
```

#### 5. Get Technical Evidence Weighted by Severity
```bash
curl -X GET "http://localhost:8000/api/v1/analysis/1/evidence?min_severity=HIGH" \
     -H "Authorization: Bearer <TOKEN>"
```

#### 6. Get AI-Ready Challenge Intelligence Summary
```bash
curl -X GET "http://localhost:8000/api/v1/analysis/1/summary" \
     -H "Authorization: Bearer <TOKEN>"
```

---

## 🧠 Explainable Multi-Agent AI Classification Engine (Phase 5)

Built with **LangGraph** and a multi-provider AI abstraction layer (`OpenAI`, `Claude`, `Gemini`, `DeepSeek`, `Ollama`, and `Mock` for hermetic tests):

```
START ─▶ Evidence Reader ─▶ Triage Classifier ─▶ Confidence Evaluator ─▶ SOC Lead Judge ─▶ Specialist Selector ─▶ Strategy Planner ─▶ Store Result ─▶ END
```

---

## 🛠️ Autonomous Security Tool Execution Engine (Phase 6)

Executes 22 whitelisted cybersecurity tools inside isolated, resource-throttled Docker containers (`docker/Dockerfile.tools`) with zero shell injection exposure and normalized JSON outputs.

### Execution Architecture

```
AI Execution Plan ─▶ ToolValidationService ─▶ ToolRegistryService ─▶ SandboxService / DockerService ─▶ Isolated Container (/workspace) ─▶ OutputParserService ─▶ PostgreSQL Telemetry
```

### Phase 6 cURL Command Examples

#### 1. List Registered Security Tools
```bash
curl -X GET "http://localhost:8000/api/v1/tools/registry" \
     -H "Authorization: Bearer <TOKEN>"
```

#### 2. Execute Security Tool in Isolated Docker Sandbox
```bash
curl -X POST "http://localhost:8000/api/v1/tools/execute" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"challenge_id": 1, "tool_name": "strings", "target_file": "uploads/target.bin", "arguments": ["-a"]}'
```

#### 3. Query Execution Job Status, Results, Logs & Metrics
```bash
curl -X GET "http://localhost:8000/api/v1/tools/jobs/1" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/tools/results/1" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/tools/logs/1" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/tools/metrics/1" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/tools/history?challenge_id=1" -H "Authorization: Bearer <TOKEN>"
```

## 🧠 Autonomous Multi-Agent Cybersecurity Reasoning System (Phase 7)

Collaboratively evaluates every challenge using **8 independent, replaceable domain specialist agents** orchestrated via **LangGraph**, followed by cross-agent confidence calibration, **Judge Agent** conflict resolution, **Planner Agent** non-exploitative roadmap synthesis, and **AgentMemoryStore** persistence.

### Specialist Agents
`CryptoAgent`, `WebSecurityAgent`, `ReverseEngineeringAgent`, `ForensicsAgent`, `BinaryExploitationAgent`, `SteganographyAgent`, `OSINTAgent`, `MiscAgent`.

### Phase 7 cURL Examples
```bash
# List all 8 specialist agents
curl -X GET "http://localhost:8000/api/v1/reasoning/agents" -H "Authorization: Bearer <TOKEN>"

# Run collaborative multi-agent reasoning session
curl -X POST "http://localhost:8000/api/v1/reasoning/1/run" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{}'

# Inspect latest consensus decision, timeline, confidence graph, and solving plan
curl -X GET "http://localhost:8000/api/v1/reasoning/1/latest" -H "Authorization: Bearer <TOKEN>"
```

---

## 🔄 Self-Correcting AI Reasoning & Strategy Optimization (Phase 8)

12-node stateful **LangGraph** workflow (`MemorySaver` checkpointer) that executes approved Phase 6 tools inside Docker sandboxes, independently verifies solutions (`SuccessVerificationService`), diagnoses failed attempts (`FailureAnalyzer`), reflects with concise evidence-based summaries (`ReflectionAgent`), re-ranks non-duplicate strategies (`StrategyOptimizer`), enforces configurable retry/timeout limits (`RetryController`), and supports human-in-the-loop checkpoints (`/approve` / `/stop`).

### Phase 8 cURL Examples
```bash
# Start self-correcting session
curl -X POST "http://localhost:8000/api/v1/reasoning/1/start" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"max_retries": 3, "require_human_approval": false}'

# Query session, attempts, failures, and strategies
curl -X GET "http://localhost:8000/api/v1/reasoning/1" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/reasoning/1/attempts" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/reasoning/1/failures" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/reasoning/1/strategies" -H "Authorization: Bearer <TOKEN>"

# Approve waiting checkpoint or stop session
curl -X POST "http://localhost:8000/api/v1/reasoning/1/approve" -H "Authorization: Bearer <TOKEN>"
curl -X POST "http://localhost:8000/api/v1/reasoning/1/stop" -H "Authorization: Bearer <TOKEN>"
```

---

## 🧠 Self-Learning Memory & RAG Engine (Phase 9)

Persistent vector memory (`ChromaVectorStore` with future adapters for Pinecone, Weaviate, Milvus, Qdrant) + multi-model embeddings (`Sentence Transformers`, `OpenAI`, `BGE`, `E5`, `Nomic`) + 7-factor `RankingService` + Fernet sensitive metadata encryption + Chain-of-Thought exclusion.

### Phase 9 cURL Examples
```bash
# Store searchable versioned memory
curl -X POST "http://localhost:8000/api/v1/memory/store" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"memory_type":"challenge_memory","title":"Weak RSA","content_summary":"Cube root attack for RSA e=3","category":"Cryptography","tools_used":["RsaCtfTool"]}'

# Execute RAG query and inspect performance statistics
curl -X POST "http://localhost:8000/api/v1/rag/query" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"query":"RSA small exponent e=3 PEM","category":"Cryptography","top_k":5}'
curl -X GET "http://localhost:8000/api/v1/memory/statistics" -H "Authorization: Bearer <TOKEN>"
```

---

## 🎯 Autonomous CTF Solving & Verified Flag Validation (Phase 10)

End-to-end 6-node LangGraph autonomous solving workflow (`Solve Challenge` -> `Evaluate Results` -> `Verify Candidate Flag` -> `Generate Write-up` -> `Update Memory` -> `Finish`) that retrieves RAG memories, executes approved Phase 6 sandbox tools, detects known and custom regex flag formats, enforces independent multi-method flag verification (`CHALLENGE_VALIDATION`, `EXPECTED_FORMAT`, `PLATFORM_RESPONSE`, `USER_CONFIRMATION`, `INTERNAL_CONSISTENCY`), generates structured Markdown/HTML/PDF write-ups, and persists learning outcomes.

### Phase 10 cURL Examples
```bash
# Start autonomous solving workflow for challenge #1
curl -X POST "http://localhost:8000/api/v1/solver/start/1" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"custom_flag_patterns":["ACMECTF\\{[A-Za-z0-9_]+\\}"],"max_retries":4}'

# Inspect timeline, verification evidence, generated write-up, and metrics
curl -X GET "http://localhost:8000/api/v1/solver/1/timeline" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/solver/1/verification" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/solver/1/writeup" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/solver/metrics" -H "Authorization: Bearer <TOKEN>"
```

---

## 🎓 AI Coach, Explainability & Personalized Learning Analytics (Phase 11)

Transforms the autonomous CTF solver into an adaptive cybersecurity tutor with a 6-node LangGraph workflow (`Learning Analysis` → `Skill Assessment` → `Recommendation Generator` → `Explanation Generator` → `Coach Response` → `Progress Update`), Beginner/Intermediate/Expert guidance modes, 8-category skill radar assessment, personalized learning paths, and Markdown/HTML/PDF reports without exposing chain-of-thought.

### Architecture Diagram
```mermaid
flowchart LR
    A["Learning Analysis"] --> B["Skill Assessment (8 Domains)"]
    B --> C["Recommendation Generator"]
    C --> D["Explanation Generator (XAI / No CoT)"]
    D --> E["Coach Response (Beginner/Intermediate/Expert)"]
    E --> F["Progress Update & Reports"]
```

### Updated Folder Structure (Phase 10–11 Additions)
```text
backend/app/
├── coach/
│   ├── explainability.py         # XAI engine, tutor intents, CoT stripping
│   ├── analytics_engine.py       # 8-domain skill scoring, adaptive paths, MD/HTML/PDF reports
│   └── langgraph_coach.py        # 6-node LangGraph coaching workflow
├── solver/
│   ├── flag_detector.py          # Configurable default & custom regex scanner
│   ├── writeup_generator.py      # Write-up MD/HTML/pure-Python PDF 1.4 generator
│   ├── orchestrator_components.py# Planner, evaluator, verifier, completion manager
│   └── langgraph_solver.py       # 6-node autonomous CTF solver graph
├── services/coach_services.py    # CoachService, LearningAnalyticsService, RecommendationService, ...
└── api/v1/coach/routes.py        # /api/v1/coach/{chat,profile,recommendations,skills,progress,reports,explain,metrics}
frontend/src/components/
├── SolverDashboard.jsx           # Autonomous solver KPIs, timeline, verification, exports
└── CoachDashboard.jsx            # Interactive tutor, XAI drawer, 8-domain SVG radar, reports
```

### Phase 11 cURL Examples & Security/Performance Summary
```bash
# Ask the AI Coach a contextual tutoring question
curl -X POST "http://localhost:8000/api/v1/coach/chat" \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"question":"Why did the AI choose this tool?","challenge_id":1,"difficulty_mode":"beginner","guidance_style":"hints_only"}'

# Inspect 8-domain skills, recommendations, progress, and weekly PDF/HTML/Markdown report
curl -X GET "http://localhost:8000/api/v1/coach/skills" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/coach/recommendations" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/coach/progress" -H "Authorization: Bearer <TOKEN>"
curl -X GET "http://localhost:8000/api/v1/coach/reports?report_type=weekly" -H "Authorization: Bearer <TOKEN>"
```
- **Security Review:** Enforces JWT authentication across all `/api/v1/coach/*` routes, strips chain-of-thought tokens via `MemorySecurityService.strip_or_reject_cot`, escapes HTML outputs (`html.escape`) against stored XSS, and executes zero shell commands from tutoring logic.
- **Performance Benchmarks:** Pure-Python PDF/HTML/Markdown report generation completes in < 250 ms; coaching sessions log real-time latency (`response_time_ms`) via `/api/v1/coach/metrics`.

---

## 🚀 Production Deployment, DevSecOps, Monitoring & Research Evaluation (Phase 12)

Full production container stack ([docker-compose.yml](docker-compose.yml), [k8s/deployment.yaml](k8s/deployment.yaml)), GitHub Actions DevSecOps pipeline ([.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml)), Prometheus `/metrics` + Grafana provisioned dashboard, correlation ID logging, backup/recovery automation (`scripts/backup.sh`, `scripts/restore.sh`, `scripts/backup.ps1`), Locust/k6 load suites, live benchmarks (`scripts/evaluate_platform.py`), and comprehensive academic documentation:

- [Final Year Project Report & Research Evaluation](docs/FINAL_YEAR_PROJECT_REPORT.md)
- [Production Operations, Security & Deployment Guide](docs/OPERATIONS_AND_DEPLOYMENT_GUIDE.md)
- [Presentation Slides, Mermaid Diagrams & 14-Stage Demo Script](docs/PRESENTATION_AND_DEMO.md)

### Production Quick-Start
```bash
cp .env.example .env
docker build -f docker/Dockerfile.tools -t ctf-tools-sandbox:latest .
docker compose up -d --build
# Access: Frontend/API Gateway http://localhost | Prometheus http://localhost:9090 | Grafana http://localhost:3001
```

---

## 🧪 Testing & Verification

Run the complete test suite (unit, security, plugin, sandbox, AI, multi-agent, self-correction, and API integration tests):

```bash
cd backend
python -m pytest tests/ -v
```

Run code quality and linter checks:

```bash
ruff check .
```
=======
# ai-ctf-solver
>>>>>>> cbc9744996492eef678ce7e9a744a363a36d0e15
