# State Ledger

> **READ THIS FIRST.** This is the live tracker for every agent working on this
> repository, including agents in separate chat sessions. Read it before
> opening `PLAN.md` or any code. Update it before and after every ticket.

Last updated: `2026-12-12T17:53:00Z`
Plan: `PLAN.md` (version 1)
Current phase: Complete
Next ready ticket: **None**
Active ticket: **none**
Last completed ticket: **T19 (66e8898)**
Post-review hardening: **complete (`f7197dc`)**

## 1. Rules for every agent

1. Read this file completely, then read your ticket in `PLAN.md`.
2. Read every spec file listed for your ticket in the reading map below.
3. Confirm every blocker is `done`. If not, stop and do not code.
4. Claim the ticket by setting `Status` to `in_progress`, filling `Owner`, and
   setting `Started (UTC)`. Use a unique agent/session handle.
5. Work only inside the ticket scope. Do not implement future tickets.
6. Run the ticket's acceptance checks. Do not mark a ticket `done` without them.
7. Commit with the exact message in the commit map. Include the `STATE.md`
   update in the same commit when possible.
8. Set `Status` to `done`, fill `Completed (UTC)` and `Commit`, and add a short
   note. If a separate ledger commit is needed, use
   `chore(state): complete TXX`.
9. If blocked, set `Status` to `blocked`, write the reason and what you tried in
   `Notes`, and do not commit unfinished feature code.
10. Do not create a remote and do not push. Commit locally only.
11. Do not edit a completed ticket's implementation outside a new ticket or a
    documented fix. Append ledger notes instead of rewriting history.
12. Default to one active ticket. Parallel work is allowed only for the
    parallel-safe pairs in section 7 and only if the user approves it.

### Claim commit

If another session may be working at the same time, commit the claim first:

```text
chore(state): start TXX
```

A solo agent may include the claim in the implementation commit instead.

## 2. Status definitions

| Status | Meaning |
| --- | --- |
| `todo` | Not ready; blockers are not all done |
| `ready` | All blockers are done; not claimed |
| `in_progress` | Claimed by the named owner |
| `blocked` | Cannot proceed; reason in `Notes` |
| `done` | Acceptance passed; commit recorded |

## 3. Spec aliases

| Alias | File |
| --- | --- |
| PDF | `Full_Stack_Intern_Assignment.pdf` |
| PROMPT | `PROMPT.md` |
| SPEC | `docs/SPEC.md` |
| DATA | `docs/DATA.md` |
| API | `docs/API.md` |
| UI | `docs/UI.md` |
| TEST | `docs/TESTING.md` |
| REF | `docs/reference/README.md` and any images in `docs/reference/` |
| PLAN | `PLAN.md` (the ticket section) |
| STATE | `STATE.md` (this file) |

## 4. Ledger

| ID | Slice | Layer | Status | Blocked by | Owner | Commit | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T00 | Backend scaffold | Backend | `done` | None | codex-main | `a75582f` | Completed 2026-12-12T10:25:19Z. Health, tests, non-root container, persistent secret, and JSON 404 verified. |
| T01 | Data model and seed | Backend | `done` | T00 | codex-db | `cce96a8` | Completed 2026-12-12T10:37:46Z. 19 tests pass; migration, seed counts, idempotence, and triggers verified. |
| T02 | Frontend scaffold | Frontend | `done` | T00 | codex-ui | `aaff925` | Completed 2026-12-12T10:40:55Z. Build and 375px browser check passed. No reference images; used docs/UI.md. |
| T03 | Static integration | Infra/backend | `done` | T00, T02 | codex-main | `6d1126f` | Completed 2026-12-12T10:59:07Z. Docker serves SPA and deep routes; `/api/nope` JSON 404; non-root one worker. |
| T04 | Backend auth | Backend | `done` | T01, T03 | codex-main | `5ac772f` | Completed 2026-12-12T11:02:17Z. Login cookie, me, logout, expiry, tamper, and role gate tests pass. |
| T05 | Frontend auth | Frontend | `done` | T04 | codex-auth-ui | `be8b696` | Completed 2026-12-12T11:25:01Z. Build and 36/36 Playwright checks passed at 375px. |
| T06 | Backend ticket read | Backend | `done` | T04 | codex-tickets | `6a63291` | Completed 2026-12-12T11:25:01Z. 26 read tests; 53 total pass. |
| T07 | Frontend dashboard | Frontend | `done` | T06 | codex-dashboard | `e5a8ce9` | Completed 2026-12-12T12:00:46Z. Build and 375px agent/customer browser checks passed. |
| T08 | Frontend detail read | Frontend | `done` | T06, T07 | codex-detail | `2034c35` | Completed 2026-12-12T12:24:24Z. Build and 375px detail/foreign-404 browser checks passed. |
| T09 | Backend ticket create | Backend | `done` | T06 | codex-create | `95cf542` | Completed 2026-12-12T12:00:46Z. 36 create cases; 89 backend tests pass. |
| T10 | Frontend ticket create | Frontend | `done` | T09, T07 | codex-create-ui | `75aa150` | Completed 2026-12-12T13:03:00Z. Build and 53/53 browser checks passed. |
| T11 | Backend update + history write | Backend | `done` | T09 | codex-update | `42f6288` | Completed 2026-12-12T12:24:24Z. 66 update cases; 155 backend tests pass. |
| T12 | Frontend edit + assign | Frontend | `done` | T11, T08 | codex-edit-ui | `050521f` | Completed 2026-12-12T13:27:33Z. Build passed; 52/52 Playwright checks passed at 375px. |
| T13 | Backend notes | Backend | `done` | T11 | codex-notes | `eeee383` | Completed 2026-12-12T13:03:00Z. 19 notes tests; 174 backend tests pass. |
| T14 | Frontend notes | Frontend | `done` | T13, T12 | codex-notes-ui | `9d76171` | Completed 2026-12-12T13:48:00Z. Build passed; 36/36 Playwright checks at 375px; no reference images. |
| T15 | Backend history read | Backend | `done` | T11 | codex-history | `787220f` | Completed 2026-12-12T13:27:33Z. 192 backend tests pass. |
| T16 | Frontend history | Frontend | `done` | T15, T12 | codex-history-ui | `24a4260` | Completed 2026-12-12T14:11:17Z. Build passed; 40/40 Playwright checks at 375px; no reference images. |
| T17 | Backend analytics | Backend | `done` | T06, T04 | codex-analytics | `bf73aba` | Completed 2026-12-12T13:46:06Z. Agent-only counts, zero-fill order, 401/403 coverage; 200 backend tests pass. |
| T18 | Frontend analytics | Frontend | `done` | T17, T05 | codex-analytics-ui | `e756bf1` | Completed 2026-12-12T14:11:17Z. Build passed; 55/55 Playwright checks at 375px; agent-only nav/route. |
| T19 | Release and docs | Docs/verification | `done` | T00-T18 | codex-release | `66e8898` | Completed 2026-12-12T14:34:21Z. Fresh-volume E2E, 200 tests, 53/53 API checks, 68/68 browser checks; README and report finalized. |

## 5. Commit map

Use these exact messages after the ticket is implemented and tested.

| ID | Commit message |
| --- | --- |
| T00 | `chore(backend): scaffold FastAPI app, SQLite, Docker, and healthcheck` |
| T01 | `feat(db): add ticket schema, constraints, indexes, triggers, and demo seed` |
| T02 | `chore(frontend): scaffold React, Tailwind, router, query client, and app shell` |
| T03 | `build: serve built React app from the FastAPI container` |
| T04 | `feat(auth): add Argon2 login, JWT cookie sessions, logout, and me` |
| T05 | `feat(auth-ui): add login, session bootstrap, and sign out` |
| T06 | `feat(tickets): add scoped ticket read APIs, agent choices, search, filters, and pagination` |
| T07 | `feat(tickets-ui): add dashboard with URL-backed filters and pagination` |
| T08 | `feat(tickets-ui): add read-only ticket detail` |
| T09 | `feat(tickets): create tickets and onboard new customers with one-time passwords` |
| T10 | `feat(tickets-ui): add create form and one-time customer password panel` |
| T11 | `feat(tickets): update tickets, assign agents, enforce transitions, and write history` |
| T12 | `feat(tickets-ui): add edit form, assignment, and allowed status transitions` |
| T13 | `feat(notes): add agent-only ticket notes` |
| T14 | `feat(notes-ui): add agent notes panel` |
| T15 | `feat(history): expose agent-only ticket change history` |
| T16 | `feat(history-ui): add agent change history panel` |
| T17 | `feat(analytics): add agent-only status and category counts` |
| T18 | `feat(analytics-ui): add CSS bar analytics page` |
| T19 | `docs: finalize README and release verification` |

## 6. Reading map

Every ticket also requires `STATE`, its `PLAN` section, and the files below.

| ID | Must read before coding |
| --- | --- |
| T00 | PDF, PROMPT, SPEC, DATA, API, TEST |
| T01 | PDF, PROMPT, SPEC, DATA, API, TEST |
| T02 | PDF, PROMPT, SPEC, UI, API, REF |
| T03 | PROMPT, API, TEST, UI |
| T04 | PROMPT, SPEC, API, DATA, TEST |
| T05 | PROMPT, SPEC, API, UI, REF |
| T06 | SPEC, API, DATA, TEST |
| T07 | SPEC, API, UI, REF |
| T08 | SPEC, API, UI, REF |
| T09 | SPEC, API, DATA, TEST |
| T10 | SPEC, API, UI, REF |
| T11 | SPEC, API, DATA, TEST |
| T12 | SPEC, API, UI, REF |
| T13 | SPEC, API, DATA, TEST |
| T14 | SPEC, API, UI, REF |
| T15 | SPEC, API, DATA, TEST |
| T16 | SPEC, API, UI, REF |
| T17 | SPEC, API, DATA, TEST |
| T18 | SPEC, API, UI, REF |
| T19 | PDF, PROMPT, SPEC, DATA, API, UI, TEST, REF |


## 7. Parallel-safe work

Default to one active ticket. If the user explicitly approves parallel work,
these pairs touch disjoint layers and may run after their blockers are done:

- T01 and T02 after T00.
- T05 and T06 after T04.
- T08 and T09 after T07.
- T10 and T11 after T09.
- T12 and T13 after T11 and T08.
- T14 and T15 after T13.
- T16 and T17 after T15 and T12.

Both agents must claim different rows in the ledger before coding. Never run two
tickets that touch the same migration, shared component, or API area in parallel.

## 8. Global blockers and risks

- **Reference images:** `docs/reference/` currently has only its README. Frontend
  agents must check it, use any images that are added, and otherwise follow
  `docs/UI.md` and record the absence in the ledger. This is a risk, not a hard
  blocker.
- **Docker/browser availability:** not assumed. T19 must record what actually
  ran and mark anything unverified.
- **Repository publishing:** the user explicitly requested a push on
  2026-12-12. `origin` is
  `https://github.com/sujal-suhaas/customer-support-ticket-tracker` and `master`
  tracks `origin/master`. The repository is public.
- **Schema ownership:** T01 owns the schema, migration, triggers, and seed. Later
  tickets must not add tables or migrations unless a new ticket is created for a
  real defect.
- **Fixed stack:** do not add Redis, a separate database server, a UI component
  library, a chart library, an icon library, a form library, or Playwright.
- **Secrets:** commit no secrets. The generated key lives in `/data`.
- **Lockfiles:** pin exact versions and commit both dependency lockfiles.
- **Parallel edits:** do not edit another owner's ticket files. If a conflict is
  unavoidable, stop and mark the ticket `blocked`.
- **Scope creep:** if a ticket needs work outside its scope, split it and add the
  new ticket to `PLAN.md` and this ledger before coding.

## 9. Per-ticket checklist

Before coding:

- [ ] Read `STATE.md`, the `PLAN.md` ticket, and every required spec.
- [ ] Confirm every blocker is `done`.
- [ ] Claim the row with owner and start time.
- [ ] Confirm no other agent owns overlapping files.
- [ ] Frontend only: inspect `docs/reference/` before styling.

Before marking done:

- [ ] Every acceptance criterion in the ticket is satisfied.
- [ ] Required tests or build/manual checks pass.
- [ ] No future-slice work was added.
- [ ] No secrets, debug output, dead code, or unused dependencies.
- [ ] App still starts.
- [ ] Ledger has `done`, completion time, commit SHA, and a short note.
- [ ] Commit message matches the commit map exactly.
- [ ] Pushed only after explicit user approval.

## 10. Change log

Append one row per claim, completion, block, or meaningful correction. Do not
rewrite earlier rows.

| UTC time | Agent | Ticket | Event | Commit |
| --- | --- | --- | --- | --- |
| 2026-12-12T09:43:38Z | Codex | - | Created `PLAN.md`, `STATE.md`, reference asset guide, and updated `AGENTS.md` | - |
| 2026-12-12T09:43:38Z | Codex | - | Renamed the ledger to `STATE.md` per user request | - |
| 2026-12-12T09:43:38Z | Codex | - | Refined T05/T06 dependencies, agent-choice ownership, and commit messages | - |
| 2026-12-12T10:25:19Z | Codex | T00 | Completed backend scaffold; Docker smoke test and 5 tests pass | `a75582f` |
| 2026-12-12T10:29:56Z | Codex | T01 | Claimed for parallel backend work | - |
| 2026-12-12T10:29:56Z | Codex | T02 | Claimed for parallel frontend work | - |
| 2026-12-12T10:37:46Z | codex-db | T01 | Schema, migration, seed, and data tests complete; 19 passed | `cce96a8` |
| 2026-12-12T10:40:55Z | codex-ui | T02 | Frontend shell built; 375px Playwright smoke check passed; no reference images present | `aaff925` |
| 2026-12-12T10:41:42Z | codex-main | T03 | Claimed static integration | - |
| 2026-12-12T10:59:07Z | codex-main | T03 | Single-container SPA serving verified with Docker | `6d1126f` |
| 2026-12-12T10:59:52Z | codex-main | T04 | Claimed backend authentication | - |
| 2026-12-12T11:02:17Z | codex-main | T04 | Auth endpoints and 8 auth tests complete; 27 total pass | `5ac772f` |
| 2026-12-12T11:02:35Z | codex-main | T05 | Claimed frontend authentication in parallel | - |
| 2026-12-12T11:02:35Z | codex-main | T06 | Claimed backend ticket read in parallel | - |
| 2026-12-12T11:25:01Z | codex-auth-ui | T05 | Login/session/sign-out complete; browser checks pass | `be8b696` |
| 2026-12-12T11:25:01Z | codex-tickets | T06 | Scoped read APIs, filters, pagination, and agent choices complete | `6a63291` |
| 2026-12-12T11:26:57Z | codex-main | T07 | Claimed dashboard in parallel | - |
| 2026-12-12T11:26:57Z | codex-main | T09 | Claimed ticket create in parallel | - |
| 2026-12-12T12:00:46Z | codex-dashboard | T07 | Dashboard filters, table, badges, and pagination complete | `e5a8ce9` |
| 2026-12-12T12:00:46Z | codex-create | T09 | Atomic create, onboarding, and one-time password complete | `95cf542` |
| 2026-12-12T12:01:32Z | codex-main | T08 | Claimed detail read in parallel | - |
| 2026-12-12T12:01:32Z | codex-main | T11 | Claimed update/history backend in parallel | - |
| 2026-12-12T12:24:24Z | codex-detail | T08 | Read-only detail and scoped 404 complete | `2034c35` |
| 2026-12-12T12:24:24Z | codex-update | T11 | Update, transitions, and history writes complete | `42f6288` |
| 2026-12-12T12:25:56Z | codex-main | T10 | Claimed create UI in parallel | - |
| 2026-12-12T12:25:56Z | codex-main | T13 | Claimed notes backend in parallel | - |
| 2026-12-12T13:03:00Z | codex-create-ui | T10 | Create form and one-time password panel complete | `75aa150` |
| 2026-12-12T13:03:00Z | codex-notes | T13 | Agent-only notes endpoints complete | `eeee383` |
| 2026-12-12T13:05:27Z | codex-main | T12 | Claimed edit UI in parallel | - |
| 2026-12-12T13:05:27Z | codex-main | T15 | Claimed history read in parallel | - |
| 2026-12-12T13:27:33Z | codex-edit-ui | T12 | Edit form, assignment, and status transitions complete; build and 52/52 browser checks pass | `050521f` |
| 2026-12-12T13:27:33Z | codex-history | T15 | Agent-only history read complete; 192 backend tests pass | `787220f` |
| 2026-12-12T13:27:33Z | Codex | T14 | Claimed notes UI in parallel | - |
| 2026-12-12T13:27:33Z | Codex | T17 | Claimed analytics backend in parallel | - |
| 2026-12-12T13:46:06Z | codex-analytics | T17 | Agent-only analytics counts complete; 8 analytics tests, 200 total pass | `bf73aba` |
| 2026-12-12T13:48:00Z | codex-notes-ui | T14 | Agent notes panel complete; build and 36/36 browser checks pass | `9d76171` |
| 2026-12-12T13:48:37Z | Codex | T16 | Claimed history UI in parallel | - |
| 2026-12-12T13:48:37Z | Codex | T18 | Claimed analytics UI in parallel | - |
| 2026-12-12T14:11:17Z | codex-history-ui | T16 | History panel complete; build and 40/40 browser checks pass | `24a4260` |
| 2026-12-12T14:11:17Z | codex-analytics-ui | T18 | Analytics page complete; build and 55/55 browser checks pass | `e756bf1` |
| 2026-12-12T14:12:20Z | Codex | T19 | Claimed release verification and docs | - |
| 2026-12-12T14:34:21Z | codex-release | T19 | Release verification complete; fresh volume, persistence, 53/53 API and 68/68 browser checks pass | `66e8898` |
| 2026-12-12T17:08:03Z | Codex | - | Listed demo passwords, created private GitHub repository, and pushed `master` | `34b1542` |
| 2026-12-12T17:08:03Z | Codex | - | Corrected README and release report to reflect the published repository | `dc33bbd` |
| 2026-12-12T17:13:27Z | Codex | - | Renamed the repo to customer-support-ticket-tracker, made it public, and updated docs | `5f3f1c5` |
| 2026-12-12T17:52:00Z | Codex | - | Post-review: fixed CRLF scripts, concurrent and stale updates, README test setup, accent search, input bounds, session expiry, compose env, and Alembic metadata | `f7197dc` |
| 2026-12-12T17:53:00Z | Codex | - | Verified 210 backend tests, 19/19 hardening browser checks, live status race (one 200, one 409), and fresh-volume Docker startup | `f7197dc` |

## 11. Post-review hardening (2026-12-12)

A submission review found four blocking problems and five smaller issues, all
fixed in `f7197dc`:

- `.gitattributes` forces LF for shell scripts, so a Windows clone with
  `core.autocrlf=true` can run `backend/entrypoint.sh`.
- Status updates use a conditional `UPDATE ... WHERE status = expected_status`;
  stale writers get `409` and write no history.
- The edit form sends only changed fields, so an old page cannot silently undo
  another agent's priority or assignee change.
- README test steps use `requirements-dev.txt` and work on Windows, macOS, and
  Linux; frontend uses `npm install` for npm 10+.
- Search normalizes accents, so `Émile` matches `emile` and `ÉMILE`.
- Page and ID inputs are bounded and return `422` instead of server errors.
- Expired sessions dispatch `session-expired` and redirect to `/login`.
- Compose forwards `SECRET_KEY` and `SEED_DEMO_DATA`.
- Alembic imports all models for autogenerate.

Evidence: 210 backend tests pass, the frontend build passes, a fresh Docker
volume is healthy, a fresh Windows clone with `core.autocrlf=true` built and ran
healthy, a live concurrent status race produced exactly one `200` and one `409`,
and 19/19 Playwright hardening checks passed for partial saves, stale-page
protection, no-op saves, session expiry, and both roles. Details are in
`docs/RELEASE_REPORT.md`.

## 12. Handoff

All tickets T00-T19 are `done`. Do not start feature work without a new ticket.
Run `docker compose up --build`, open `http://localhost:8000`, and see
`README.md` and `docs/RELEASE_REPORT.md` for the final state.

Fresh-agent rules still apply: read this file and the relevant specs, claim a new
ticket if one is added, test it, and commit. `origin` exists and `master` tracks
it; push only when the user explicitly asks.





