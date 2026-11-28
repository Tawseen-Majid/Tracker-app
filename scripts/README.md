# scripts/

| File | Purpose |
|---|---|
| `check.sh` | run all backend and frontend checks (Linux/Git Bash) |
| `smoke_test.sh` | stub post-deploy check of `/api/health` (extend in the CD stage) |
| `export_openapi.py` | regenerate `contracts/openapi.yaml` (separate PR, everyone reviews) |
| `ownership.py` | regenerate `OWNERSHIP.md` and `.github/CODEOWNERS` from the member list |
