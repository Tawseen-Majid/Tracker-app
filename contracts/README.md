# Contracts (frozen)

- `openapi.yaml`: generated from the FastAPI app (`scripts/export_openapi.py`). `backend/tests/test_contract.py`
  fails if the running API differs from this file.
- `events.md`: event names and payloads.

## Frozen cross-module service functions

`db` is always the first argument. Owners may change bodies, never signatures.

| Function | Owner | Returns |
|---|---|---|
| `auth.service.get_user(db, user_id)` | Auth | `{id, email, name}` or `None` |
| `auth.service.get_users(db, ids)` | Auth | list of the same |
| `projects.service.get_role(db, project_id, user_id)` | Projects | `"viewer" \| "member" \| "admin" \| None` |
| `projects.service.is_member(db, project_id, user_id)` | Projects | `bool` |
| `tickets.service.get_ticket(db, ticket_id)` | Tickets | `{id, project_id, number, title, priority, type, reporter_id}` or `None` |
| `tickets.service.list_project_tickets(db, project_id)` | Tickets | list of the same, ordered by number |
| `board.service.get_ticket_columns(db, ticket_ids)` | Board | `{ticket_id: column name}` (the ticket's status; tickets without a card are omitted) |

Shared helpers in `core/deps.py`: `get_current_user`, `require_role(min_role)` (route has `{project_id}`),
`check_role(db, project_id, user_id, min_role)` (raises 404 for non-members, 403 for too low a role).

## Frontend slots

| Slot | Props | Rendered by | Filled by |
|---|---|---|---|
| `ticket-detail-extras` | `{ticketId, projectId}` | Tickets | Collab |
| `user-picker` | `{value, onChange, projectId?, allowEmpty?, label?, disabled?}` | Projects, Collab | Auth |
| `board-card-badge` | `{ticketId, projectId}` | Board | Collab |
| `ticket-assignee-badge` | `{ticketId, projectId, showName?}` | Tickets | Collab |
| `ticket-assignee-field` | `{ticketId, projectId, disabled?}` | Tickets | Collab |

Frontend features add routes and nav through `features/<name>/routes.tsx` (default-export a `Feature`).
`nav` adds a sidebar link; `projectNav` adds a tab shown on `/projects/:id/*` pages.
