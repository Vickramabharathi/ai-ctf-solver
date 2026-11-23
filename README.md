# 🛡️ CTF Solver - Adaptive Explainable Multi-Agent AI CTF Solver

> An AI-powered Capture The Flag (CTF) platform that automatically analyzes
> cybersecurity challenges using multi-agent AI, explainable reasoning,
> self-learning memory, and personalized training analytics.

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red.svg)](https://www.sqlalchemy.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-blue.svg)](https://www.postgresql.org/)
[![JWT](https://img.shields.io/badge/Auth-JWT_RBAC-orange.svg)](https://jwt.io)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture & Design](#architecture--design)
- [Tech Stack](#tech-stack)
- [Phase Status](#phase-status)
- [Getting Started](#getting-started)
- [Database & Migrations](#database--migrations)
- [API Documentation & Testing](#api-documentation--testing)
  - [Interactive Swagger UI](#interactive-swagger-ui)
  - [cURL Command Examples](#curl-command-examples)
- [Project Structure](#project-structure)
- [Development & Verification](#development--verification)

---

## 🎯 Overview

CTF Solver is not just a chatbot — it functions like an **autonomous cybersecurity analyst**. It uses a multi-agent AI system with clean, production-ready software architecture to:

1. **Authenticate & Authorize** users via JWT and strict Role-Based Access Control (RBAC).
2. **Audit** security events, tool invocations, and attempts with an audit trail.
3. **Classify** CTF challenges by category (Web, Crypto, Forensics, Reverse, Pwn).
4. **Select & Execute** security tools dynamically in isolated execution sandboxes.
5. **Reason & Explain** findings using Explainable AI (XAI) and self-learning memory.

---

## 🏗️ Architecture & Design (Phase 2)

Phase 2 establishes the core enterprise backend architecture following **SOLID principles** and **Clean Architecture**:

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI HTTP Layer                       │
│    (Rate Limiting -> Logging -> RequestID -> CORS -> Auth)  │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                    API v1 Route Handlers                    │
│           (/api/v1/auth, /api/v1/users, /api/v1/health)     │
└──────────────────────────────┬──────────────────────────────┘
                               │ Dependency Injection
┌──────────────────────────────▼──────────────────────────────┐
│                       Service Layer                         │
│            (AuthService, UserService, AuditService)         │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                    Unit of Work (UoW)                       │
│          (Coordinates atomic multi-repo transactions)       │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                      Repository Layer                       │
│  (UserRepository, RoleRepository, AuditLogRepository, Base) │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│           SQLAlchemy 2.0 Async ORM / PostgreSQL             │
│            (users, roles, user_roles, audit_logs)           │
└─────────────────────────────────────────────────────────────┘
```

- **Separation of Concerns:** Route handlers contain zero database or business logic; requests flow from Routes -> Services -> Unit of Work -> Repositories -> Models.
- **Repository Pattern:** Fully isolates SQLAlchemy 2.0 queries, allowing swapping database engines seamlessly.
- **Unit of Work Pattern (`AbstractUnitOfWork`):** Guarantees atomicity via asynchronous Python context managers (`async with uow:`).
- **Dependency Injection:** Built-in FastAPI `Depends()` resolves DB sessions, Unit of Work, and authenticated users with role enforcement.
- **Security Guardrails:** Passwords hashed with `bcrypt`, strict complexity validator, signed JWTs with expiration, sliding-window rate limiter per IP, and correlation tracking via `X-Request-ID`.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Web Framework | FastAPI 0.115, Uvicorn (ASGI) |
| ORM & Database | SQLAlchemy 2.0 Async, asyncpg, aiosqlite |
| Migrations | Alembic 1.14 |
| Authentication | JWT (python-jose), Passlib, Bcrypt |
| Validation & Settings | Pydantic v2, Pydantic-Settings |
| Logging & Metrics | Structlog (JSON formatted), Custom Middlewares |
| Testing & Linting | Pytest, Pytest-Asyncio, Ruff |

---

## 📊 Phase Status

| Phase | Description | Status |
|---|---|---|
| **Phase 1** | Project Foundation, Settings, Custom Exceptions, Skeleton | ✅ Complete |
| **Phase 2** | Database Layer, SQLAlchemy 2.0, Alembic, JWT, RBAC, Services, UoW | ✅ Complete |
| **Phase 3** | Docker Infrastructure & Containerized Services | ⬜ Next |

---

## 🚀 Getting Started

### 1. Setup Virtual Environment & Dependencies

```bash
cd backend
python -m venv .venv

# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

# Linux / macOS:
source .venv/bin/activate

# Install all backend requirements:
pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
```

Ensure `.env` contains:
```ini
APP_ENV=development
SECRET_KEY=your-random-64-character-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

POSTGRES_USER=ctfsolver
POSTGRES_PASSWORD=ctfsolver_secret
POSTGRES_DB=ctfsolver_db
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

### 3. Run Alembic Migrations

```bash
cd backend
alembic upgrade head
```

### 4. Start the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 📖 API Documentation & Testing

### Interactive Swagger UI
When running, open your browser to:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

Click **Authorize** in Swagger UI to enter your Bearer token after logging in.

---

### cURL Command Examples

#### 1. System Health Check
```bash
curl -X GET "http://localhost:8000/api/v1/health" \
     -H "Accept: application/json"
```

#### 2. User Registration (Default 'student' Role)
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
     -H "Content-Type: application/json" \
     -d '{
       "email": "student@ctfsolver.com",
       "username": "student_alice",
       "password": "Password123!",
       "full_name": "Alice Analyst"
     }'
```

#### 3. Login & Obtain JWT Tokens
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
     -H "Content-Type: application/json" \
     -d '{
       "username_or_email": "student_alice",
       "password": "Password123!"
     }'
```
*Response contains `access_token` and `refresh_token`.*

#### 4. Access Current User Profile (`/me`)
```bash
curl -X GET "http://localhost:8000/api/v1/users/me" \
     -H "Authorization: Bearer <YOUR_ACCESS_TOKEN>"
```

#### 5. Refresh Access Token
```bash
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
     -H "Content-Type: application/json" \
     -d '{
       "refresh_token": "<YOUR_REFRESH_TOKEN>"
     }'
```

#### 6. Role-Based Access Control (RBAC) Demonstration
```bash
# Student Area (accessible with student token):
curl -X GET "http://localhost:8000/api/v1/users/student-only" \
     -H "Authorization: Bearer <STUDENT_ACCESS_TOKEN>"

# Admin Area (returns 403 Forbidden with student token):
curl -X GET "http://localhost:8000/api/v1/users/admin-only" \
     -H "Authorization: Bearer <STUDENT_ACCESS_TOKEN>"

# Admin Area (accessible with admin token):
curl -X GET "http://localhost:8000/api/v1/users/admin-only" \
     -H "Authorization: Bearer <ADMIN_ACCESS_TOKEN>"
```

#### 7. Logout
```bash
curl -X POST "http://localhost:8000/api/v1/auth/logout" \
     -H "Authorization: Bearer <YOUR_ACCESS_TOKEN>"
```

---

## 📁 Project Structure

```
CTF Solver/
├── backend/
│   ├── alembic/                       # Alembic async migration environment
│   │   ├── versions/
│   │   │   └── 001_initial_schema.py  # Initial schema: users, roles, user_roles, audit_logs
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── auth/routes.py     # Register, Login, Refresh, Logout
│   │   │       ├── users/routes.py    # Profile (/me), Admin-only, Student-only, RBAC
│   │   │       ├── health/routes.py   # Diagnostic DB connectivity & latency probe
│   │   │       └── api.py             # Router aggregator
│   │   ├── core/
│   │   │   ├── config.py              # Pydantic Settings
│   │   │   ├── security.py            # Bcrypt hashing, password validation, JWT
│   │   │   ├── logging.py             # Structlog configuration
│   │   │   ├── middleware.py          # RequestID, Logging, RateLimit middlewares
│   │   │   └── exceptions.py          # Custom application exceptions & handlers
│   │   ├── database/
│   │   │   ├── base.py                # Base Declarative & TimestampMixin
│   │   │   ├── session.py             # Async engine & sessionmaker, health probe
│   │   │   ├── models/                # User, Role, UserRole, AuditLog models
│   │   │   └── repositories/          # Generic BaseRepository, Domain Repos, UnitOfWork
│   │   ├── schemas/                   # Pydantic DTOs (Common, User, Role, Auth, Health)
│   │   ├── services/                  # Business logic (AuthService, UserService)
│   │   ├── dependencies/              # Dependency Injection (DB session, UoW, RBAC)
│   │   └── main.py                    # FastAPI entry point & lifespan
│   ├── tests/
│   │   ├── conftest.py                # Test database fixtures (isolated in-memory SQLite)
│   │   ├── test_auth.py               # Authentication & token tests
│   │   ├── test_users.py              # User profile & RBAC tests
│   │   ├── test_health.py             # Diagnostics & middleware tests
│   │   ├── test_repositories.py       # Repository & UoW unit tests
│   │   └── test_phase1.py             # Foundation tests
│   ├── alembic.ini
│   ├── pyproject.toml                 # Ruff & Pytest config
│   └── requirements.txt
├── .env.example
├── .gitignore
├── Makefile
└── README.md
```

---

## 🧪 Testing & Verification

Run the comprehensive test suite (40 unit and API tests):

```bash
cd backend
python -m pytest tests/ -v
```

Run code quality and linter checks:

```bash
ruff check .
```
