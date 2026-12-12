# AGENTS.md

## Mission

Build the Customer Support Ticket Tracker described by `PROMPT.md` and
`Full_Stack_Intern_Assignment.pdf`, using the decisions in `docs/`. Write
working code, run it, test it, and report only what you verified. Do not stop at
a plan.

## Read order

0. `STATE.md` - read first. It is the live ledger; claim and update your ticket.
1. `Full_Stack_Intern_Assignment.pdf` - assignment source.
2. `PROMPT.md` - fixed stack and requirements.
3. `PLAN.md` - ticket scope, blockers, acceptance criteria, and commit messages.
4. `docs/SPEC.md` - product behavior and resolved conflicts.
5. `docs/DATA.md` - schema, migrations, seed.
6. `docs/API.md` - HTTP contract.
7. `docs/UI.md` - screens, copy, responsive behavior.
8. `docs/TESTING.md` - required verification and acceptance.

## Non-negotiable constraints

- Use the stack and run rules fixed by `PROMPT.md`.
- Do not add Redis, a separate database server, a UI component library, a chart
  library, an icon library, a form library, or Playwright.
- One Docker container. FastAPI serves `/api` and the built React app on port
  8000.
- SQLite lives at `/data/app.db`; the generated secret lives at
  `/data/secret_key`.
- All stored and API times are UTC. The browser displays local time.
- Enforce every permission on the server. The UI is never the security boundary.
- Commit no secrets. No `.env` file is required.
- Do not create a remote or push. Leave GitHub submission to the user and note
  the PDF/prompt conflict in the final report.

## Ticket workflow

`STATE.md` is the only progress tracker. Do not create another one.

1. Pick the first ticket in `STATE.md` with status `ready` and all blockers
   `done`.
2. Read the ticket in `PLAN.md` and every spec in its reading map.
3. Claim it in `STATE.md`: set `in_progress`, `Owner`, and `Started (UTC)`.
4. Implement only that ticket. Backend and frontend work stay in separate
   tickets.
5. Run the ticket acceptance checks.
6. Commit with the exact message in `STATE.md`; include the ledger update.
7. Mark it `done` with `Completed (UTC)` and the commit SHA.
8. If blocked, mark it `blocked` and record the reason instead of committing
   unfinished code.

Default to one active ticket. Parallel work is allowed only for the
parallel-safe pairs in `PLAN.md` section 7 and only when the user approves it.

Frontend tickets must inspect `docs/reference/` before styling. Use reference
images if present; otherwise `docs/UI.md` is authoritative and the absence is
noted in `STATE.md`.

## Definition of done

- From a fresh clone, `docker compose up --build` is the only command needed.
  The app is at `http://localhost:8000` with no `.env` and no manual migration or
  seed step.
- Restarting is idempotent: migrations and seed change nothing on a second run.
- The healthcheck is green. The container runs as a non-root user with one
  worker.
- All required API, permission, transition, history, pagination, analytics, and
  seed tests pass.
- The UI follows `docs/UI.md`, is usable at phone width, and has no console
  errors.
- The README contains the required sections and demo logins only.
- The final report contains commands and results, the PDF checklist with
  evidence, and limitations or deviations.

## Verification

At minimum:

- Run the pytest suite.
- Run `docker compose up --build` and wait for health.
- Exercise login for both roles, ticket creation, status changes, notes,
  history, filters, pagination, and analytics.
- Do the manual browser walkthrough in `docs/TESTING.md` if a browser is
  available. If not, say so and state what ran instead.

Follow any local command-wrapper rules for the shell. Do not add them to the app.

## README

Keep it short and factual, with no section repeating another. Include:

- How to run it, the URL, and the demo logins.
- How to run the tests.
- Schema, with the relationships between tables.
- Design decisions and trade-offs: SQLite, cookie-based auth, read-only
  customers, agent-only notes, temporary passwords, and no ticket deletion.
- What you would improve with more time.

## Repository hygiene

`.gitignore` must cover `.env`, `*.db`, `*.sqlite*`, `data/`, `node_modules/`,
`dist/`, `build/`, `__pycache__/`, `.pytest_cache/`, `.venv/`, and
`Full_Stack_Intern_Assignment.pdf`.

## Code rules

- Keep modules small and typed. Use SQLAlchemy 2 typed ORM, Pydantic v2, and
  Alembic.
- Pin exact dependency versions and commit lockfiles. Use `requirements.txt` with
  exact `==` pins and keep test-only packages in `requirements-dev.txt`. Pin
  exact frontend versions in `package.json` and commit `package-lock.json`.
- Put business rules in services, not route handlers. Use one transaction per
  mutation.
- No comments that restate code, no dead code, and no unused dependencies.
- Use the single error envelope. Never leak stack traces or passwords.
- Do not add features outside the specs: no attachments, email, dark mode,
  export, deletion, real-time updates, password reset, registration, or user
  management.

## Final report

Reply with the three parts required by `PROMPT.md`:

1. Commands run and their results.
2. A PDF checklist with pass, fail, or not verified, plus evidence.
3. Known limitations and deviations, including the GitHub-submission conflict.

Do not claim a browser or Docker check that did not run.
