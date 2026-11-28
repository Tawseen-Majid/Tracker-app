## What and why

<!-- One or two sentences. Link the issue if there is one. -->

## Part / owner

- [ ] Only files of my own part changed (see OWNERSHIP.md), or this PR is a scaffold change that needs review from everyone

## Checks

- [ ] `cd backend && ruff check . && ruff format --check . && pytest`
- [ ] `cd frontend && npm run lint && npm run typecheck && npm test`
- [ ] No secrets, no `.env`, no new `IMPLEMENTED` flips without the part really being finished
- [ ] If the API changed: `contracts/openapi.yaml` regenerated in a separate PR

## Notes for reviewers
