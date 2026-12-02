# scripts/

All shell scripts use `set -euo pipefail` and must pass ShellCheck (`shellcheck scripts/*.sh`).

| File | Purpose | Used by |
|---|---|---|
| `smoke_test.sh` | Post-deploy smoke test (pipeline stage 12): waits for `/api/health`, checks the frontend, runs a real register, login, project, ticket and board flow, then cleans up. Usage: `smoke_test.sh [BASE_URL]` | `deploy.sh`, local use |
| `deploy.sh` | Rolling deploy of an image tag with smoke test and automatic rollback to the previous tag. Needs `AWS_REGION`, `ASG_NAME`, `ALB_URL`. Usage: `deploy.sh TAG` | `cd.yml`, `rollback.yml` |
| `push_images.sh` | Tags the scanned images with the git SHA and the semantic version and pushes them to ECR, skipping tags that already exist. Usage: `push_images.sh VERSION SHA` | `cd.yml` (stage 11) |
| `instance_bootstrap.sh` | EC2 user data: installs Docker, Compose and the CloudWatch agent, reads secrets and the image tag from SSM, logs in to ECR, starts `docker-compose.prod.yml`, waits for a healthy backend. Log: `/var/log/tracker-bootstrap.log` | launch template |
| `loadtest.sh` | Apache Bench load test to demonstrate scale-out and scale-in. Usage: `loadtest.sh BASE_URL [seconds] [concurrency]` | manual |
| `check.sh` | Runs all backend and frontend checks before a PR (Linux, macOS, Git Bash) | developers |
| `export_openapi.py` | Regenerates `contracts/openapi.yaml` (separate PR, everyone reviews) | developers |
| `ownership.py` | Generator from the original scaffold that writes `OWNERSHIP.md` and `.github/CODEOWNERS` from a member list; no longer part of the workflow | historical |
