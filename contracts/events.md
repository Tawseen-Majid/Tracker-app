# Event contract (frozen)

Events are emitted with `core.events.emit(name, payload, db)` **before** the caller's `db.commit()`,
so a change and all its side effects commit together. Handlers are registered with `@on(name)` in the
module's `listeners.py` (imported from `router.py`). Handlers must not commit and must not raise for
normal conditions.

IDs of other modules are plain integers. Only add fields to a payload, never remove or rename.

| Event | Emitted by | Payload |
|---|---|---|
| `user.registered` | auth | `{user_id, email}` |
| `project.created` | projects | `{project_id, actor_id, key}` |
| `project.member_added` | projects | `{project_id, actor_id, user_id, role}` |
| `project.deleted` | projects | `{project_id, actor_id, key}` (emitted before the project row is removed) |
| `ticket.created` | tickets | `{ticket_id, project_id, actor_id, title}` |
| `ticket.updated` | tickets | `{ticket_id, project_id, actor_id, changes: {field: [old, new]}}` |
| `ticket.deleted` | tickets | `{ticket_id, project_id, actor_id, title}` |
| `ticket.moved` | board | `{ticket_id, project_id, actor_id, from_column, to_column}` |
| `ticket.assigned` | collab | `{ticket_id, project_id, actor_id, assignee_id, previous_assignee_id}` (`assignee_id` null = unassigned) |
| `comment.added` | collab | `{comment_id, ticket_id, project_id, actor_id}` |

## Who listens

| Listener | Events | Effect |
|---|---|---|
| board | `project.created`, `ticket.created`, `ticket.deleted`, `project.deleted` | seed columns, add card to first column, remove card, delete the project's columns and cards |
| tickets | `project.deleted` | delete every ticket of the project |
| collab | `project.created`, `project.member_added`, `ticket.created`, `ticket.updated`, `ticket.moved`, `ticket.deleted`, `ticket.assigned`, `comment.added`, `project.deleted` | write an `activity` row; on `ticket.deleted` also delete the ticket's assignment and comments; on `project.deleted` delete the project's assignments, comments and activity (it does not write an activity row for it) |
