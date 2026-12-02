param(
    [string]$BackupRoot = ".\backups\$(Get-Date -Format 'yyyyMMdd_HHmmss')"
)

New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null
Write-Host "[1/3] Checking PostgreSQL container..."
$pgRunning = docker ps --format "{{.Names}}" 2>$null | Select-String -Pattern "^ctf_solver_postgres$"
if ($pgRunning) {
    docker exec ctf_solver_postgres pg_dump -U ctfsolver ctfsolver_db > "$BackupRoot\postgres.sql"
} else {
    Write-Host "PostgreSQL container not running; copying local sqlite/dev DB if present."
    if (Test-Path "backend\ctf_solver.db") {
        Copy-Item "backend\ctf_solver.db" "$BackupRoot\ctf_solver.db"
    }
}

Write-Host "[2/3] Archiving ChromaDB & Workspaces..."
$paths = @()
if (Test-Path "backend\chroma_data") { $paths += "backend\chroma_data" }
if (Test-Path "backend\workspaces") { $paths += "backend\workspaces" }
if ($paths.Count -gt 0) {
    Compress-Archive -Path $paths -DestinationPath "$BackupRoot\vectors_and_workspaces.zip" -Force
}

Write-Host "[3/3] Archiving configuration..."
if (Test-Path ".env") {
    Copy-Item ".env" "$BackupRoot\.env.bak"
}

Write-Host "Backup complete: $BackupRoot"
