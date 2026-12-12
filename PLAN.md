# Implementation Plan

Read `STATE.md` first. `STATE.md` is the live ledger; this file is the
scope and acceptance reference. Do not start a ticket until its blockers are
marked `done` in the ledger.

## 1. Working model

### Vertical slices

- A slice is one user-visible capability, such as sign-in, browsing tickets,
  creating a ticket, editing a ticket, notes, history, or analytics.
- Every feature ticket delivers one complete slice for one layer, with its own
  tests and acceptance checks.
- Backend and frontend work never share a ticket. A slice has a backend ticket
  and, when needed, a separate frontend ticket that consumes the finished API.
- No ticket may be a layer-wide refactor or a "build all endpoints" task.
- T00-T03 are foundation and integration tickets, and T19 is the release
  ticket. These are the only non-feature tickets; they exist so every later
  feature ticket can be a true vertical slice with usable data.

### Fresh-agent rule

Every ticket must be implementable by an agent that has no chat history. The
ticket must name:

- Its blockers.
- The exact spec files to read.
- Its scope and out-of-scope boundaries.
- Its acceptance criteria and verification commands.
- Its commit message.

If a ticket cannot meet this rule, split it before starting.

### Few, deep modules

Prefer a small number of deep modules with narrow public interfaces. Do not
create one repository class per table. Routers translate HTTP; services own
business rules; models own persistence mappings.

## 2. Target structure

```text
.
├── AGENTS.md
├── PLAN.md
├── STATE.md
├── README.md
├── docker-compose.yml
├── Dockerfile
├── .gitignore
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── ticket.py
│   │   │   ├── note.py
│   │   │   └── history.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── ticket.py
│   │   │   ├── note.py
│   │   │   ├── history.py
│   │   │   ├── analytics.py
│   │   │   └── common.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── ticket_service.py
│   │   │   ├── note_service.py
│   │   │   ├── history_service.py
│   │   │   ├── analytics_service.py
│   │   │   └── seed_service.py
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   ├── auth.py
│   │   │   ├── tickets.py
│   │   │   ├── notes.py
│   │   │   ├── history.py
│   │   │   ├── agents.py
│   │   │   ├── analytics.py
│   │   │   └── health.py
│   │   └── core/
│   │       ├── errors.py
│   │       ├── security.py
│   │       └── time.py
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── App.tsx
│   │   │   ├── router.tsx
│   │   │   └── queryClient.ts
│   │   ├── api/
│   │   │   ├── client.ts
│   │   │   ├── types.ts
│   │   │   ├── auth.ts
│   │   │   ├── tickets.ts
│   │   │   ├── notes.ts
│   │   │   ├── history.ts
│   │   │   └── analytics.ts
│   │   ├── auth/
│   │   │   ├── AuthProvider.tsx
│   │   │   └── RequireRole.tsx
│   │   ├── components/
│   │   │   ├── StatusBadge.tsx
│   │   │   ├── PriorityBadge.tsx
│   │   │   ├── PageState.tsx
│   │   │   └── Pagination.tsx
│   │   ├── features/
│   │   │   ├── auth/LoginPage.tsx
│   │   │   ├── tickets/TicketListPage.tsx
│   │   │   ├── tickets/TicketDetailPage.tsx
│   │   │   ├── tickets/TicketCreatePage.tsx
│   │   │   ├── tickets/TicketForm.tsx
│   │   │   ├── notes/NotesPanel.tsx
│   │   │   ├── history/HistoryPanel.tsx
│   │   │   └── analytics/AnalyticsPage.tsx
│   │   └── lib/
│   │       ├── dates.ts
│   │       └── urlState.ts
│   ├── package.json
│   └── package-lock.json
└── docs/
    ├── SPEC.md
    ├── DATA.md
    ├── API.md
    ├── UI.md
    ├── TESTING.md
    └── reference/
```

Keep migrations in `backend/alembic/versions/`. Keep tests mirroring the module
that owns the behavior. Do not put business rules in routers or React pages.

## 3. Module boundaries

### Backend

| Module | Small public interface |
| --- | --- |
| `AuthService` | `authenticate(email, password)`, `create_customer_account(email, name)`, `resolve_session(token)` |
| `TicketService` | `list_tickets(actor, query)`, `get_ticket(actor, id)`, `create_ticket(actor, input)`, `update_ticket(actor, id, patch)` |
| `NoteService` | `list_notes(actor, ticket_id)`, `add_note(actor, ticket_id, body)` |
| `HistoryService` | `list_history(actor, ticket_id)` |
| `AnalyticsService` | `summary(actor)` |
| `SeedService` | `seed_if_empty()` |

`api/deps.py` owns `get_db`, `get_current_user`, and `require_agent`. `core/`
owns errors, time, and password/token primitives. Routers stay thin.

### Frontend

| Module | Small public interface |
| --- | --- |
| `api/client.ts` | `apiFetch<T>(path, options)` |
| `AuthProvider` | `useAuth() -> { user, status, login, logout }` |
| `useTicketListParams` | read and write `q`, filters, and `page` in the URL |
| `StatusBadge` | render one status label with its tone |
| `PriorityBadge` | render one priority label with its tone |
| `PageState` | one-line loading, empty, or error state |
| `Pagination` | previous, next, and page summary |

Pages compose these modules. Do not add a second fetch wrapper, a second badge
implementation, or a second URL-state implementation.

## 4. Ticket sequence

| ID | Slice | Layer | Blocked by | Commit message |
| --- | --- | --- | --- | --- |
| T00 | Backend scaffold and structure | Backend | None | `chore(backend): scaffold FastAPI app, SQLite, Docker, and healthcheck` |
| T01 | Data model and demo seed | Backend | T00 | `feat(db): add ticket schema, constraints, indexes, triggers, and demo seed` |
| T02 | Frontend scaffold and shell | Frontend | T00 | `chore(frontend): scaffold React, Tailwind, router, query client, and app shell` |
| T03 | One-container static integration | Infra/backend | T00, T02 | `build: serve built React app from the FastAPI container` |
| T04 | Backend authentication | Backend | T01, T03 | `feat(auth): add Argon2 login, JWT cookie sessions, logout, and me` |
| T05 | Frontend authentication | Frontend | T04 | `feat(auth-ui): add login, session bootstrap, and sign out` |
| T06 | Backend ticket read | Backend | T04 | `feat(tickets): add scoped ticket read APIs, agent choices, search, filters, and pagination` |
| T07 | Frontend ticket dashboard | Frontend | T06 | `feat(tickets-ui): add dashboard with URL-backed filters and pagination` |
| T08 | Frontend ticket detail read | Frontend | T06, T07 | `feat(tickets-ui): add read-only ticket detail` |
| T09 | Backend ticket create | Backend | T06 | `feat(tickets): create tickets and onboard new customers with one-time passwords` |
| T10 | Frontend ticket create | Frontend | T09, T07 | `feat(tickets-ui): add create form and one-time customer password panel` |
| T11 | Backend ticket update and history write | Backend | T09 | `feat(tickets): update tickets, assign agents, enforce transitions, and write history` |
| T12 | Frontend ticket edit and assign | Frontend | T11, T08 | `feat(tickets-ui): add edit form, assignment, and allowed status transitions` |
| T13 | Backend notes | Backend | T11 | `feat(notes): add agent-only ticket notes` |
| T14 | Frontend notes | Frontend | T13, T12 | `feat(notes-ui): add agent notes panel` |
| T15 | Backend history read | Backend | T11 | `feat(history): expose agent-only ticket change history` |
| T16 | Frontend history | Frontend | T15, T12 | `feat(history-ui): add agent change history panel` |
| T17 | Backend analytics | Backend | T06, T04 | `feat(analytics): add agent-only status and category counts` |
| T18 | Frontend analytics | Frontend | T17, T05 | `feat(analytics-ui): add CSS bar analytics page` |
| T19 | Release verification and docs | Docs/verification | T00-T18 | `docs: finalize README and release verification` |

## 5. Ticket details

### T00 - Backend scaffold and structure

- **Layer:** Backend/infrastructure.
- **Slice:** a runnable backend foundation with one-command startup.
- **Blocked by:** None.
- **Read:** PDF, PROMPT, SPEC, DATA, API, TEST.
- **Goal:** create the repository structure, backend package, configuration, DB
  connection, Alembic setup, error envelope, health endpoint, security
  primitives, and backend container.
- **Scope:**
  - Create the root layout from section 2 and `.gitignore` with the entries in
    `AGENTS.md`.
  - FastAPI app, settings, SQLAlchemy engine/session, Alembic environment, and
    `GET /api/health`.
  - SQLite connection event enabling `foreign_keys=ON`, `journal_mode=WAL`, and
    `busy_timeout=5000`.
  - Secret resolution: `SECRET_KEY` env, else `/data/secret_key`, else generate
    and persist with mode `0600`.
  - Argon2 hash/verify and JWT create/decode primitives in `core/security.py`.
  - Single error envelope and handlers for app, HTTP, and validation errors.
  - Backend Dockerfile, compose service, `/data` volume, non-root user,
    healthcheck, one worker, port 8000.
  - Minimal README pointer to the specs.
- **Out of scope:** domain tables, domain endpoints, frontend source, seed data.
- **Acceptance criteria:**
  - [ ] `docker compose up --build` starts the backend from a clean checkout.
  - [ ] `GET /api/health` returns `200 {"status":"ok"}`.
  - [ ] The SQLite file is `/data/app.db`; the secret persists across restart
        when `SECRET_KEY` is empty.
  - [ ] `PRAGMA foreign_keys=1` and `journal_mode=wal` are verified in a test.
  - [ ] The container runs as non-root with one worker.
  - [ ] Unknown `/api/...` paths return the JSON error envelope.
  - [ ] `pytest -q` passes the foundation tests.
- **Commit:** `chore(backend): scaffold FastAPI app, SQLite, Docker, and healthcheck`

### T01 - Data model and demo seed

- **Layer:** Backend.
- **Slice:** persisted users, tickets, notes, history, and demo data for every
  later slice.
- **Blocked by:** T00.
- **Read:** PDF, PROMPT, SPEC, DATA, API, TEST.
- **Goal:** implement the complete schema once so feature tickets do not need
  schema work.
- **Scope:**
  - Models and relationships for `users`, `tickets`, `ticket_notes`,
    `ticket_history`.
  - Initial Alembic migration with enum `CHECK`s, foreign keys, indexes, UTC
    timestamps, and the history immutability triggers.
  - A working downgrade.
  - `SeedService.seed_if_empty()` with the exact accounts, 30 tickets, 6 notes,
    history, and counts from `docs/SPEC.md` section 11.
  - Startup calls migrations, then the seed, then the server.
  - Seed is one transaction and skips entirely when any user exists.
  - Tests for constraints, seed counts, seed idempotence, and triggers.
- **Out of scope:** auth endpoints, ticket endpoints, notes endpoints, analytics
  endpoints.
- **Acceptance criteria:**
  - [ ] `alembic upgrade head` and downgrade/re-upgrade work.
  - [ ] All tables, indexes, and triggers exist.
  - [ ] Seed data matches the exact counts and coverage in `docs/SPEC.md`.
  - [ ] Running the seed twice changes nothing and creates no duplicates.
  - [ ] Direct `UPDATE` or `DELETE` on `ticket_history` is rejected.
  - [ ] Foreign keys are enforced; invalid enum values are rejected.
  - [ ] `pytest -q` passes the data-layer tests.
- **Commit:** `feat(db): add ticket schema, constraints, indexes, triggers, and demo seed`

### T02 - Frontend scaffold and shell

- **Layer:** Frontend.
- **Slice:** a runnable, typed frontend shell with the fixed stack.
- **Blocked by:** T00.
- **Read:** PDF, PROMPT, SPEC, UI, REF, API.
- **Goal:** create the frontend project and shell that later pages compose.
- **Scope:**
  - Vite React TypeScript, Tailwind, react-router, TanStack Query.
  - `App`, router, query client, base styles, and header with the app name.
  - Empty route shells for `/login` and `/tickets`; do not add placeholder
    marketing copy or fake data.
  - Read `docs/reference/` before styling. Use images if present; otherwise
    `docs/UI.md` is authoritative and the agent notes the absence.
  - No UI component, chart, icon, or form library.
- **Out of scope:** login behavior, API calls, ticket pages, badges, analytics.
- **Acceptance criteria:**
  - [ ] `npm run build` and `npm run dev` succeed.
  - [ ] Tailwind styles are active.
  - [ ] `/login` and `/tickets` render the shell without errors.
  - [ ] The shell renders the app name and remains usable at 375 px.
  - [ ] No extra libraries or unused dependencies were added.
  - [ ] `package-lock.json` is committed.
- **Commit:** `chore(frontend): scaffold React, Tailwind, router, query client, and app shell`

### T03 - One-container static integration

- **Layer:** Infrastructure/backend.
- **Slice:** the built frontend is served by FastAPI in one container.
- **Blocked by:** T00, T02.
- **Read:** PROMPT, API (static section), TEST (static and Docker), UI (shell).
- **Goal:** make `docker compose up --build` serve both API and SPA at port 8000.
- **Scope:**
  - Make the Dockerfile multi-stage: Node build stage for `frontend`, Python
    runtime for the API.
  - Copy `frontend/dist` into the runtime image and serve it through FastAPI.
  - SPA fallback for non-API routes; unknown `/api/*` remains JSON 404.
  - Keep one service, non-root runtime, healthcheck, and one worker.
  - Do not change frontend source or add feature endpoints.
- **Out of scope:** UI feature work and API feature work.
- **Acceptance criteria:**
  - [ ] `docker compose up --build` returns the React shell at `/`.
  - [ ] A deep client route such as `/tickets/1` returns the shell on refresh.
  - [ ] `/api/nope` returns the JSON error envelope.
  - [ ] `/api/health` still returns 200.
  - [ ] The runtime is non-root and uses one worker.
- **Commit:** `build: serve built React app from the FastAPI container`

### T04 - Backend authentication

- **Layer:** Backend.
- **Slice:** sign-in, session resolution, logout, and role gates.
- **Blocked by:** T01, T03.
- **Read:** SPEC (accounts/auth/roles), API (auth, errors, role matrix), DATA,
  TEST (auth).
- **Goal:** implement the authentication service and auth endpoints.
- **Scope:**
  - `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`.
  - Argon2id verification, dummy verification for unknown emails, JWT HS256
    cookie, 7-day expiry, logout cookie clearing.
  - `get_current_user` and `require_agent` dependencies.
  - Consistent `401`/`403` error envelopes.
  - Use seeded users from T01.
- **Out of scope:** frontend, ticket endpoints, notes, analytics.
- **Acceptance criteria:**
  - [ ] Valid login sets the `session` cookie and returns the user.
  - [ ] Bad email and bad password return the same `401 invalid_credentials`.
  - [ ] `GET /api/auth/me` works; tampered or expired tokens return 401.
  - [ ] Logout returns 204 and clears the cookie.
  - [ ] Customer-only and agent-only role checks are correct.
  - [ ] No password hash or temporary password is leaked.
  - [ ] `pytest -q` passes auth tests.
- **Commit:** `feat(auth): add Argon2 login, JWT cookie sessions, logout, and me`

### T05 - Frontend authentication

- **Layer:** Frontend.
- **Slice:** sign-in and session-aware app shell.
- **Blocked by:** T04.
- **Read:** SPEC (roles), UI (login/routes/header), API (auth), REF.
- **Goal:** connect the shell to the auth API and manage the session.
- **Scope:**
  - `api/client.ts` with credentials and error-envelope handling.
  - `AuthProvider` with `user`, `status`, `login`, `logout`.
  - Login page, session bootstrap, and sign out.
  - Header shows `Tickets` and `Sign out`; `Analytics` is deferred to T18.
  - Agent-only route guards are added in T10 and T18, when those routes exist.
  - Use demo users from T01. Do not show demo credentials in the UI.
- **Out of scope:** ticket pages, analytics page, notes, history.
- **Acceptance criteria:**
  - [ ] Agent and customer can log in and refresh without losing the session.
  - [ ] Bad credentials show one short error line.
  - [ ] Sign out clears the session and returns to `/login`.
  - [ ] Session handling does not expose tokens or demo credentials.
  - [ ] `npm run build` passes; browser check at 375 px passes.
- **Commit:** `feat(auth-ui): add login, session bootstrap, and sign out`

### T06 - Backend ticket read

- **Layer:** Backend.
- **Slice:** browse, search, filter, and paginate tickets.
- **Blocked by:** T04.
- **Read:** SPEC (ticket rules/list), API (list/detail/agents), DATA, TEST
  (scoping, filters, pagination).
- **Goal:** implement `GET /api/tickets`, `GET /api/tickets/{id}`, and
  `GET /api/agents`.
- **Scope:**
  - `TicketService.list_tickets` and `get_ticket`.
  - Agent sees all; customer sees own; foreign customer ticket is 404.
  - `q`, `status`, `priority`, `category`, `assignee`, `page`, `page_size`.
  - AND filters, OR search fields, wildcard escaping, newest-first sort,
    correct total, database pagination.
  - `GET /api/agents`: agent only; customer 403; sorted names for assignee
    choices.
  - Response schemas for `TicketSummary` and `TicketDetail`.
- **Out of scope:** create, update, notes, history, analytics.
- **Acceptance criteria:**
  - [ ] Agent lists all; customer lists only their own.
  - [ ] Customer other-ticket detail returns 404.
  - [ ] Search and filters combine correctly; totals are correct.
  - [ ] Page beyond the end returns empty items with the right total.
  - [ ] Invalid params return 422; unauthenticated returns 401.
  - [ ] Agent list is agent-only, sorted by name, and returns id/name pairs.
  - [ ] `pytest -q` passes read tests.
- **Commit:** `feat(tickets): add scoped ticket read APIs, agent choices, search, filters, and pagination`

### T07 - Frontend ticket dashboard

- **Layer:** Frontend.
- **Slice:** browse tickets with URL-backed filters and pagination.
- **Blocked by:** T06.
- **Read:** SPEC (list), API (list), UI (dashboard/table/filters/pagination),
  REF.
- **Goal:** implement `/tickets` for both roles.
- **Scope:**
  - `api/tickets.ts`, `useTicketListParams`, list page, table, badges,
    pagination, loading/empty/error states.
  - Agent filters: search, status, priority, category, assignee.
  - Customer filter: status only.
  - URL state: `q`, `status`, `priority`, `category`, `assignee`, `page`.
  - Responsive column hiding from `docs/UI.md`.
  - Defer the `New ticket` link to T10 when the route exists.
- **Out of scope:** ticket detail, create, edit, notes, history, analytics.
- **Acceptance criteria:**
  - [ ] Both roles load the correct scoped rows.
  - [ ] Filter changes reset page to 1 and update the URL.
  - [ ] Refresh and back/forward restore the view.
  - [ ] Badges use the two shared components and carry text.
  - [ ] Pagination totals and bounds are correct.
  - [ ] 375 px layout is usable; no page-level overflow.
  - [ ] `npm run build` passes.
- **Commit:** `feat(tickets-ui): add dashboard with URL-backed filters and pagination`

### T08 - Frontend ticket detail read

- **Layer:** Frontend.
- **Slice:** read one ticket.
- **Blocked by:** T06, T07.
- **Read:** SPEC (ticket/customer access), API (detail), UI (customer and
  read-only detail), REF.
- **Goal:** implement `/tickets/:id` as a read-only detail page.
- **Scope:**
  - Link titles from the dashboard.
  - Show title, description, status badge, priority badge, category, assignee,
    customer, created, and updated as appropriate.
  - Customer sees own tickets only; 404 renders `Ticket not found.`
  - Agent sees the same read-only fields for now; edit controls arrive in T12.
  - No notes or history yet.
- **Out of scope:** editing, assignment, status changes, notes, history.
- **Acceptance criteria:**
  - [ ] Dashboard title links open the detail page.
  - [ ] Customer foreign ticket shows `Ticket not found.`
  - [ ] Badges and dates follow `docs/UI.md`.
  - [ ] No edit, note, or history controls appear.
  - [ ] 375 px layout is usable; `npm run build` passes.
- **Commit:** `feat(tickets-ui): add read-only ticket detail`

### T09 - Backend ticket create

- **Layer:** Backend.
- **Slice:** create a ticket and onboard a customer.
- **Blocked by:** T06.
- **Read:** SPEC (customer creation/ticket rules), API (create), DATA, TEST
  (customer creation).
- **Goal:** implement `POST /api/tickets` and one-time customer passwords.
- **Scope:**
  - Validate title, description, customer email, priority, category, optional
    assignee.
  - Match customer email case-insensitively; create a customer with name when
    new; ignore name when existing; reject agent email with 409.
  - Generate a 16-character URL-safe temp password, hash it, return it once.
  - Status is always Open; ticket and account commit atomically.
  - `temporary_password` is null for an existing customer.
- **Out of scope:** update, notes, history, analytics, frontend.
- **Acceptance criteria:**
  - [ ] New email creates exactly one customer and one ticket.
  - [ ] Reusing an email creates no user and returns null password.
  - [ ] Reusing an email does not rename the customer.
  - [ ] Agent email returns 409; missing new-customer name returns 422.
  - [ ] Temp password can log in and is never returned again.
  - [ ] `pytest -q` passes create tests.
- **Commit:** `feat(tickets): create tickets and onboard new customers with one-time passwords`

### T10 - Frontend ticket create

- **Layer:** Frontend.
- **Slice:** create a ticket and show the one-time password.
- **Blocked by:** T09, T07.
- **Read:** SPEC (customer creation), API (create), UI (new ticket and temp
  password), REF.
- **Goal:** implement `/tickets/new` and add the dashboard link.
- **Scope:**
  - Agent-only guarded create form with title, description, customer name,
    customer email, priority, category, optional assignee.
  - No status field.
  - Existing customer: navigate to detail.
  - New customer: stay and show the inline `New customer account` panel with
    email, password, copy, `Shown once.`, and `View ticket`.
  - Add the `New ticket` link to the dashboard for agents only.
  - Add `RequireRole` for the agent-only create route.
- **Out of scope:** edit, notes, history, analytics.
- **Acceptance criteria:**
  - [ ] Agent creates a ticket for an existing customer and lands on detail.
  - [ ] Agent creates a ticket for a new customer and sees the password once.
  - [ ] Copy works; navigating away removes the password from the UI.
  - [ ] Customer cannot open the create route.
  - [ ] Validation errors are field-level and concise.
  - [ ] 375 px layout is usable; `npm run build` passes.
- **Commit:** `feat(tickets-ui): add create form and one-time customer password panel`

### T11 - Backend ticket update and history write

- **Layer:** Backend.
- **Slice:** edit, assign, unassign, and change status with an audit trail.
- **Blocked by:** T09.
- **Read:** SPEC (ticket rules/transitions/history), API (PATCH/agents), DATA,
  TEST (transitions/history).
- **Goal:** implement `PATCH /api/tickets/{id}` and history writes; use the
  existing `GET /api/agents` endpoint.
- **Scope:**
  - Partial update with omitted versus null assignee.
  - Transition matrix and 409 for disallowed changes; same status is a no-op.
  - Validate the whole patch before writing; roll back on failure.
  - Write one history row per changed status, priority, category, or assignee.
  - Update `updated_at` only for actual ticket changes.
  - Use the existing `GET /api/agents` for assignee choices.
- **Out of scope:** notes, history read endpoint, analytics, frontend.
- **Acceptance criteria:**
  - [ ] Every allowed transition succeeds; every disallowed transition is 409.
  - [ ] Same status is a no-op with no history.
  - [ ] Invalid transition rolls back other fields in the same patch.
  - [ ] History rows have actor, old value, new value, and UTC time.
  - [ ] Title/description changes do not write history.
  - [ ] Assign/unassign works; invalid assignee is 422.
  - [ ] `pytest -q` passes update/history tests.
- **Commit:** `feat(tickets): update tickets, assign agents, enforce transitions, and write history`

### T12 - Frontend ticket edit and assign

- **Layer:** Frontend.
- **Slice:** agent edits a ticket and changes its state.
- **Blocked by:** T11, T08.
- **Read:** SPEC (transitions), API (PATCH/agents), UI (agent detail), REF.
- **Goal:** upgrade the agent detail page to one edit form.
- **Scope:**
  - Title, description, priority, category, assignee, status, save.
  - Load agents for the assignee select.
  - Status options are current plus allowed next only.
  - Remove duplicate status/priority badges beside editable controls.
  - Keep customer detail read-only.
- **Out of scope:** notes, history, analytics.
- **Acceptance criteria:**
  - [ ] Agent can edit metadata and assign/unassign.
  - [ ] Only current plus allowed next statuses are offered.
  - [ ] Invalid server responses surface one short error line.
  - [ ] Customer view remains read-only with badges.
  - [ ] 375 px layout is usable; `npm run build` passes.
- **Commit:** `feat(tickets-ui): add edit form, assignment, and allowed status transitions`

### T13 - Backend notes

- **Layer:** Backend.
- **Slice:** agent notes on a ticket.
- **Blocked by:** T11.
- **Read:** SPEC (notes), API (notes), DATA, TEST (notes).
- **Goal:** implement ticket note read and create endpoints.
- **Scope:**
  - `GET` and `POST /api/tickets/{id}/notes`.
  - Agent only; customer 403; missing ticket 404.
  - Oldest first; body 1-10,000; author and UTC time.
  - No edit/delete; adding a note does not change ticket `updated_at`.
- **Out of scope:** frontend, history, analytics.
- **Acceptance criteria:**
  - [ ] Agent can add and list notes oldest first.
  - [ ] Customer gets 403; missing ticket gets 404.
  - [ ] Whitespace-only or oversized bodies return 422.
  - [ ] Note author and timestamp are correct.
  - [ ] `pytest -q` passes note tests.
- **Commit:** `feat(notes): add agent-only ticket notes`

### T14 - Frontend notes

- **Layer:** Frontend.
- **Slice:** agent notes panel.
- **Blocked by:** T13, T12.
- **Read:** SPEC (notes), API (notes), UI (notes), REF.
- **Goal:** add the notes panel to the agent detail page.
- **Scope:**
  - `api/notes.ts`, `NotesPanel`, list and add form.
  - Oldest first; author and local time; loading, empty, error states.
  - Customer never sees the panel.
- **Out of scope:** history, analytics, edit/delete notes.
- **Acceptance criteria:**
  - [ ] Agent can add a note and see it without a reload.
  - [ ] Empty and loading states are one line.
  - [ ] Customer detail contains no notes UI.
  - [ ] 375 px layout is usable; `npm run build` passes.
- **Commit:** `feat(notes-ui): add agent notes panel`

### T15 - Backend history read

- **Layer:** Backend.
- **Slice:** agent change history.
- **Blocked by:** T11.
- **Read:** SPEC (history), API (history), DATA, TEST (history).
- **Goal:** implement `GET /api/tickets/{id}/history`.
- **Scope:**
  - Agent only; customer 403; missing ticket 404.
  - Oldest first; entry shape with actor, field, old/new, UTC time.
  - No pagination.
- **Out of scope:** frontend, analytics.
- **Acceptance criteria:**
  - [ ] History rows from T11 are returned in order.
  - [ ] Customer gets 403; missing ticket gets 404.
  - [ ] Entry fields and values match `docs/API.md`.
  - [ ] `pytest -q` passes history read tests.
- **Commit:** `feat(history): expose agent-only ticket change history`

### T16 - Frontend history

- **Layer:** Frontend.
- **Slice:** agent history panel.
- **Blocked by:** T15, T12.
- **Read:** SPEC (history), API (history), UI (history), REF.
- **Goal:** add the history panel to the agent detail page.
- **Scope:**
  - `api/history.ts`, `HistoryPanel`.
  - Oldest first; readable field change lines; actor and local time.
  - Loading, empty, error states.
  - Customer never sees the panel.
- **Out of scope:** analytics, note changes, title/description history.
- **Acceptance criteria:**
  - [ ] Agent sees history after edits and status changes.
  - [ ] Display uses human-readable old/new values and `Unassigned`.
  - [ ] Empty and loading states are one line.
  - [ ] Customer detail contains no history UI.
  - [ ] `npm run build` passes.
- **Commit:** `feat(history-ui): add agent change history panel`

### T17 - Backend analytics

- **Layer:** Backend.
- **Slice:** agent ticket counts.
- **Blocked by:** T06, T04.
- **Read:** SPEC (analytics), API (analytics), DATA, TEST (analytics).
- **Goal:** implement `GET /api/analytics`.
- **Scope:**
  - Agent only; customer 403.
  - Counts by status and category, zero-filled in the specified order.
  - Include total.
- **Out of scope:** frontend, time ranges, assignee analytics.
- **Acceptance criteria:**
  - [ ] Counts match the seed data.
  - [ ] Every status and category appears, including zeros.
  - [ ] Customer gets 403.
  - [ ] `pytest -q` passes analytics tests.
- **Commit:** `feat(analytics): add agent-only status and category counts`

### T18 - Frontend analytics

- **Layer:** Frontend.
- **Slice:** analytics page with CSS bars.
- **Blocked by:** T17, T05.
- **Read:** SPEC (analytics), API (analytics), UI (analytics), REF.
- **Goal:** implement `/analytics` and add the agent nav link.
- **Scope:**
  - `api/analytics.ts`, `AnalyticsPage`.
  - Total line, by-status and by-category rows, CSS width bars.
  - Loading, empty, error states.
  - Add `Analytics` to the header for agents only.
  - Add `RequireRole` for the agent-only analytics route.
  - Customer route redirects to `/tickets`.
- **Out of scope:** chart libraries, filters, date ranges.
- **Acceptance criteria:**
  - [ ] Agent sees counts matching the backend.
  - [ ] Bars render with CSS only; rows include labels and counts.
  - [ ] Customer cannot reach the page or see the nav link.
  - [ ] Empty, loading, and error states are one line.
  - [ ] `npm run build` passes.
- **Commit:** `feat(analytics-ui): add CSS bar analytics page`

### T19 - Release verification and docs

- **Layer:** Docs/verification.
- **Slice:** one-command demo with recorded evidence.
- **Blocked by:** T00-T18.
- **Read:** all specs, PLAN, STATE, TEST.
- **Goal:** finalize the README and verify the complete app.
- **Scope:**
  - README with run instructions, URL, demo logins, tests, schema relationships,
    design decisions, and improvements.
  - Run the full pytest suite.
  - Fresh-clone `docker compose up --build`; health; both roles; create; temp
    password; transitions; notes; history; analytics; filters; pagination;
    mobile width.
  - Record commands, results, pass/fail/not verified evidence, and limitations
    in the final report.
  - Update `STATE.md` to done.
- **Out of scope:** new features. Fix defects under the owning ticket scope; add
  a follow-up ticket if the fix is larger.
- **Acceptance criteria:**
  - [ ] All pytest tests pass.
  - [ ] `docker compose up --build` works from a clean checkout with no `.env`.
  - [ ] Health is green and both roles work in the browser.
  - [ ] Demo data appears and is idempotent on restart.
  - [ ] README covers every required section.
  - [ ] Final report has commands, evidence, and limitations.
- **Commit:** `docs: finalize README and release verification`

## 6. Common definition of done

Every ticket must meet all of these in addition to its own criteria:

- [ ] Scope stayed inside the ticket; no future-slice work.
- [ ] Backend tests pass, or frontend build plus manual checks pass.
- [ ] No secrets, debug logs, dead code, or unused dependencies.
- [ ] The app still starts from a clean checkout.
- [ ] Specs were followed; any deviation is recorded in `STATE.md`.
- [ ] `STATE.md` is updated with status, owner, completion time, and commit SHA.
- [ ] The ticket commit uses the exact message above.
- [ ] No remote or push was created.

## 7. Parallel-safe work

Default to one active ticket. If the user explicitly approves parallel work,
these pairs touch disjoint layers and can run after their blockers are done:

- T01 and T02 after T00.
- T05 and T06 after T04.
- T08 and T09 after T07.
- T10 and T11 after T09.
- T12 and T13 after T11 and T08.
- T14 and T15 after T13.
- T16 and T17 after T15 and T12.

Both agents must claim different tickets in `STATE.md` before coding. Never run
two tickets that touch the same migration, the same shared component, or the
same API area in parallel.

## 8. Reference assets

- Reference images belong in `docs/reference/`.
- Every frontend ticket must inspect that directory before styling.
- `docs/UI.md` is the behavioral and copy source of truth. When images exist,
  follow them for visual details; when they conflict with UI behavior or copy,
  `docs/UI.md` wins.
- If `docs/reference/` has no images, say so in the ticket notes and proceed
  with `docs/UI.md`. Do not invent assets.

## 9. Release checklist

- [ ] All tickets T00-T19 are `done` in `STATE.md`.
- [ ] `pytest -q` passes.
- [ ] `docker compose up --build` works from a fresh checkout.
- [ ] Health, both roles, create, update, notes, history, analytics, filters,
      pagination, and mobile checks are recorded.
- [ ] README is complete.
- [ ] Final report is complete.
- [ ] No remote was created and nothing was pushed.







