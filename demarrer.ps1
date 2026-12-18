Set-Location $PSScriptRoot
.\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE = "1"

if (-not (Get-Process "Docker Desktop" -ErrorAction SilentlyContinue)) {
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
}
Write-Host "Attente de Docker..."
$ok = $false
for ($i = 0; $i -lt 36; $i++) {
    docker info *> $null
    if ($LASTEXITCODE -eq 0) { $ok = $true; break }
    Start-Sleep 5
}
if (-not $ok) { Write-Host "Docker ne repond pas apres 3 minutes."; return }

docker compose up -d
docker compose ps
python -c "from qdrant_client import QdrantClient; print('Articles indexes :', QdrantClient('localhost', port=6333, check_compatibility=False).count('droit_famille').count)"
ollama list
