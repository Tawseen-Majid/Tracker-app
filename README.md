# Tracker

A ticket tracker built as a small containerised microservices application and run through a complete DevSecOps workflow on AWS. Group 4 final project.

- **Live application:** http://tracker-alb-1952484556.ap-southeast-2.elb.amazonaws.com (health: `/api/health` for the backend, `/healthz` for the frontend)
- **Repository:** https://github.com/Tawseen-Majid/Tracker-app
- **Submission PDF:** [`Group4.pdf`](Group4.pdf) (architecture diagram, numbered and labelled screenshots, live link, findings report)

The grading focus is the DevOps and security practice around the app, so the app is intentionally small: React 18 + Vite + TypeScript frontend (served by nginx), FastAPI + SQLAlchemy 2 backend, PostgreSQL (RDS on AWS).

## Contents

1. [Architecture at a glance](#architecture-at-a-glance)
2. [Repository layout](#repository-layout)
3. [Branching strategy and review rules](#branching-strategy-and-review-rules)
4. [Run the stack locally](#run-the-stack-locally)
5. [The 12-stage pipeline](#the-12-stage-pipeline)
6. [Shell scripts](#shell-scripts)
7. [Containers](#containers)
8. [Deploy from scratch on AWS](#deploy-from-scratch-on-aws)
9. [Operate: deploy, roll back, scale, monitor](#operate-deploy-roll-back-scale-monitor)
10. [Tear everything down](#tear-everything-down)
11. [Security](#security)
12. [Troubleshooting](#troubleshooting)
13. [Known limitations](#known-limitations)
14. [Team](#team)

## Architecture at a glance

```
 Internet ──HTTP :80──> Application Load Balancer (public subnets, 2 AZs)
                          │  /api/*  -> backend target group  :8000  (health: /api/health)
                          │  default -> frontend target group :8080  (health: /healthz)
                          v
         Auto Scaling Group tracker-asg (min 2, max 4, CPU 40% target tracking)
         EC2 t3.micro in PRIVATE app subnets, one per AZ, each running docker compose:
              nginx frontend :8080      FastAPI backend :8000
                          │
                          v
                RDS PostgreSQL tracker-db (private DB subnets, only tracker-app may connect)

 GitHub Actions ──OIDC──> tracker-ci-role     -> push images to ECR (immutable tags)
                └─OIDC──> tracker-deploy-role -> SSM image-tag + ASG instance refresh + smoke test + auto rollback
 CloudWatch: logs /tracker/backend and /tracker/frontend, dashboard "tracker", 3 alarms -> SNS email
```

A drawn version with every AWS service, subnet and the 12 pipeline stages is page 2 of [`Group4.pdf`](Group4.pdf). Design reasoning is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Repository layout

```
backend/            FastAPI app (app/modules/{auth,projects,tickets,board,collab}), Alembic migrations, tests, Dockerfile
frontend/           React app (src/features/*), nginx.conf, tests, Dockerfile
contracts/          openapi.yaml (frozen API), events.md, README.md
scripts/            deploy.sh, smoke_test.sh, push_images.sh, instance_bootstrap.sh, loadtest.sh, check.sh
docker-compose.yml          local stack (one command)
docker-compose.prod.yml     the same stack as run on the EC2 instances (images from ECR, logs to CloudWatch)
.github/workflows/  ci.yml (stages 2-10), cd.yml (stages 11-12), rollback.yml (manual rollback)
docs/               ARCHITECTURE.md, PIPELINE.md, AWS_DEPLOYMENT.md, STORAGE.md
infra/              pointer to the AWS rebuild guide
SECURITY.md         security policy, scanner thresholds, accepted findings
VERSION             major.minor part of the release version (the patch is the CI run number)
```

## Branching strategy and review rules

- **`main`** is the only long-lived branch and is always deployable. Every merge to `main` is deployed automatically.
- Work happens on short-lived **feature branches** named `feat/<topic>`, `fix/<topic>`, `docs/<topic>` or `demo/<topic>`, branched from `main`.
- All changes enter `main` through a **pull request** with at least **one reviewer from the group**. Direct pushes to `main` are blocked.
- `main` is protected by a GitHub **ruleset** (`protect-main`): pull request required, no force pushes, and every CI job is a **required status check**. A failing stage (secret found, lint error, failed quality gate, high or critical vulnerability) blocks the merge.
- Commits keep their authors (merge commits, no squashing), so the history shows each member's contribution. Dependabot opens weekly dependency PRs that go through the same checks.
- Use the PR template in `.github/PULL_REQUEST_TEMPLATE.md`. Never commit `.env` or any secret (see [Security](#security)).

## Run the stack locally

Requirements: Docker with Compose v2.

```bash
cp .env.example .env          # Windows cmd: copy .env.example .env
# edit .env: set POSTGRES_PASSWORD and JWT_SECRET to your own long random values
docker compose up --build      # first start builds both images and runs the Alembic migration
```

Open http://localhost:8080 (frontend, proxies `/api` to the backend), http://localhost:8000/docs (API docs). Stop with `Ctrl+C`; `docker compose down -v` also removes the database volume.

Smoke test the running stack (Linux, macOS or Git Bash; needs `curl` and `jq`):

```bash
scripts/smoke_test.sh http://localhost:8080
```

### Developing without Docker

Requirements: Python 3.12+, Node 20+. This uses SQLite, so no database is needed.

**Linux / macOS / Git Bash**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # set JWT_SECRET; for SQLite set DATABASE_URL=sqlite:///./dev.db
uvicorn app.main:app --reload --port 8000     # http://localhost:8000/docs

# second terminal
cd frontend
npm ci
npm run dev                                    # http://localhost:5173
```

**Windows (cmd)**

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
rem edit .env: set JWT_SECRET, and DATABASE_URL=sqlite:///./dev.db for a quick start
uvicorn app.main:app --reload --port 8000

rem second terminal
cd frontend
npm ci
npm run dev
```

PostgreSQL (Docker, shared database, migrations): see [`docs/STORAGE.md`](docs/STORAGE.md).

### Checks to run before every PR

Linux / Git Bash: `scripts/check.sh`. Windows cmd:

```bat
cd backend && ruff check . && ruff format --check . && pytest --cov
cd ..\frontend && npm run lint && npm run format:check && npm run typecheck && npm test
```

Shell scripts must also pass ShellCheck: `shellcheck scripts/*.sh`.

## The 12-stage pipeline

Stages 1 to 10 run on every pull request and on every push to `main` (`ci.yml`). Stages 11 and 12 run automatically after a successful `ci` run on `main` (`cd.yml`). Each stage is its own job, in this order, and each CI job is a required status check on `main`.

| # | Stage (job name) | Tool | Fails the pipeline on |
|---|---|---|---|
| 1 | Version control | GitHub PRs, ruleset on `main`, Dependabot | direct push to `main`, missing review, any failing required check |
| 2 | Secret scan | Gitleaks (full history, `fetch-depth: 0`) | any secret found |
| 3 | Lint | ESLint (frontend), Ruff (backend) | any lint error |
| 4 | Format check | Prettier, `ruff format --check` | unformatted code |
| 5 | Dockerfile lint | Hadolint (per service) | any warning or error |
| 6 | Unit tests and coverage | pytest + coverage (min 70%), Vitest + coverage thresholds | failing test or coverage under threshold |
| 7 | Static analysis | SonarCloud with `sonar.qualitygate.wait=true` | failed quality gate |
| 8 | Dependency scan | Snyk (`--severity-threshold=high`) | high or critical vulnerability |
| 9 | Image build | Docker Buildx (per service), image saved as an artifact | build error |
| 10 | Image scan | Trivy (HIGH, CRITICAL), exit code 1 | high or critical vulnerability |
| 11 | Push image to ECR | `scripts/push_images.sh` via the `tracker-ci-role` OIDC role | push error; existing tags are never overwritten (immutable) |
| 12 | Rolling deploy, smoke test, auto rollback | `scripts/deploy.sh` via the `tracker-deploy-role` OIDC role | failed deploy or failed smoke test, which triggers an automatic rollback |

**Versions and tags.** Each image gets two tags: the git commit SHA and a semantic version `v<VERSION>.<run number>` (for example `v1.0.48`, where `1.0` comes from the `VERSION` file). ECR tag immutability is on, so a tag can never be silently replaced; `latest` is not used.

**Rolling deploy and automatic rollback.** `scripts/deploy.sh` stores the new tag in SSM Parameter Store, starts an Auto Scaling instance refresh that launches new instances before terminating old ones (100% minimum healthy, up to 200% capacity), then runs `scripts/smoke_test.sh` against the load balancer URL. If any step fails, the script redeploys the previous tag (kept in SSM as `/tracker/previous-image-tag`), re-runs the smoke test and marks the pipeline failed.

**Manual rollback.** GitHub, Actions, `rollback`, *Run workflow*, enter an existing image tag (for example `v1.0.41`). It runs the same `deploy.sh` with that tag.

Details for each stage are in [`docs/PIPELINE.md`](docs/PIPELINE.md).

## Shell scripts

All scripts use `set -euo pipefail` and are ShellCheck-clean.

| Script | What it does | Where it runs |
|---|---|---|
| `scripts/smoke_test.sh [BASE_URL]` | Waits for `/api/health`, checks the frontend (`/healthz`, `#root` in `index.html`), then runs a real user flow (register, login, create project, create ticket, read it back, see it on the board, clean up). Exits 1 with `SMOKE TEST FAILED: ...` | Pipeline stage 12, and locally |
| `scripts/deploy.sh TAG` | Rolling deploy with smoke test and automatic rollback (see above) | `cd.yml`, `rollback.yml` |
| `scripts/push_images.sh VERSION SHA` | Tags the scanned images with SHA and version and pushes them to ECR, skipping tags that already exist | `cd.yml` stage 11 |
| `scripts/instance_bootstrap.sh` | EC2 user data: installs Docker, Compose and the CloudWatch agent, reads secrets and the image tag from SSM, logs in to ECR, starts `docker-compose.prod.yml`, waits until the backend is healthy | Launch template |
| `scripts/loadtest.sh URL [seconds] [concurrency]` | Apache Bench load against the load balancer to demonstrate scale-out and scale-in | Manually |
| `scripts/check.sh` | Runs all backend and frontend checks before a PR | Locally |

## Containers

- **Backend** (`backend/Dockerfile`): multi-stage build (virtualenv in a builder stage), pinned `python:3.12.16-slim-trixie`, OS packages upgraded, non-root user `app` (uid 10001), `HEALTHCHECK` on `/api/health`.
- **Frontend** (`frontend/Dockerfile`): multi-stage build (Node build stage, then nginx), pinned `nginxinc/nginx-unprivileged` (runs as uid 101 on port 8080), `HEALTHCHECK` on `/healthz`.
- A `.dockerignore` exists at the repository root and in each service folder. No image uses the `latest` tag.
- `docker-compose.yml` runs the whole stack locally with one command. `docker-compose.prod.yml` is the production variant used on the instances: images come from ECR, config from `/opt/tracker/app.env`, and logs go to CloudWatch with the `awslogs` driver.

## Deploy from scratch on AWS

The full, copy-pasteable commands with every configuration choice (VPC, subnets, route tables, security groups, launch template, Auto Scaling Group, load balancer, IAM, monitoring) are in **[`docs/AWS_DEPLOYMENT.md`](docs/AWS_DEPLOYMENT.md)**. Summary of the order and the values this project uses (region `ap-southeast-2`, zones `a` and `b`):

1. **Prerequisites.** AWS CLI logged in (`aws login --profile tracker` or any profile with admin rights), `export MSYS_NO_PATHCONV=1` in Git Bash on Windows, a budget alert (Billing, Budgets).
2. **Network.** VPC `10.0.0.0/16`; public subnets `10.0.1.0/24` and `10.0.2.0/24`; private app subnets `10.0.11.0/24` and `10.0.12.0/24`; private DB subnets `10.0.21.0/24` and `10.0.22.0/24`; Internet gateway, one NAT gateway in the first public subnet; public route table to the IGW, app route table to the NAT, DB subnets local only.
3. **Security groups.** `tracker-alb` (80 from the internet), `tracker-app` (8080 and 8000 from `tracker-alb` only), `tracker-db` (5432 from `tracker-app` only). No SSH anywhere; use SSM Session Manager.
4. **ECR and RDS.** Two repositories `tracker-backend` and `tracker-frontend` with `IMMUTABLE` tags and scan on push. RDS PostgreSQL 16 `db.t4g.micro`, private, encrypted. Store `database-url` and `jwt-secret` as SSM **SecureString** parameters under `/tracker/`.
5. **IAM, no access keys.** `tracker-instance-role` (ECR pull, SSM read, CloudWatch write, SSM core), the GitHub OIDC identity provider, `tracker-ci-role` (ECR push only) and `tracker-deploy-role` (SSM parameters under `/tracker/*` and the ASG). Trust policies allow only this repository's `main` branch.
6. **Launch template** `tracker-lt`: `t3.micro`, Amazon Linux 2023, instance profile, `tracker-app` security group, IMDSv2 required, user data `scripts/instance_bootstrap.sh`.
7. **Load balancer.** Internet-facing ALB `tracker-alb` in the two public subnets; target groups `tracker-frontend-tg` (8080, `/healthz`) and `tracker-backend-tg` (8000, `/api/health`), health check every 15 s; listener `:80` forwards to the frontend with a priority-10 rule sending `/api/*` to the backend.
8. **Auto Scaling group** `tracker-asg` in the two app subnets, min 2 (created at 0 and raised by the first deploy), max 4, health check type ELB (grace 180 s), target tracking policy `cpu-40` (average CPU 40%).
9. **Monitoring.** Log groups `/tracker/backend` and `/tracker/frontend` (14 days), SNS topic `tracker-alerts` with an email subscription, alarms `tracker-alb-5xx`, `tracker-unhealthy-hosts` and `tracker-high-cpu`, dashboard `tracker`.
10. **GitHub settings.** Repository **variables** `AWS_REGION`, `AWS_CI_ROLE_ARN`, `AWS_DEPLOY_ROLE_ARN`, `ASG_NAME`, `ALB_URL`; repository **secrets** `SONAR_TOKEN` and `SNYK_TOKEN`; the `protect-main` ruleset with every CI job as a required check.
11. **First deploy.** Merge a PR to `main`. `ci` runs, then `cd` pushes `v<VERSION>.<n>`, scales the empty group to 2, waits for healthy targets, runs the smoke test and prints `SMOKE TEST PASSED`. Allow 8 to 12 minutes. Open the load balancer URL.

> GitHub's OIDC `sub` claim can include numeric IDs, for example `repo:OWNER@<owner id>/REPO@<repo id>:ref:refs/heads/main`. If `AssumeRoleWithWebIdentity` is denied, read the exact subject in CloudTrail and list it, together with the plain `repo:OWNER/REPO:ref:refs/heads/main` form, in both role trust policies.

## Operate: deploy, roll back, scale, monitor

| Task | How |
|---|---|
| Deploy a change | Open a PR, get a review, merge. Everything after the merge is automatic. |
| Roll back | Automatic on a failed smoke test. Manual: Actions, `rollback`, enter an older tag. List tags with `aws ecr describe-images --repository-name tracker-backend`. |
| Shell on an instance | EC2 console, Connect, Session Manager (or `aws ssm start-session --target <instance-id>`). Bootstrap log: `/var/log/tracker-bootstrap.log`. |
| Failure-tolerance test | Run `while true; do curl -s -o /dev/null -w "%{http_code}\n" http://<ALB>/api/health; sleep 1; done`, terminate one instance in the EC2 console, watch the ASG replace it. |
| Load test | `scripts/loadtest.sh http://<ALB> 900 200` from a machine with Apache Bench. Watch the `tracker` dashboard and the ASG activity history; scale-in follows about 15 minutes after the load stops. |
| Alarm test | `aws cloudwatch set-alarm-state --alarm-name tracker-alb-5xx --state-value ALARM --state-reason "Demo"`, then set it back to `OK`. |
| Save money without deleting | `aws autoscaling update-auto-scaling-group --auto-scaling-group-name tracker-asg --min-size 0 --desired-capacity 0`. The next merge or a run of `rollback` brings it back to 2. |
| Logs | CloudWatch Logs groups `/tracker/backend` and `/tracker/frontend`, one stream per instance. |

The AWS account used for this project has an 8 vCPU limit for this instance family, so the group can run at most 4 `t3.micro` instances in practice (scale-out to the maximum showed a quota error in the activity history).

## Tear everything down

Run this only when grading is finished. Keep the stack running until then. Use the same shell session (or re-create the variables from the console IDs). The order matters because of dependencies; if a delete fails with a dependency error, wait a minute and run it again.

```bash
export AWS_REGION=ap-southeast-2 AWS_DEFAULT_REGION=ap-southeast-2 MSYS_NO_PATHCONV=1

# 1. Compute and load balancing
aws autoscaling delete-auto-scaling-group --auto-scaling-group-name tracker-asg --force-delete
ALB_ARN=$(aws elbv2 describe-load-balancers --names tracker-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 delete-load-balancer --load-balancer-arn "$ALB_ARN"
sleep 60
for tg in tracker-frontend-tg tracker-backend-tg; do
  aws elbv2 delete-target-group --target-group-arn "$(aws elbv2 describe-target-groups --names $tg --query 'TargetGroups[0].TargetGroupArn' --output text)"
done
aws ec2 delete-launch-template --launch-template-name tracker-lt

# 2. Data, registry, monitoring, parameters
aws rds delete-db-instance --db-instance-identifier tracker-db --skip-final-snapshot --delete-automated-backups
aws rds wait db-instance-deleted --db-instance-identifier tracker-db
aws rds delete-db-subnet-group --db-subnet-group-name tracker-db
for r in tracker-backend tracker-frontend; do aws ecr delete-repository --repository-name $r --force; done
aws cloudwatch delete-alarms --alarm-names tracker-alb-5xx tracker-unhealthy-hosts tracker-high-cpu
aws cloudwatch delete-dashboards --dashboard-names tracker
for g in backend frontend; do aws logs delete-log-group --log-group-name /tracker/$g; done
aws sns delete-topic --topic-arn "$(aws sns list-topics --query "Topics[?contains(TopicArn,'tracker-alerts')].TopicArn | [0]" --output text)"
for p in image-tag previous-image-tag compose-file database-url jwt-secret; do aws ssm delete-parameter --name /tracker/$p; done

# 3. Network (look up the IDs first: console VPC page, or aws ec2 describe-vpcs --filters Name=tag:Name,Values=tracker-vpc)
VPC=<vpc-id>; NAT=<nat-gateway-id>; EIP=<elastic-ip-allocation-id>; IGW=<internet-gateway-id>
aws ec2 delete-nat-gateway --nat-gateway-id $NAT
aws ec2 wait nat-gateway-deleted --nat-gateway-ids $NAT
aws ec2 release-address --allocation-id $EIP
aws ec2 detach-internet-gateway --internet-gateway-id $IGW --vpc-id $VPC
aws ec2 delete-internet-gateway --internet-gateway-id $IGW
for sg in tracker-alb tracker-app tracker-db; do
  aws ec2 delete-security-group --group-id "$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=$sg --query 'SecurityGroups[0].GroupId' --output text)"
done
for s in $(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC --query 'Subnets[].SubnetId' --output text); do aws ec2 delete-subnet --subnet-id $s; done
for rt in $(aws ec2 describe-route-tables --filters Name=vpc-id,Values=$VPC --query 'RouteTables[?Associations[0].Main!=`true`].RouteTableId' --output text); do aws ec2 delete-route-table --route-table-id $rt; done
aws ec2 delete-vpc --vpc-id $VPC
```

Then, in the console, delete the IAM pieces: IAM, Roles: `tracker-ci-role`, `tracker-deploy-role`, `tracker-instance-role`; IAM, Instance profiles: `tracker-instance-profile`; IAM, Identity providers: `token.actions.githubusercontent.com`. Delete the AWS Budget last and confirm in Billing that no NAT gateway, load balancer or RDS instance is still listed.

GitHub side: remove the repository variables and secrets, and the `protect-main` ruleset if the repository is retired.

## Security

- **Pipeline gates:** Gitleaks (any secret), SonarCloud quality gate, Snyk and Trivy (high or critical). Scanners are never disabled and thresholds are never lowered. Findings are fixed or documented in [`SECURITY.md`](SECURITY.md) with a reason.
- **Dependabot** is enabled for pip, npm, GitHub Actions and Docker (weekly) alongside Snyk.
- **No long-lived AWS keys.** GitHub Actions assumes `tracker-ci-role` and `tracker-deploy-role` through OIDC; each role has only the permissions its stage needs. EC2 instances use `tracker-instance-role`.
- **Secrets** live in SSM Parameter Store (SecureString) and GitHub secrets, never in the repository. `.env` is git-ignored. `DEV_AUTH` must never be set outside tests.
- **Network.** Instances sit in private subnets and accept traffic only from the load balancer's security group. SSH is closed; use SSM Session Manager. RDS accepts connections only from the app security group.
- **Containers** run as non-root users on pinned base images and are scanned before they are pushed.

## Troubleshooting

- **Instance never becomes healthy:** Session Manager into it, then `sudo tail -n 80 /var/log/tracker-bootstrap.log`, `sudo docker ps -a`, and `sudo docker compose --project-directory /opt/tracker --env-file /opt/tracker/compose.env -f /opt/tracker/docker-compose.yml logs`.
- **`no basic auth credentials` or access denied on image pull:** check the instance role policy and that the ECR login step in the bootstrap log succeeded.
- **Backend exits immediately:** check the two SecureString parameters (`aws ssm get-parameter --name /tracker/database-url --with-decryption`) and that `tracker-db` allows the `tracker-app` security group on 5432.
- **`cd` fails with "Not authorized to perform sts:AssumeRoleWithWebIdentity":** the OIDC `sub` in the role trust policy does not match; see the note under [Deploy from scratch](#deploy-from-scratch-on-aws).
- **Image tag looks like `v.40`:** the `VERSION` file is missing or empty; commit it (`1.0`).
- **First deploy smoke test gets 502 from `/healthz`:** the frontend starts after the backend; re-run the failed `cd` job.
- **Re-running a workflow run uses the old commit.** To test new changes, push a new commit or open a new PR.
- **Required check never starts or is stuck "Expected":** the ruleset check name must match the job name exactly (matrix jobs are named like `5. Dockerfile lint (Hadolint) (backend)`).
- **SonarCloud fails on a feature-branch push:** the free plan only analyses `main` and pull requests; `ci.yml` therefore runs on `pull_request` and pushes to `main` only.

## Known limitations

- HTTP only on port 80. HTTPS would need a domain name and an ACM certificate.
- One NAT gateway in one AZ keeps cost low but is a single point of failure for outbound traffic from the private subnets (inbound traffic is unaffected).
- The RDS instance is single-AZ to keep cost low; add `--multi-az` when it is created for a standby.
- Account vCPU quota (8) limits scale-out to roughly 4 `t3.micro` instances.

## Team

Group 4. Contributions are traceable in the commit history and pull requests; the contribution table is in [`Group4.pdf`](Group4.pdf).

| Member | Git author name(s) in the history |
|---|---|
| Muhammad Tawseen Majid | Tawseen-Majid |
| Tayyaba Fatima | Tayyaba Fatima, tayyabafatima08 |
| Eishal Fatima Qadri | Eishal-Fatima-Qadri, eishal-fatima-qadri, eishal |
| Ryyan Choudhary | Ryyan Choudhary, Ryyan-Choudhary |
| Raza | Raza, razaalirizvi4 |

## Changing an API contract

Run `cd backend && python ../scripts/export_openapi.py` and open a separate PR for `contracts/`. See [`contracts/README.md`](contracts/README.md).
