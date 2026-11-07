# Install on Ubuntu 24.04 x86_64 (or a Minisforum Linux server)

## Option A — Docker Compose (recommended)
Prerequisite: Docker Engine + the Compose v2 plugin (https://docs.docker.com/engine/install/ubuntu/). Installing Docker is your decision; the OCTA scripts never change host configuration.

```bash
git clone git@github.com:<you>/OCTA-HYBRID-OS.git && cd OCTA-HYBRID-OS   # or unzip OCTA_HYBRID_OS_BUILD_1.0_FULL.zip
sha256sum -c SHA256SUMS.txt          # verify file integrity
bash scripts/install.sh              # generates .env with random secrets, builds, starts, runs the self-test
```
Open `http://<server-ip>:8080`. To use another port: `OCTA_PORT=9000 bash scripts/install.sh`. When you access OCTA from other machines, add their origin to `CORS_ORIGINS` in `.env`.

### Local AI (Ollama on the same server)
```bash
ollama pull llama3.1
# .env (defaults already point here):
OCTA_AI_PROVIDER=openai-compatible
OPENAI_COMPAT_BASE_URL=http://host.docker.internal:11434/v1
OPENAI_COMPAT_MODEL=llama3.1
```
Ollama must listen on an address the container can reach (`OLLAMA_HOST=0.0.0.0` in Ollama's service environment). Then run `docker compose up -d`. The provider can also be changed at runtime in Settings.

### Operations
| Task | Command |
|---|---|
| Status / health | `docker compose ps` · `curl localhost:8080/api/health` |
| Self-test | `docker compose exec backend python /opt/octa/scripts/selftest.py --base http://localhost:8001 --env /dev/null` |
| Logs | `docker compose logs -f backend` |
| Migrations (also automatic on start) | `docker compose exec backend python migrate.py` |
| Sample data | `docker compose exec backend python /opt/octa/scripts/seed_sample.py` |
| Backup | `docker compose exec mongo mongodump --archive > octa.archive` |
| Stop | `docker compose down` (data persists in volume `octa-db`) |

## Option B — bare metal (user-level, no Docker)
Requires Python 3.11+, Node 20 + yarn, and MongoDB 7 reachable locally.
```bash
cp .env.example backend/.env       # fill JWT_SECRET, VAULT_MASTER_KEY, ADMIN_PASSWORD; MONGO_URL=mongodb://localhost:27017
cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements-portable.txt
uvicorn server:app --host 0.0.0.0 --port 8001 &
cd ../frontend && yarn install && REACT_APP_BACKEND_URL=http://localhost:8001 yarn build
npx serve -s build -l 3000          # or any static server
python3 ../scripts/selftest.py --base http://localhost:8001 --env ../backend/.env
```
