#!/usr/bin/env bash
set -euo pipefail

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_ROOT="${BACKUP_ROOT:-./backups/${TIMESTAMP}}"
mkdir -p "${BACKUP_ROOT}"

echo "[1/3] Backing up PostgreSQL database..."
if docker ps --format '{{.Names}}' | grep -q '^ctf_solver_postgres$'; then
  docker exec ctf_solver_postgres pg_dump -U "${POSTGRES_USER:-ctfsolver}" "${POSTGRES_DB:-ctfsolver_db}" \
    | gzip > "${BACKUP_ROOT}/postgres_${TIMESTAMP}.sql.gz"
else
  echo "WARNING: ctf_solver_postgres container not running; skipping live pg_dump."
fi

echo "[2/3] Backing up Vector Database (ChromaDB) & Challenge Workspaces..."
tar -czf "${BACKUP_ROOT}/chroma_and_workspaces_${TIMESTAMP}.tar.gz" \
  -C . \
  $( [ -d backend/chroma_data ] && echo "backend/chroma_data" ) \
  $( [ -d backend/workspaces ] && echo "backend/workspaces" ) 2>/dev/null || true

echo "[3/3] Backing up protected configuration snapshot..."
if [ -f .env ]; then
  install -m 600 .env "${BACKUP_ROOT}/.env.bak"
fi

sha256sum "${BACKUP_ROOT}"/* > "${BACKUP_ROOT}/SHA256SUMS" 2>/dev/null || true
echo "Backup complete at ${BACKUP_ROOT}"
