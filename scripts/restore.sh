#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <backup_directory>"
  exit 1
fi

BACKUP_DIR="$1"
echo "[1/3] Verifying backup checksums..."
if [ -f "${BACKUP_DIR}/SHA256SUMS" ]; then
  (cd "${BACKUP_DIR}" && sha256sum -c SHA256SUMS)
fi

echo "[2/3] Restoring PostgreSQL database..."
SQL_FILE="$(find "${BACKUP_DIR}" -name 'postgres_*.sql.gz' | head -n 1)"
if [ -n "${SQL_FILE}" ] && docker ps --format '{{.Names}}' | grep -q '^ctf_solver_postgres$'; then
  gunzip -c "${SQL_FILE}" | docker exec -i ctf_solver_postgres psql -U "${POSTGRES_USER:-ctfsolver}" "${POSTGRES_DB:-ctfsolver_db}"
fi

echo "[3/3] Restoring ChromaDB & Challenge Workspaces..."
TAR_FILE="$(find "${BACKUP_DIR}" -name 'chroma_and_workspaces_*.tar.gz' | head -n 1)"
if [ -n "${TAR_FILE}" ]; then
  tar -xzf "${TAR_FILE}" -C .
fi

echo "Disaster recovery restore completed successfully from ${BACKUP_DIR}."
