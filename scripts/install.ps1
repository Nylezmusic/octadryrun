# OCTA HYBRID OS — installer for Windows 11 with Docker Desktop (WSL 2 backend).
# Run in PowerShell from the repository root:  powershell -ExecutionPolicy Bypass -File scripts\install.ps1
# Uses Docker Compose only. It does not change system settings, partitions, firmware, EFI or boot order.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$Port = if ($env:OCTA_PORT) { $env:OCTA_PORT } else { "8080" }

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw "Docker Desktop is required: https://docs.docker.com/desktop/setup/install/windows-install/" }
docker compose version | Out-Null

function New-Hex { $b = New-Object byte[] 32; [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); ($b | ForEach-Object { $_.ToString("x2") }) -join "" }

if (-not (Test-Path ".env")) {
  $pw = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 20 | ForEach-Object { [char]$_ })
  (Get-Content ".env.example") `
    -replace '^JWT_SECRET=.*', "JWT_SECRET=$(New-Hex)" `
    -replace '^VAULT_MASTER_KEY=.*', "VAULT_MASTER_KEY=$(New-Hex)" `
    -replace '^ADMIN_PASSWORD=.*', "ADMIN_PASSWORD=$pw" `
    -replace '^CORS_ORIGINS=.*', "CORS_ORIGINS=http://localhost:$Port" | Set-Content ".env" -Encoding ascii
  $email = (Select-String -Path ".env" -Pattern '^ADMIN_EMAIL=(.*)').Matches[0].Groups[1].Value
  Write-Host "Created .env with fresh secrets. ORCHA login: $email / $pw"
  Write-Host "Store this password now and back up VAULT_MASTER_KEY from .env."
}

$env:OCTA_PORT = $Port
docker compose up -d --build
Write-Host "Waiting for health check..."
for ($i = 0; $i -lt 90; $i++) {
  try { Invoke-RestMethod "http://localhost:$Port/api/health" -TimeoutSec 3 | Out-Null; break } catch { Start-Sleep 2 }
}
Invoke-RestMethod "http://localhost:$Port/api/health"
docker compose exec -T backend python /opt/octa/scripts/selftest.py --base http://localhost:8001 --env /dev/null
if ($LASTEXITCODE -ne 0) { throw "Self-test reported failures" }
Write-Host "OCTAVY PRISM is running at http://localhost:$Port"
