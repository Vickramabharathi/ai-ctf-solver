# ============================================
# CTF Solver - Makefile
# ============================================
# Common commands for development workflow.
# Usage: make <command>
#
# NOTE: On Windows, use 'make' from Git Bash or WSL,
#       or run the commands directly in PowerShell.
# ============================================

.PHONY: help install run test lint format clean

# Default target - shows available commands
help: ## Show this help message
	@echo "CTF Solver - Available Commands:"
	@echo "================================"
	@echo "  make install   - Install backend dependencies"
	@echo "  make run       - Start the FastAPI development server"
	@echo "  make test      - Run all tests"
	@echo "  make lint      - Run Ruff linter"
	@echo "  make format    - Auto-format code with Ruff"
	@echo "  make clean     - Remove cache files"
	@echo "  make docker-up - Start all Docker containers"
	@echo "  make docker-dn - Stop all Docker containers"

# ---- Backend ----
install: ## Install backend dependencies
	cd backend && pip install -r requirements.txt

run: ## Start FastAPI dev server
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test: ## Run tests
	cd backend && python -m pytest tests/ -v

lint: ## Run Ruff linter
	cd backend && ruff check .

format: ## Auto-format code
	cd backend && ruff format .

clean: ## Remove Python cache files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true

# ---- Docker (Phase 2) ----
docker-up: ## Start Docker containers
	docker compose up -d

docker-dn: ## Stop Docker containers
	docker compose down

docker-build: ## Build Docker images
	docker compose build

docker-logs: ## View Docker container logs
	docker compose logs -f
