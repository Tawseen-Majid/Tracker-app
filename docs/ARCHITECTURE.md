# Architecture

## Application

- **Frontend:** React 18 + Vite + TypeScript. Features in `frontend/src/features/*` are auto-discovered from `routes.tsx` and meet only through slots (`shared/slots.tsx`). Served as static files by nginx on port 8080, which also answers `/healthz`.
- **Backend:** FastAPI + SQLAlchemy 2. Modules in `backend/app/modules/*` are auto-discovered (`models.py` and `router.py`) and talk through frozen service functions and events (`contracts/events.md`). Health endpoint `GET /api/health`.
- **Database:** PostgreSQL (RDS on AWS). Tests use in-memory SQLite. Schema changes go through Alembic migrations (`backend/migrations`); the container image runs `alembic upgrade head` through a separate `migrate` step before the backend starts.
- **Contracts:** `contracts/openapi.yaml` is the frozen API; `backend/tests/test_contract.py` enforces it.
- Each service has its own Dockerfile and is independently buildable and deployable. The backend and frontend images are built, scanned, tagged and pushed separately.

## Deployment (AWS, ap-southeast-2)

```
                                   Internet
                                      |  HTTP :80
                        +-------------v--------------+
                        | Application Load Balancer  |   tracker-alb (SG tracker-alb: 80 from 0.0.0.0/0)
                        +------+----------------+----+
        public subnets          |                |        10.0.1.0/24 (2a)   10.0.2.0/24 (2b)
        (ALB, NAT gateway)      | /api/*  -> backend TG :8000   (health /api/health)
                                | default -> frontend TG :8080  (health /healthz)
   ------------------------------------------------------------------------------------------
        private app subnets     |                |        10.0.11.0/24 (2a)  10.0.12.0/24 (2b)
        Auto Scaling Group      v                v        tracker-asg, min 2, max 4, CPU 40%
                        +---------------+  +---------------+
                        | EC2 t3.micro  |  | EC2 t3.micro  |   SG tracker-app: 8080/8000 from tracker-alb only
                        | docker compose|  | docker compose|   no SSH, SSM Session Manager
                        | nginx + API   |  | nginx + API   |   logs -> CloudWatch (awslogs driver)
                        +-------+-------+  +-------+-------+
   ------------------------------------------------------------------------------------------
        private DB subnets      \                /          10.0.21.0/24 (2a)  10.0.22.0/24 (2b)
                                 v              v
                        +------------------------------+
                        | RDS PostgreSQL  tracker-db   |   SG tracker-db: 5432 from tracker-app only
                        +------------------------------+

   Regional services: ECR (tracker-backend, tracker-frontend, immutable tags, scan on push)
                      SSM Parameter Store (/tracker/*: database-url, jwt-secret, image-tag, previous-image-tag, compose-file)
                      CloudWatch (logs, dashboard "tracker", alarms) -> SNS topic tracker-alerts -> email
                      IAM: tracker-instance-role, tracker-ci-role, tracker-deploy-role, GitHub OIDC provider
   NAT gateway (public subnet 2a) gives the private subnets outbound access for ECR, SSM and CloudWatch.
```

The full drawn diagram, including the 12 pipeline stages and the OIDC roles, is page 2 of `Group4.pdf`.

## Request path

1. The browser calls the load balancer DNS name on port 80.
2. The listener forwards `/api/*` to the backend target group (port 8000) and everything else to the frontend target group (port 8080). The browser calls `/api/...` on the same host, so no CORS or service addresses are needed on AWS.
3. The backend reads and writes PostgreSQL through `DATABASE_URL` (an SSM SecureString read at boot by the instance role).
4. Locally the same paths exist, but nginx proxies `/api/` to the `backend` service on the Compose network instead.

## Service discovery and networking

- **Local:** the Docker Compose network resolves `db`, `backend` and `frontend` by service name.
- **AWS:** services are addressed through the load balancer path rules; the backend reaches RDS by its endpoint name in `DATABASE_URL`. Nothing uses hard-coded IPs.
- **Security groups:** the app group accepts 8080 and 8000 only from the load balancer's group; the DB group accepts 5432 only from the app group; SSH is not open anywhere.
- **Subnets:** public subnets hold only the ALB and the NAT gateway; instances and the database have no public IPs. The DB subnets have no route to the internet.

## High availability and scaling

Two Availability Zones everywhere (two public, two app and two DB subnets). The Auto Scaling Group keeps at least two instances spread across both zones, replaces an unhealthy instance automatically (ELB health checks, 180 s grace), and adds up to two more when average CPU stays above 40%. Deployments are rolling instance refreshes that launch a new instance before terminating an old one.

## Observability

CloudWatch Logs groups `/tracker/backend` and `/tracker/frontend` (one stream per instance and container), the CloudWatch agent publishes memory use, the dashboard `tracker` shows CPU, request rate, healthy and unhealthy targets, 5xx errors and instances in service, and three alarms (`tracker-alb-5xx`, `tracker-unhealthy-hosts`, `tracker-high-cpu`) notify the SNS topic `tracker-alerts` by email.
