"""Single source of truth for who owns what. Generates OWNERSHIP.md and .github/CODEOWNERS.

1. Replace the placeholders in MEMBERS with real names and GitHub handles.
2. Run from the repo root:  python scripts/ownership.py
3. Commit the regenerated OWNERSHIP.md and .github/CODEOWNERS.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# part key -> (display name, GitHub handle). EDIT THESE.
MEMBERS = {
    "auth": ("Member 1", "@member1"),
    "projects": ("Member 2", "@member2"),
    "tickets": ("Member 3", "@member3"),
    "board": ("Member 4", "@member4"),
    "collab": ("Member 5", "@member5"),
}

PARTS = {
    "auth": {
        "title": "Part 1: Auth & Users",
        "branch": "feat/auth",
        "dirs": ["backend/app/modules/auth/", "frontend/src/features/auth/"],
        "summary": "users table, register/login (JWT + bcrypt), /users endpoints, login/register/profile pages, user-picker slot.",
        "provides": "`auth.service.get_user/get_users`, `get_current_user` (core/deps.py calls it), slot `user-picker`.",
        "merge": "Merge FIRST. After merging, set DEV_AUTH=0 and confirm all other parts still pass with real tokens.",
    },
    "projects": {
        "title": "Part 2: Projects & Teams",
        "branch": "feat/projects",
        "dirs": ["backend/app/modules/projects/", "frontend/src/features/projects/"],
        "summary": "projects and members tables, role rules, project list/create/settings pages.",
        "provides": "`projects.service.get_role/is_member` (everyone's permission checks use these). Implement and announce first.",
        "merge": "Merge second.",
    },
    "tickets": {
        "title": "Part 3: Tickets",
        "branch": "feat/tickets",
        "dirs": ["backend/app/modules/tickets/", "frontend/src/features/tickets/"],
        "summary": "tickets table, CRUD, filters and pagination, ticket list and detail pages.",
        "provides": "`tickets.service.get_ticket/list_project_tickets`, renders slot `ticket-detail-extras`.",
        "merge": "Merge third.",
    },
    "board": {
        "title": "Part 4: Board",
        "branch": "feat/board",
        "dirs": ["backend/app/modules/board/", "frontend/src/features/board/"],
        "summary": "columns and cards tables, event listeners, kanban page with drag and drop.",
        "provides": "emits `ticket.moved`, renders slot `board-card-badge`.",
        "merge": "Merge after Tickets, in any order with Collaboration.",
    },
    "collab": {
        "title": "Part 5: Collaboration",
        "branch": "feat/collab",
        "dirs": ["backend/app/modules/collab/", "frontend/src/features/collab/"],
        "summary": "assignments, comments, activity feed, stats, My work page, insights tab.",
        "provides": "fills slots `ticket-detail-extras` and `board-card-badge`; listens to every event.",
        "merge": "Merge after Tickets, in any order with Board.",
    },
}

SCAFFOLD = [
    ("backend/app/main.py", "FastAPI app, auto-imports every module"),
    ("backend/app/core/", "config, db, errors, events, logging, security, deps, testing helpers"),
    ("backend/app/modules/__init__.py", "module package marker"),
    ("backend/conftest.py", "shared pytest fixtures (SQLite, test client, make_project, make_ticket)"),
    ("backend/tests/", "contract test, integration flow test"),
    ("backend/app/seed.py", "demo data script"),
    ("backend/requirements.txt", "pinned runtime dependencies"),
    ("backend/requirements-dev.txt", "pinned test and lint dependencies"),
    ("backend/pyproject.toml", "pytest, coverage, ruff config"),
    ("backend/.env.example", "environment variable template (no secrets)"),
    ("frontend/src/app/", "http client, feature auto-discovery, layout, mocks loader"),
    ("frontend/src/shared/", "UI kit, slots, types, error helper, styles"),
    ("frontend/src/App.tsx", "router built from discovered features"),
    ("frontend/src/main.tsx", "app entry"),
    ("frontend/src/test/", "test server and render helper"),
    ("frontend/src/__tests__/", "app shell smoke test"),
    ("frontend/src/setupTests.ts", "Vitest setup"),
    ("frontend/package.json", "pinned frontend dependencies and scripts"),
    ("frontend/package-lock.json", "lockfile"),
    ("frontend/vite.config.ts", "Vite, proxy, Vitest and coverage config"),
    ("frontend/tsconfig.json", "TypeScript config"),
    ("frontend/eslint.config.js", "ESLint config"),
    ("frontend/.prettierrc", "Prettier config"),
    ("frontend/index.html", "HTML entry"),
    ("frontend/public/", "healthz, MSW service worker"),
    ("contracts/", "openapi.yaml, events.md, README.md (frozen contracts)"),
    ("scripts/", "export_openapi.py, ownership.py"),
    (".github/CODEOWNERS", "generated from scripts/ownership.py"),
    (".gitignore", "ignore rules (keeps .env out of git)"),
    ("OWNERSHIP.md", "generated from scripts/ownership.py"),
    ("README.md", "run locally, notes"),
]
SCAFFOLD_OWNERS = [h for _, h in MEMBERS.values()]


def part_files(dir_: str) -> list[str]:
    out = []
    for p in sorted((ROOT / dir_).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            out.append(str(p.relative_to(ROOT)))
    return out


def render_ownership() -> str:
    L = ["# Ownership", ""]
    L += [
        "Generated by `python scripts/ownership.py`. Edit `MEMBERS` in that script, not this file.",
        "",
        "Five parts, five owners, no shared files. Each owner edits **only** the folders in their row; "
        "everything else is the frozen scaffold. Contracts the parts agree on live in `contracts/`.",
        "",
        "## Summary",
        "",
        "| Part | Owner | Backend folder | Frontend folder | Branch |",
        "|---|---|---|---|---|",
    ]
    for k, p in PARTS.items():
        name, handle = MEMBERS[k]
        L.append(f"| {p['title']} | {name} ({handle}) | `{p['dirs'][0]}` | `{p['dirs'][1]}` | `{p['branch']}` |")
    L += ["", "## Files per part", ""]
    for k, p in PARTS.items():
        name, handle = MEMBERS[k]
        L += [f"### {p['title']}: {name} ({handle})", "", p["summary"], "",
              f"- Provides: {p['provides']}", f"- Merge order: {p['merge']}", "", "Owned files:", ""]
        for d in p["dirs"]:
            L.append(f"- `{d}` (whole folder, including its tests)")
            for f in part_files(d):
                L.append(f"  - `{f}`")
        L.append("")
    L += ["## Frozen scaffold (shared by everyone)", "",
          "Nobody edits these in a feature PR. A scaffold change is its own small PR, and needs approval from "
          "at least two members (set 2 required approvals in branch protection). Every member is a code owner "
          "of the scaffold, so any member can review, but you cannot approve your own PR.", ""]
    L += ["| Path | What it is |", "|---|---|"] + [f"| `{p}` | {d} |" for p, d in SCAFFOLD]
    L += ["", "**Scaffold reviewers:** " + ", ".join(f"{n} ({h})" for n, h in MEMBERS.values()) + ".", "",
          "## Rules that keep merges conflict-free", "",
          "1. Only edit files inside your own folders. Need something from the scaffold? Open a separate small PR.",
          "2. Other modules are used only through the frozen service functions in `contracts/README.md`.",
          "3. Modules store other modules' IDs as plain integers, with no cross-module foreign keys.",
          "4. Frontend features never import each other; they use slots (`contracts/README.md`).",
          "5. Every PR is reviewed by someone other than its author.",
          "6. Need a new library? Add it in a tiny separate PR to `requirements.txt` or `package.json`.", ""]
    return "\n".join(L)


def render_codeowners() -> str:
    L = ["# Generated by scripts/ownership.py from OWNERSHIP. Do not edit by hand.",
         "# Last matching pattern wins, so the catch-all comes first.", ""]
    L += ["# Frozen scaffold: any member may review", f"*  {' '.join(SCAFFOLD_OWNERS)}", ""]
    for k, p in PARTS.items():
        name, handle = MEMBERS[k]
        L.append(f"# {p['title']} ({name})")
        for d in p["dirs"]:
            L.append(f"/{d}  {handle}")
        L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    (ROOT / ".github").mkdir(exist_ok=True)
    (ROOT / "OWNERSHIP.md").write_text(render_ownership())
    (ROOT / ".github" / "CODEOWNERS").write_text(render_codeowners())
    print("wrote OWNERSHIP.md and .github/CODEOWNERS")
