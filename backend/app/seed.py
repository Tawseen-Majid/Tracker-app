"""Seeds demo data for local development:  python -m app.seed

Creates users ann@example.com and bob@example.com (password: password123), a project with a
board, a few tickets, assignments and comments. Needs all five parts implemented. Safe to re-run: it skips if data exists.
With AUTO_CREATE_TABLES=0 run `alembic upgrade head` first.
"""


def main() -> None:
    from app.core.config import settings
    from app.core.db import Base, SessionLocal, engine
    from app.main import app  # noqa: F401  (importing it registers every module's event listeners)
    from app.modules.auth import service as auth
    from app.modules.auth.models import User
    from app.modules.collab import service as collab
    from app.modules.projects import service as projects
    from app.modules.tickets import service as tickets

    if settings.auto_create_tables:
        Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.query(User).count():
            print("Database already has users; nothing to seed.")
            return
        ann = auth.register(db, "ann@example.com", "Ann Admin", "password123")
        bob = auth.register(db, "bob@example.com", "Bob Builder", "password123")
        project = projects.create_project(db, ann["id"], "DEMO", "Demo project", "Seeded data")
        projects.add_member(db, project["id"], ann["id"], bob["id"], "member")
        made = [
            tickets.create_ticket(
                db,
                project["id"],
                ann["id"],
                {
                    "title": t,
                    "description": "",
                    "type": ty,
                    "priority": pr,
                    "labels": [],
                    "due_date": None,
                },
            )
            for t, ty, pr in [
                ("Set up CI pipeline", "task", "high"),
                ("Login page crashes on empty email", "bug", "urgent"),
                ("As a user I can reset my password", "story", "medium"),
            ]
        ]
        collab.set_assignee(db, made[0].id, ann["id"], bob["id"])
        collab.add_comment(db, made[0].id, bob["id"], "On it.")
        print("Seeded. Log in as ann@example.com / password123")


if __name__ == "__main__":
    main()
