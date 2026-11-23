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
- [Getting Started](#getting-started)
- [Challenge & Workspace System (Phase 3)](#challenge--workspace-system-phase-3)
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
| **Phase 4** | Docker Sandbox & Security Tool Execution Engine | ⬜ Next |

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

## 🧪 Testing & Verification

Run the complete test suite (68 unit, security, and integration tests):

```bash
cd backend
python -m pytest tests/ -v
```

Run code quality and linter checks:

```bash
ruff check .
```
