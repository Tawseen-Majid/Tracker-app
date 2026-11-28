# Architecture

- Frontend: React 18 + Vite + TypeScript. Features in `frontend/src/features/*` are auto-discovered
  from `routes.tsx` and meet only through slots (`shared/slots.tsx`).
- Backend: FastAPI + SQLAlchemy 2. Modules in `backend/app/modules/*` are auto-discovered
  (`models.py` and `router.py`) and talk through frozen service functions and events
  (`contracts/events.md`).
- Database: PostgreSQL (RDS on AWS). Tests use in-memory SQLite.
- Contracts: `contracts/openapi.yaml` is the frozen API; `tests/test_contract.py` enforces it once
  all parts are implemented.

TODO(AWS stage): add the deployment diagram (2 AZs, ALB, ASG, RDS, ECR, CloudWatch).
