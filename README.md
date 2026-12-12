# Customer Support Ticket Tracker

A small full-stack ticket tracker for two roles. Agents manage every ticket;
customers can read only their own. FastAPI serves the REST API and the built
React app from one container.

## Run

```sh
docker compose up --build
```

Open `http://localhost:8000`. The container runs migrations and the demo seed on
startup, so a fresh clone needs no `.env` file and no manual setup.

Reset the demo database:

```sh
docker compose down -v
docker compose up --build
```

## Demo logins

| Email | Password | Name | Role |
| --- | --- | --- | --- |
| `agent1@example.com` | `Demo1234!` | Avery Agent | Agent |
| `agent2@example.com` | `Demo1234!` | Blake Agent | Agent |
| `customer1@example.com` | `Demo1234!` | Casey Customer | Customer |
| `customer2@example.com` | `Demo1234!` | Drew Customer | Customer |
| `customer3@example.com` | `Demo1234!` | Emery Customer | Customer |

Customers created while adding a ticket receive a one-time temporary password.
It is shown once and is not stored in this README.

The seed creates 30 tickets: 10 per customer, 6 per status, all priorities and
categories, 4 unassigned tickets, 6 notes, and history rows.

## Tests

Backend tests use a temporary SQLite database per test:

macOS/Linux:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Windows PowerShell:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Frontend (`npm install` works on npm 10 and newer):

```sh
cd frontend
npm install
npm run build
```

Release evidence and the requirement checklist are in
`docs/RELEASE_REPORT.md`.

## Schema

SQLite database at `/data/app.db`, managed by Alembic.

- `users` 1-to-many `tickets.customer_id` (must be a customer)
- `users` 1-to-many `tickets.assignee_id` (optional; must be an agent)
- `users` 1-to-many `tickets.created_by_id` (must be an agent)
- `tickets` 1-to-many `ticket_notes`
- `tickets` 1-to-many `ticket_history`
- `users` 1-to-many `ticket_notes.author_id`
- `users` 1-to-many `ticket_history.changed_by_id`

Enum columns have `CHECK` constraints, filter columns are indexed, and SQLite
triggers reject updates and deletes on `ticket_history`. Notes are append-only in
the API. All timestamps are stored in UTC and rendered in the browser's local
time.

## Design decisions

- **One container, SQLite, one worker.** This keeps the take-home runnable with
  one command. WAL mode, foreign keys, and a busy timeout are enabled per
  connection. The trade-off is no horizontal scaling; PostgreSQL would be the
  next step for concurrent production traffic.
- **Cookie sessions.** Passwords are hashed with Argon2id. A signed HS256 JWT
  lives in an `HttpOnly`, `SameSite=Lax`, 7-day `session` cookie. The API loads
  the user from the database on every request, so role changes take effect
  immediately. There is no CSRF token because the app is same-origin and uses a
  JSON-only API; production would add explicit CSRF protection.
- **Customers are users, not loose fields.** A ticket references its customer
  account. Agents match by normalized email; a new email creates one customer
  account and returns a 16-character temporary password once. There is no email
  delivery or password reset in this scope.
- **Server-enforced roles and transitions.** Customers get `404` for another
  customer's ticket and `403` for agent-only endpoints. The status transition
  matrix is enforced in the service; the UI offers only valid next states.
- **Agent-only notes, history, and analytics.** Customers never receive these
  payloads. History stores readable old/new values plus the actor and is
  append-only. Notes have no edit or delete endpoint.
- **No deletion.** Tickets, notes, and history are never deleted through the app,
  which keeps the audit trail intact.
- **URL-backed list state.** Search, filters, and page live in the query string,
  so refresh and back/forward restore the same view. TanStack Query handles
  caching and invalidation.
- **Small dependency surface.** Native form controls, custom badges, and CSS
  bars; no UI component, form, icon, or chart library.
- **One error shape.** Every API error returns
  `{"error":{"code","message","fields"?}}`.

## Improvements with more time

- PostgreSQL and multiple workers for production concurrency.
- SQLite FTS5 (or a search service) instead of `LIKE '%q%'` substring search.
- Invite-email delivery and password reset instead of one-time temporary
  passwords.
- Audit export, richer analytics, attachment support, and rate limiting.
- More browser coverage in CI and load/concurrency tests around ticket updates.

## Repository

Published at
[github.com/sujal-suhaas/customer-support-ticket-tracker](https://github.com/sujal-suhaas/customer-support-ticket-tracker)
on `master`. The repository is public.
