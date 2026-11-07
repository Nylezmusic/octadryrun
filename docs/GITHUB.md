# Pushing to a PRIVATE GitHub repository "OCTA-HYBRID-OS"

The release ZIP already contains a Git repository: one commit on branch `main`, annotated tag `v1.0.0-build1`. No remote is configured.

## Option 1 — GitHub CLI
```bash
unzip OCTA_HYBRID_OS_BUILD_1.0_FULL.zip && cd OCTA-HYBRID-OS
git log --oneline && git tag -n            # verify the commit SHA and tag match RELEASE_INFO.json
gh auth login
gh repo create OCTA-HYBRID-OS --private --source=. --remote=origin --push
git push origin --tags
```

## Option 2 — Web UI + git
1. On github.com, choose **New repository** → name `OCTA-HYBRID-OS` → visibility **Private** → do NOT initialise it with a README.
2. Then:
```bash
cd OCTA-HYBRID-OS
git remote add origin git@github.com:<your-user>/OCTA-HYBRID-OS.git
git push -u origin main
git push origin v1.0.0-build1
```
3. Check: Settings → General → "Danger Zone" shows **Change visibility: currently Private**.

## Verify after the push
```bash
git ls-remote origin            # main and refs/tags/v1.0.0-build1 point to the release commit SHA
sha256sum -c SHA256SUMS.txt     # every file intact
```
Never commit `.env`. It is already listed in `.gitignore`.
