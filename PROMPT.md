# Build prompt: Customer Support Ticket Tracker

## Start here

Read `Full_Stack_Intern_Assignment.pdf` in the current directory before doing anything else. If it is missing or unreadable, stop and say so.

The PDF defines what to build. This file fixes the technology and settles what the PDF leaves open. If the two conflict on a requirement, follow the PDF and report the conflict.

## Role and goal

You are a senior full-stack engineer building an internship take-home. Write the code, run it, test it, and report only what you verified. Reviewers care about fundamentals, schema design and working code, so prefer a small, clear solution that someone can explain in an interview.

## Fixed decisions

| Area | Decision |
| --- | --- |
| Backend | Python, FastAPI, SQLAlchemy 2, Pydantic v2, Alembic |
| Database | SQLite, stored in a Docker volume |
| Frontend | React, TypeScript, Vite, react-router, TanStack Query, Tailwind |
| Auth | Email and password, hashed with Argon2; signed token in an httpOnly, SameSite=Lax cookie |
| Run | Docker Compose with one container: FastAPI serves the API and the built React app on port 8000 |
| Bonus | All four: change history, notes, analytics, pagination |

Use current stable versions, pin them and commit the lockfiles. Do not add Redis, a separate database server, a UI component library or a chart library.

## Run requirements

- `docker compose up --build` is the only command needed. The app is then at `http://localhost:8000`.
- It works from a fresh clone with no `.env` file and no manual migration or seed step.
- Migrations and demo data run on startup. Running them again changes nothing.
- If `SECRET_KEY` is empty, generate one on first start and keep it in the data volume. Commit no secrets.
- Use a multi-stage Dockerfile, a non-root user and a healthcheck on `/api/health`.
- Turn on SQLite foreign keys (`PRAGMA foreign_keys=ON`) and WAL mode on every connection. Run one worker.

## Product rules

### Roles
- **Agent:** create, view, assign and update any ticket; read and write notes; view history and analytics.
- **Customer:** read-only view of their own tickets. Notes, history and analytics are never sent to them.
- Enforce every rule on the server. A customer requesting someone else's ticket gets `404`.

### Customers and accounts
- A ticket belongs to a customer user, not to loose name and email text.
- When an agent creates a ticket, match the customer by email (case-insensitive). If none exists, create the account and show a temporary password to the agent once.
- If the email belongs to an agent, reject the request.

### Ticket fields
- Priority: Low, Medium, High, Urgent.
- Category: Billing, Technical, Account, General.
- Status: Open, In Progress, Awaiting Customer, Resolved, Closed. New tickets are Open.
- Assignee is optional and must be an agent.

### Status changes

| From | Allowed next |
| --- | --- |
| Open | In Progress |
| In Progress | Awaiting Customer, Resolved |
| Awaiting Customer | In Progress, Resolved |
| Resolved | Closed, In Progress (reopen) |
| Closed | none |

The server rejects any other change with `409`. The UI offers only the allowed ones.

## Database

| Table | Columns |
| --- | --- |
| `users` | id, name, email (unique), password_hash, role (`agent`, `customer`), created_at |
| `tickets` | id, title, description, customer_id → users, assignee_id → users (nullable), created_by_id → users, priority, status, category, created_at, updated_at |
| `ticket_notes` | id, ticket_id → tickets, author_id → users, body, created_at |
| `ticket_history` | id, ticket_id → tickets, changed_by_id → users, field, old_value, new_value, changed_at |

- Add `CHECK` constraints for role, priority, status and category.
- Index the columns used for filtering and sorting.
- Record every change to status, priority, category and assignee in `ticket_history`, in the same transaction as the change. Nothing updates or deletes history rows.
- Store times in UTC and show them in the browser's local time.

## API

| Method and path | Who | Purpose |
| --- | --- | --- |
| `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | all | Session |
| `GET /api/tickets` | both, scoped by role | List, search, filter, paginate |
| `POST /api/tickets` | agent | Create |
| `GET /api/tickets/{id}` | both, scoped by role | View |
| `PATCH /api/tickets/{id}` | agent | Update and assign |
| `GET`, `POST /api/tickets/{id}/notes` | agent | Notes |
| `GET /api/tickets/{id}/history` | agent | Change history |
| `GET /api/agents` | agent | Assignee choices |
| `GET /api/analytics` | agent | Counts by status and category |
| `GET /api/health` | public | Healthcheck |

`GET /api/tickets` accepts `q` (title, customer name or email), `status`, `priority`, `category`, `assignee` (an agent id or `unassigned`), `page` and `page_size` (default 10, maximum 100). It returns the items and the total count, newest first. Filtering and pagination happen in the database query.

Validate all input, and return errors in one consistent shape.

## Screens

| Route | Who | Content |
| --- | --- | --- |
| `/login` | all | Email, password, sign-in button |
| `/tickets` | both | The dashboard: search, filters and a paginated table with status and priority badges. Customers see only their tickets and a status filter. |
| `/tickets/new` | agent | Create form |
| `/tickets/:id` | both | Ticket details. Agents also get edit controls, notes and history. |
| `/analytics` | agent | Ticket counts by status and by category as simple CSS bars |

Keep filters and page number in the URL, so refresh and the back button work.

## UI rules

Keep it plain. Every piece of text must earn its place.

- Say each thing once per screen.
- No subtitles, intro paragraphs or helper text that restate a heading, label or button.
- A field has a label. Do not repeat it as placeholder text.
- No welcome messages, marketing copy, breadcrumbs or footer.
- The app name appears only in the header and the browser tab.
- Show a value in one place: if status has an edit control, do not also show a status badge beside it.
- Empty, loading and error states are one short line.
- One component each for the status badge and the priority badge. Badges carry text, not colour alone.
- Use native form elements, label every input, and make the layout usable on a phone.

## Demo data

Seed 2 agents, 3 customers and about 30 tickets covering every status, priority and category, with some unassigned, plus a few notes and history entries. List the demo logins in the README only. `SEED_DEMO_DATA` defaults to `true`.

## Order of work

Post a short plan, then build without waiting for approval. Keep the app startable after every step, and commit each step separately.

1. Docker, FastAPI, SQLite, migrations, React shell, healthcheck.
2. Authentication and roles.
3. Tickets: create, list, view, update, assign, filter, search.
4. Change history and notes.
5. Pagination and analytics.
6. Tests, UI pass against the UI rules, README.

## Tests

Use pytest against a temporary SQLite database. Cover at least:

1. Unauthenticated requests are rejected.
2. A customer lists and opens only their own tickets.
3. A customer cannot create or update tickets, or read notes, history or analytics.
4. Every allowed status change works and a disallowed one returns `409`.
5. Each tracked change writes a history row with the user, old value, new value and time.
6. Filters and search combine correctly, and pagination totals are right.
7. A new customer email creates one account; reusing it creates none.
8. Analytics counts match the data.

Then run `docker compose up --build` from a clean clone and walk through both roles in a browser. If you cannot run Docker or a browser, say so and state what you ran instead.

## README

Short and factual, with no section repeating another:

- How to run it, the URL and the demo logins.
- How to run the tests.
- Schema, with the relationships between tables.
- Design decisions and trade-offs, including SQLite, the cookie-based auth, read-only customers, agent-only notes, temporary passwords and no ticket deletion.
- What you would improve with more time.

## Repository

Add a `.gitignore` covering `.env`, database files, `node_modules`, build output and `Full_Stack_Intern_Assignment.pdf`. Do not push or create a remote unless asked.

## Final report

Reply with:

1. The commands you ran and their results.
2. A checklist of every requirement and bonus item in the PDF: pass, fail or not verified, with evidence.
3. Known limitations and any deviation from this file.
