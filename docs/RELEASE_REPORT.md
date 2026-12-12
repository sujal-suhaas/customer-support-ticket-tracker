# Release Verification

Date: 2026-12-12. Environment: Windows PowerShell, Docker Desktop, Chromium via
temporary Playwright tooling outside the app.

## 1. Commands and observed results

| Check | Command | Result |
| --- | --- | --- |
| Backend suite | `cd backend; .\.venv\Scripts\python -m pytest -q --disable-warnings` | Pass: 210 collected, 0 failures |
| Hardening suite | `cd backend; .\.venv\Scripts\python -m pytest -q tests/test_hardening.py` | Pass: 10/10 |
| Concurrent status race | Two simultaneous PATCHes from `In Progress` | Pass: one `200`, one `409`; final row matched the winner |
| Windows clone startup | `git -c core.autocrlf=true clone ...; docker compose up --build -d` | Pass: `entrypoint.sh` had 0 CRLF, container healthy, login succeeded |
| Frontend build | `cd frontend; npm run build` | Pass: `tsc --noEmit` + Vite, 96 modules |
| Fresh-volume start | `docker compose down -v; docker compose up --build -d` | Pass: volume and network recreated, image built, container healthy |
| Health | `GET /api/health` | Pass: `{"status":"ok"}` |
| Container user | `docker exec ... id -u` | Pass: `999` (`app`, non-root) |
| Worker count | `/proc/*/cmdline` scan for `uvicorn app.main:app` | Pass: 1 process, entrypoint uses `--workers 1` |
| API walkthrough | Scripted HTTP checks on the fresh volume | Pass: 53/53 checks |
| Restart persistence | `docker compose restart`, then re-login and read data | Pass: total stayed 31 (30 seed + 1 created), created ticket remained `Closed`, temporary-password login still worked, customer analytics still `403` |
| Browser walkthrough | Playwright Chromium at `375x812` and `1280x800` | Pass: 68/68 release checks; 19/19 post-review checks |
| Final reset | `docker compose down -v; docker compose up --build -d` | Pass: healthy, total 30, status counts `6,6,6,6,6`, category counts `8,8,7,7`, uid `999` |

API walkthrough covered: anonymous `401`; agent and customer login; seed counts;
agent choices; page size 10 and page bounds; status, priority, category,
assignee, search, and combined filters; new-customer creation and one-time
password login; customer scoping and foreign-ticket `404`; customer `403` on
create, notes, history, and analytics; notes append and oldest-first order;
validation `422`; update of priority/assignee/status; three history rows with
actor and old/new values; invalid and terminal transitions `409`; analytics
recounts; restart persistence.

Browser walkthrough covered: agent header/nav; dashboard filters and URL state;
search debounce; pagination; create form; one-time password panel; new ticket
detail; notes appearing without reload; allowed status options and a successful
transition; history rows appearing after save and assignment; analytics totals,
row order, and CSS bar widths; sign out; customer-only dashboard; no Analytics
link; analytics redirect; customer read-only detail with no notes/history/edit;
desktop columns; console/page-error checks; no horizontal overflow at 375 px.

The `Loading…`, `Loading notes…`, `Loading history…`, and
`Loading analytics…` strings were checked as U+2026 in the browser.

## 2. Post-review hardening

The first submission review found four blocking problems and five smaller
issues. All were fixed after the original T00-T19 verification:

- **Windows clone startup.** `.gitattributes` forces `*.sh text eol=lf`, so
  `backend/entrypoint.sh` stays runnable from a clone with
  `core.autocrlf=true`.
- **Concurrent status updates.** `TicketService.update_ticket` performs a
  conditional `UPDATE ... WHERE status = expected_status`. A stale writer gets
  `409 invalid_transition` and writes no history; SQLite lock contention is
  retried once, then returns `503 unavailable`.
- **Stale edit forms.** The edit form sends only fields changed on that page.
  A title-only save no longer overwrites a concurrent priority or assignee
  change, and a no-op save sends no request.
- **README tests.** Backend tests install `backend/requirements-dev.txt`;
  commands are shown for macOS/Linux and Windows; frontend uses `npm install`,
  which works on npm 10 and newer.
- **Accent-insensitive search.** Search normalizes Unicode with NFKD and removes
  combining marks, so `Émile`, `emile`, and `ÉMILE` match the same customer.
  SQLite registers the `normalize_text` function per connection.
- **Bounded inputs.** `page` is capped at `1_000_000`; ticket, note, and history
  IDs are capped at the SQLite integer limit. Out-of-range values return `422`.
- **Expired sessions.** Any `401 unauthenticated` response dispatches
  `session-expired`; `AuthProvider` clears the user and the route guard returns
  to `/login` instead of leaving a list error on screen.
- **Compose environment.** `docker-compose.yml` forwards `SECRET_KEY` and
  `SEED_DEMO_DATA` from the host with safe defaults.
- **Alembic metadata.** `backend/alembic/env.py` imports `app.models`, so
  autogenerate sees all four tables.

Evidence: `210` backend tests pass, including `tests/test_hardening.py`
(10/10); the frontend build passes; a fresh `docker compose down -v` /
`up --build` run is healthy; a fresh Windows clone with `core.autocrlf=true`
built and ran healthy with LF shell scripts; a live two-client status race
returned one `200` and one `409`; and 19/19 Playwright checks covered partial
saves, stale-page preservation, no-op saves, session expiry, and both roles.

## 3. PDF checklist

| PDF requirement | Status | Evidence |
| --- | --- | --- |
| Agents create, view, assign, update, and manage all tickets | Pass | API update/assign + agent UI edit form, browser checks |
| Customers log in and view only their own tickets | Pass | Customer list total 10, foreign ticket `404`, read-only detail |
| REST create/list/view/update tickets | Pass | `/api/tickets` endpoints and 53-check API walkthrough |
| Title, description, customer, priority, status, category, assignee, created date | Pass | Schema + detail UI; customer name/email via the customer relationship |
| Basic authentication and role-based access | Pass | Argon2id + HttpOnly cookie; role gates tested |
| Dashboard with status and priority indicators | Pass | Badge components and agent/customer browser checks |
| Filter/search by status, priority, category, assignee | Pass | URL-backed controls and API filter checks |
| Ticket detail page | Pass | Agent edit/detail and customer read-only detail |
| Create-ticket form | Pass | Browser create flow and temporary-password panel |
| SQL database with schema/relationships | Pass | SQLite, four tables, FKs, checks, indexes, triggers |
| Bonus: status change history log | Pass | 5-row live history, actor/time, append-only triggers |
| Bonus: trailing notes with timestamps | Pass | Two notes created, oldest-first list, author/time |
| Bonus: analytics by status and category | Pass | Agent-only endpoint and CSS bar page |
| Bonus: pagination | Pass | Server-side page size 10, page 1..N checks |
| Tech stack | Pass | FastAPI, SQLAlchemy, Pydantic, Alembic, React, TypeScript, Vite, Tailwind |
| README: setup/run, design decisions, improvements | Pass | `README.md` |
| Submission: GitHub repo link | Pass | Published at `https://github.com/sujal-suhaas/customer-support-ticket-tracker` on `master`; repository is public |

## 4. Limitations and deviations

- **Repository name:** GitHub does not allow spaces in repository names, so
  "Customer Support Ticket Tracker" is published as
  `customer-support-ticket-tracker`.
- SQLite runs with one worker by design. Search uses normalized `LIKE '%q%'`,
  which is adequate for the demo scale but not indexed substring search.
- Temporary passwords are shown once; there is no email delivery or reset flow.
- Ticket, note, and history deletion is intentionally absent.
- The PDF describes customer name/email as ticket fields. The implementation
  follows `PROMPT.md` and stores the ticket's customer as a user relationship,
  matched by email.
- `docs/reference/` contains no images, so `docs/UI.md` was the visual source of
  truth.
- Playwright was temporary verification tooling and is not an application
  dependency.
- Verification used a fresh Docker volume. Line-ending behavior was also
  checked from a clone with `core.autocrlf=true`.
