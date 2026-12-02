# docker/

The Dockerfiles live next to the code: `backend/Dockerfile` and `frontend/Dockerfile`. The Compose files are at the repository root:

- `docker-compose.yml`: the whole stack locally with one command (`docker compose up --build`, copy `.env.example` to `.env` first). Services: `db` (PostgreSQL), `migrate` (Alembic, runs once), `backend` (FastAPI, port 8000), `frontend` (nginx, port 8080, proxies `/api` to the backend).
- `docker-compose.prod.yml`: the production variant that runs on the EC2 instances. It pulls images from ECR (`${ECR_REGISTRY}/tracker-*:${IMAGE_TAG}`), reads settings from `/opt/tracker/app.env` and sends container logs to CloudWatch with the `awslogs` driver. The database is RDS, not a container.

Dockerfile practices used: multi-stage builds, pinned minimal base images (no `latest`), non-root users (backend uid 10001, nginx-unprivileged uid 101), `HEALTHCHECK` instructions, `.dockerignore` files, no secrets in images. Hadolint (stage 5) and Trivy (stage 10) check them on every pull request.
