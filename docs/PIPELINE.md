# CI/CD pipeline

The pipeline has twelve stages, in this order. Stages 1 to 10 run on every pull request and on every push to `main` (`.github/workflows/ci.yml`). Stages 11 and 12 run automatically after a successful `ci` run on `main` (`.github/workflows/cd.yml`). A failing stage stops the pipeline and, for stages 2 to 10, blocks the merge because each CI job is a required status check on `main`.

```
PR / push -> 2 Gitleaks -> 3 Lint -> 4 Format -> 5 Hadolint -> 6 Tests -> 7 SonarCloud -> 8 Snyk -> 9 Build -> 10 Trivy
                                                                                                          |
                                          merge to main, ci green ->  11 Push to ECR -> 12 Deploy + smoke test (+ auto rollback)
```

| # | Job name (as shown in GitHub) | Tool | Workflow | Blocks on |
|---|---|---|---|---|
| 1 | Pull request, review, protected `main` | GitHub ruleset `protect-main`, Dependabot | repository settings | direct push, missing review, failing required check |
| 2 | `2. Secret scan (Gitleaks)` | Gitleaks 8.21.2, full history | `ci.yml` | any secret |
| 3 | `3. Lint (ESLint, Ruff)` | ESLint, Ruff | `ci.yml` | any lint error |
| 4 | `4. Format check (Prettier)` | Prettier, `ruff format --check` | `ci.yml` | unformatted code |
| 5 | `5. Dockerfile lint (Hadolint) (backend / frontend)` | Hadolint, threshold warning | `ci.yml` | any warning or error |
| 6 | `6. Unit tests and coverage` | pytest-cov (fails under 70%), Vitest coverage (thresholds in `vite.config.ts`) | `ci.yml` | failing test, low coverage |
| 7 | `7. Static analysis (SonarCloud)` | SonarCloud, `sonar.qualitygate.wait=true` | `ci.yml` | failed quality gate |
| 8 | `8. Dependency scan (Snyk)` | Snyk, `--severity-threshold=high` (npm and pip) | `ci.yml` | high or critical vulnerability |
| 9 | `9. Build image (backend / frontend)` | Docker Buildx, image saved as artifact | `ci.yml` | build failure |
| 10 | `10. Image scan (Trivy, backend / frontend)` | Trivy, HIGH and CRITICAL, exit code 1 | `ci.yml` | high or critical vulnerability |
| 11 | `11. Push image to ECR` | `scripts/push_images.sh`, OIDC role `tracker-ci-role` | `cd.yml` | push failure (tags are immutable) |
| 12 | `12. Rolling deploy, smoke test, auto rollback` | `scripts/deploy.sh`, `scripts/smoke_test.sh`, OIDC role `tracker-deploy-role` | `cd.yml` | failed deploy or smoke test, then automatic rollback |

Jobs depend on each other with `needs:`, so a failure stops everything after it. The images scanned in stage 10 are the exact images pushed in stage 11 (they are passed between workflows as artifacts), so what ships is what was scanned.

## Versioning

`v<VERSION>.<ci run number>`: the major and minor come from the `VERSION` file in the repository root (currently `1.0`), the patch is the number of the `ci` run that built the images (for example `v1.0.48`). Every image is pushed with two tags, the full git SHA and that version. ECR tag immutability makes a tag permanent.

## Deploy, smoke test and rollback

1. `deploy.sh` checks that both images exist in ECR, reads the current tag from SSM (`/tracker/image-tag`) as the previous version and stores the production Compose file in SSM.
2. It writes the new tag to SSM and starts an Auto Scaling instance refresh (`MinHealthyPercentage` 100, `MaxHealthyPercentage` 200, warm-up 180 s). New instances boot from the launch template, read the tag from SSM, pull from ECR and start `docker-compose.prod.yml`. The load balancer only sends traffic to targets that pass their health checks, so the application stays available.
3. `smoke_test.sh` runs against the load balancer URL: health endpoint, frontend `/healthz` and `#root` in `index.html`, then a real flow through the API (register, login, create project, ticket, read back, board, clean up).
4. On any failure the script prints `Deploy of <tag> FAILED`, deploys the previous tag with the same method, runs the smoke test again and exits with an error so the `cd` run is red. If no previous tag exists it stops with an error.
5. The `rollback` workflow (`workflow_dispatch`, input `image_tag`) runs the same script with a chosen tag.

Both `cd` and `rollback` use the `deploy` concurrency group, so two deployments never run at the same time (the second waits for the first).

## Required checks on `main`

The ruleset's required status checks are the job names above, entered exactly as GitHub shows them (matrix jobs are listed per service, for example `5. Dockerfile lint (Hadolint) (backend)`). Because SonarCloud's free plan only analyses `main` and pull requests, `ci.yml` triggers on `pull_request` and on pushes to `main` only.

## Where the secrets and identities are

- GitHub **variables** (not secret): `AWS_REGION`, `AWS_CI_ROLE_ARN`, `AWS_DEPLOY_ROLE_ARN`, `ASG_NAME`, `ALB_URL`.
- GitHub **secrets**: `SONAR_TOKEN`, `SNYK_TOKEN`.
- AWS access: OIDC only (`aws-actions/configure-aws-credentials` with `role-to-assume`). There are no AWS access keys in GitHub.
- Runtime secrets: SSM Parameter Store SecureString `/tracker/database-url` and `/tracker/jwt-secret`, read by the instance role at boot.
