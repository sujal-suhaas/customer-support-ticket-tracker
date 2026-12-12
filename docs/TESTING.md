# Testing And Acceptance

## 1. Test setup

- Use pytest with FastAPI's test client or httpx.
- Give each test a temporary SQLite file, not the development database.
- Run the Alembic migrations against that file so the schema and triggers are
  exercised.
- Enable `foreign_keys=ON`, `journal_mode=WAL`, and `busy_timeout=5000` in tests.
- Override the settings and database dependency. Do not touch `/data/app.db`.
- Use deterministic fixtures or factories for agents, customers, and tickets.
- Tests must be independent and order-independent. No network access.
- Assert the standard error envelope for 4xx responses.
- Run `pytest -q` locally. Use the local command wrapper if one is configured.

## 2. Required API tests

Cover at least these cases.

### Authentication

- Protected endpoints return `401 unauthenticated` without a cookie.
- `GET /api/health` is public.
- Valid login sets the `session` cookie and returns the user.
- Invalid email and invalid password both return `401 invalid_credentials` with
  the same message.
- `GET /api/auth/me` returns the current user.
- Logout returns `204` and clears the cookie.
- A tampered or expired token returns `401 unauthenticated`.

### Role scoping

- A customer lists only their own tickets, including when filters are supplied.
- A customer opens their own ticket.
- A customer requesting another customer's ticket gets `404 not_found`.
- A customer requesting a missing ticket gets `404 not_found`.
- A customer gets `403 forbidden` for create, update, notes GET and POST,
  history, agents, and analytics.
- An agent can list, view, create, update, assign, and unassign tickets.

### Status transitions

- Every allowed transition in the matrix succeeds.
- Every disallowed transition returns `409 invalid_transition`.
- Re-setting the current status is a no-op and writes no history.
- `Closed` has no allowed next status.
- `Resolved -> In Progress` reopens successfully.
- A PATCH that combines a valid field change with an invalid transition changes
  nothing and writes no history.

### History

- Each change to status, priority, category, or assignee writes one row with the
  acting user, correct old value, correct new value, and UTC time.
- Assigning an agent stores the agent name; unassigning stores `null`.
- Multiple tracked changes in one PATCH write multiple rows in one transaction.
- Title and description changes write no history.
- A no-op PATCH writes no history.
- History rows are returned oldest first.
- Direct `UPDATE` and `DELETE` on `ticket_history` are rejected by the triggers.

### Tickets, filters, and pagination

- Create a ticket with an existing customer and with a new customer.
- New tickets are always `Open`.
- A customer email that belongs to an agent returns `409 email_is_agent` and
  creates no ticket.
- Assignee must be an agent; a customer id returns `422`.
- `q` matches title, customer name, and customer email, case-insensitively.
- `%` and `_` in `q` are treated literally.
- Status, priority, category, and assignee filters combine with AND.
- `assignee=unassigned` returns only unassigned tickets.
- Sorting is `created_at DESC, id DESC`.
- `total` is correct before pagination.
- A page beyond the end returns an empty list with the correct total.
- `page_size=100` works; `page_size=101` returns `422`.
- Invalid enum values return `422`.
- An empty PATCH body returns `422`.
- Unknown body fields return `422`.

### Customer creation

- A new email creates exactly one customer account and returns a temporary
  password once.
- Reusing the email creates no user and returns `temporary_password: null`.
- Reusing the email with a different `customer_name` does not rename the user.
- A new email without `customer_name` returns `422`.
- Email matching is case-insensitive.
- The temporary password can be used to log in.
- The temporary password is not returned by ticket detail or any other endpoint.

### Notes and analytics

- An agent can add and list notes; notes are oldest first.
- A note body of whitespace returns `422`.
- Adding a note does not change ticket `updated_at`.
- Analytics counts match the fixture data.
- Analytics returns every status and category, including zero counts.
- Analytics totals match the ticket count.

### Seed and health

- Run the seed twice against a temporary database: counts do not change and no
  duplicate users or tickets appear.
- Seeded history follows only allowed transitions.
- Seeded tickets cover every status, priority, and category.
- Seeded notes and unassigned tickets match the spec.
- `/api/health` returns `200` and `{"status":"ok"}` when the database is reachable.

### Static application

After building the frontend:

- `GET /` returns the React HTML shell.
- A client-side route such as `/tickets/1` returns the shell on refresh.
- An unknown `/api/...` path returns the JSON `404` envelope, not HTML.

## 3. Docker smoke test

From a clean checkout with no `.env`:

1. Run `docker compose up --build`.
2. Wait for the container to report healthy.
3. Request `GET http://localhost:8000/api/health`.
4. Log in as an agent and as a customer with the README credentials.
5. Create a ticket for a new customer and use the returned temporary password to
   log in as that customer.
6. Move a ticket through the allowed transitions.
7. Add notes, read history, and check analytics.
8. Restart the container and confirm the data survives and the seed does not
   duplicate.
9. Confirm the container runs as non-root and with one worker.

If Docker cannot run, say so explicitly and state what was run instead. Do not
claim a Docker result that was not observed.

## 4. Manual browser walkthrough

Use this when a browser is available. Do not add Playwright.

- Log in as an agent.
- Change search, filters, and page; confirm the URL updates, refresh preserves
  the view, and the back button works.
- Create a ticket for a new customer; confirm the temporary password appears
  once and can be copied.
- Log out; log in as that customer with the temporary password.
- Confirm the customer sees only their tickets, a status filter, and read-only
  detail. Confirm there are no notes, history, or analytics controls.
- Open another customer's ticket URL; confirm `Ticket not found.`
- Log back in as an agent; confirm notes, history, and analytics.
- Move a ticket through the full allowed lifecycle; confirm the UI never offers
  an invalid next status.
- Resize to about 375 px; confirm the layout is usable and the table does not
  break the page.
- Check the browser console and network tab for errors.

If no browser is available, say so in the final report.

## 5. Acceptance checklist

Fill this in with pass, fail, or not verified. Include concrete evidence for each
row: a test name, command output, HTTP response, or browser observation.

| Area | Requirement |
| --- | --- |
| API | Create, list, view, update, and assign tickets |
| API | Search, filters, pagination, and totals in the database query |
| API | One consistent error envelope and correct status codes |
| Auth | Email/password login, Argon2id hashes, signed cookie session |
| Roles | Agents manage all; customers read only their own |
| Roles | Customer accessing another ticket gets 404 |
| Roles | Customer cannot use agent-only endpoints |
| Customers | Email matching is case-insensitive |
| Customers | New email creates one account and shows a temp password once |
| Customers | Reusing an email creates no account |
| Customers | Agent email is rejected |
| Tickets | Title, description, customer, assignee, priority, status, category, dates |
| Tickets | Assignee is optional and must be an agent |
| Tickets | Status transition matrix enforced with 409 |
| History | Every tracked change writes user, old value, new value, and time |
| History | History is append-only |
| Notes | Agent-only create and list with author and time |
| Analytics | Counts by status and category match the data |
| Pagination | Default 10, max 100, correct totals and ordering |
| UI | Login, dashboard, create, detail, and analytics screens |
| UI | Status and priority badges use text |
| UI | Filters and page are in the URL |
| UI | No repeated labels or decorative copy |
| UI | Usable at phone width |
| Data | Foreign keys, WAL, UTC timestamps, and indexes |
| Data | Demo data has the required counts and coverage |
| Run | `docker compose up --build` works from a fresh clone |
| Run | No `.env`, manual migration, or seed step |
| Run | Migrations and seed are idempotent |
| Run | Multi-stage image, non-root user, healthcheck |
| Docs | README covers run, demo logins, tests, schema, decisions, improvements |
| Repo | `.gitignore` covers `.env`, database files, `node_modules`, build output, and the PDF |
| Tests | All required pytest cases pass |
| Report | Commands, results, checklist, limitations, and deviations |

## 6. Final report rules

- Report commands and observed results, not intentions.
- Mark a requirement `not verified` when it was not exercised.
- Include evidence for every pass.
- List known limitations and deviations.
- Explicitly note the PDF GitHub-submission conflict and that no remote was
  created or pushed.
- Do not claim a browser, Docker, or network result that did not happen.
