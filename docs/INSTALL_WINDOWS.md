# Install on Windows 11 (Docker Desktop)

1. Install Docker Desktop with the WSL 2 backend: https://docs.docker.com/desktop/setup/install/windows-install/. Start it once.
2. Unzip `OCTA_HYBRID_OS_BUILD_1.0_FULL.zip`, or `git clone` the private repository.
3. Verify integrity (PowerShell):
   ```powershell
   Get-FileHash .\OCTA_HYBRID_OS_BUILD_1.0_FULL.zip -Algorithm SHA256   # compare with the published .sha256
   ```
4. Install and start:
   ```powershell
   cd OCTA-HYBRID-OS
   powershell -ExecutionPolicy Bypass -File scripts\install.ps1
   ```
   The script creates `.env` with random secrets, prints the ORCHA password, builds the containers, waits for `/api/health` and runs the self-test.
5. Open http://localhost:8080.

## Local AI on Windows
Install Ollama for Windows, run `ollama pull llama3.1`, and keep the defaults in `.env`:
`OPENAI_COMPAT_BASE_URL=http://host.docker.internal:11434/v1`. LM Studio works the same way (`http://host.docker.internal:1234/v1`).

## Notes
- Line endings: if you edit `.sh` files on Windows, keep LF endings (`.gitattributes` enforces this).
- Stop: `docker compose down`. Data is kept in the Docker volume `octa-db`.
- Not tested on Windows by the build agent. See `docs/TEST_RESULTS.md`.
