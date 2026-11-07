#!/bin/bash
# Release archive integrity check (read-only on /app/release)
set -u
R=/app/release
Z=$R/OCTA_HYBRID_OS_BUILD_1.0_FULL.zip
T=$(mktemp -d)
echo "TMP=$T"
ACT=$(sha256sum $Z | cut -d' ' -f1)
EXP=$(python3 -c "import json;print(json.load(open('$R/RELEASE_INFO.json'))['sha256'])")
echo "zip sha256 actual=$ACT expected=$EXP"; [ "$ACT" = "$EXP" ] && echo "PASS sha match" || echo "FAIL sha mismatch"
echo ".sha256 file: $(cat $Z.sha256)"
cd $T && unzip -q $Z && ls
ROOT=$(ls -d $T/*/ | head -1); echo "ROOT=$ROOT"; cd $ROOT
sha256sum -c SHA256SUMS.txt --quiet && echo "PASS SHA256SUMS" || echo "FAIL SHA256SUMS"
git log --oneline -3; git tag; git rev-parse HEAD; git status --short | head
echo "--- .env files:"; find . -name ".env" -o -name ".env.*" | grep -v example
echo "--- node_modules:"; find . -name node_modules -type d | head
echo "--- emergentbase in package.json:"; grep -c "emergentbase" frontend/package.json
echo "--- emergent/posthog in index.html:"; grep -in "emergent\|posthog" frontend/public/index.html
echo "--- secret scan:"
for k in JWT_SECRET VAULT_MASTER_KEY ADMIN_PASSWORD EMERGENT_LLM_KEY; do
  v=$(grep "^$k=" /app/backend/.env | cut -d= -f2- | tr -d '"')
  [ -z "$v" ] && { echo "$k empty"; continue; }
  n=$(grep -rlF -- "$v" . 2>/dev/null | wc -l)
  ng=$(git log -p --all 2>/dev/null | grep -cF -- "$v")
  echo "$k: files=$n gitlog_hits=$ng"
done
echo "--- emergentintegrations in requirements:"; grep -n emergent backend/requirements*.txt
ls scripts docs 2>/dev/null
