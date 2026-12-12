# Data Model

## 1. Relationships

- `users` 1-to-many `tickets.customer_id`
- `users` 1-to-many `tickets.assignee_id` (nullable)
- `users` 1-to-many `tickets.created_by_id`
- `tickets` 1-to-many `ticket_notes`
- `tickets` 1-to-many `ticket_history`
- `users` 1-to-many `ticket_notes.author_id`
- `users` 1-to-many `ticket_history.changed_by_id`

A ticket has one customer, one optional assignee, one creator, many notes, and
many history rows.

## 2. Conventions

- Use SQLite `INTEGER PRIMARY KEY` ids.
- Store all timestamps in UTC. API responses use ISO-8601 with `Z`. The browser
  converts to local time.
- Use one SQLAlchemy datetime helper/type so SQLite cannot leak naive local
  times. Reading a timestamp always returns an aware UTC value.
- Normalize email with trim and lowercase before insert and lookup. Enforce
  uniqueness with a unique index, not `COLLATE NOCASE`.
- Trim and validate text in the application before writing.
- Use one transaction per mutation. Ticket changes and their history rows commit
  or roll back together.
- There are no user-facing deletes.

## 3. Tables

### `users`

| Column | Type | Null | Constraints |
| --- | --- | --- | --- |
| `id` | INTEGER | No | Primary key, autoincrement |
| `name` | VARCHAR(200) | No | Trimmed, non-empty |
| `email` | VARCHAR(254) | No | Unique, trimmed, lowercased |
| `password_hash` | VARCHAR(255) | No | Argon2id hash |
| `role` | VARCHAR(16) | No | `CHECK role IN ('agent','customer')` |
| `created_at` | DATETIME | No | UTC |

### `tickets`

| Column | Type | Null | Constraints |
| --- | --- | --- | --- |
| `id` | INTEGER | No | Primary key, autoincrement |
| `title` | VARCHAR(200) | No | Trimmed, non-empty |
| `description` | TEXT | No | Trimmed, non-empty |
| `customer_id` | INTEGER | No | FK `users.id`, `ON DELETE RESTRICT` |
| `assignee_id` | INTEGER | Yes | FK `users.id`, `ON DELETE RESTRICT` |
| `created_by_id` | INTEGER | No | FK `users.id`, `ON DELETE RESTRICT` |
| `priority` | VARCHAR(16) | No | `CHECK priority IN ('Low','Medium','High','Urgent')` |
| `status` | VARCHAR(24) | No | `CHECK status IN ('Open','In Progress','Awaiting Customer','Resolved','Closed')` |
| `category` | VARCHAR(16) | No | `CHECK category IN ('Billing','Technical','Account','General')` |
| `created_at` | DATETIME | No | UTC |
| `updated_at` | DATETIME | No | UTC, not earlier than `created_at` |

Role checks for `customer_id`, `assignee_id`, and `created_by_id` are enforced
in the service layer. SQLite cannot express those checks without triggers.
`assignee_id = NULL` means unassigned.

### `ticket_notes`

| Column | Type | Null | Constraints |
| --- | --- | --- | --- |
| `id` | INTEGER | No | Primary key, autoincrement |
| `ticket_id` | INTEGER | No | FK `tickets.id`, `ON DELETE RESTRICT` |
| `author_id` | INTEGER | No | FK `users.id`, `ON DELETE RESTRICT` |
| `body` | TEXT | No | Trimmed, non-empty |
| `created_at` | DATETIME | No | UTC |

### `ticket_history`

| Column | Type | Null | Constraints |
| --- | --- | --- | --- |
| `id` | INTEGER | No | Primary key, autoincrement |
| `ticket_id` | INTEGER | No | FK `tickets.id`, `ON DELETE RESTRICT` |
| `changed_by_id` | INTEGER | No | FK `users.id`, `ON DELETE RESTRICT` |
| `field` | VARCHAR(16) | No | `CHECK field IN ('status','priority','category','assignee')` |
| `old_value` | TEXT | Yes | Human-readable value; null means unassigned |
| `new_value` | TEXT | Yes | Human-readable value; null means unassigned |
| `changed_at` | DATETIME | No | UTC |

`old_value` and `new_value` store enum labels or agent names, not ids. This keeps
history readable without joins and preserves the value at the time of change.

## 4. Indexes

Create these indexes in the initial migration:

- Unique index on `users.email`.
- `tickets.status`
- `tickets.priority`
- `tickets.category`
- `tickets.assignee_id`
- `tickets.customer_id`
- `tickets(created_at DESC, id DESC)` for the default sort.
- `ticket_notes(ticket_id, created_at)`
- `ticket_history(ticket_id, changed_at)`

Substring search with `LIKE '%q%'` cannot use a normal index. A scan is
acceptable at this scale; document FTS5 as a future improvement rather than
adding it.

## 5. SQLite pragmas

Enable these on every connection through a SQLAlchemy connect event:

- `PRAGMA foreign_keys=ON`
- `PRAGMA journal_mode=WAL`
- `PRAGMA busy_timeout=5000`

Run exactly one application worker. Do not add a separate database server.

## 6. History immutability

The initial migration creates triggers that abort any update or delete on
`ticket_history`:

- `ticket_history_no_update`
- `ticket_history_no_delete`

The application also exposes no update or delete endpoint. Both layers are
required.

## 7. Migrations

- Use Alembic. The initial migration creates all four tables, constraints,
  indexes, and history triggers.
- Provide a working downgrade that drops triggers, indexes, and tables in reverse
  dependency order.
- The app startup runs `alembic upgrade head`. Do not use `create_all` in the
  runtime path.
- Tests run migrations against their temporary database, so the migration itself
  is exercised.
- `alembic upgrade head` must be safe to run repeatedly.

## 8. Startup sequence

The container entrypoint runs these steps in order:

1. Resolve the secret:
   - Use a non-empty `SECRET_KEY` environment variable if present.
   - Otherwise read `/data/secret_key`.
   - If the file is missing, generate `secrets.token_urlsafe(32)`, write it
     atomically with mode `0600`, and use it.
   - If the file exists but is unreadable or empty, fail fast with a clear log.
2. Run `alembic upgrade head`.
3. Seed demo data when `SEED_DEMO_DATA` is true and the seed guard allows it.
4. Start Uvicorn with one worker on `0.0.0.0:8000`.

The SQLite file is `/data/app.db`. The Docker named volume is mounted at
`/data`, and the non-root application user must own it. The healthcheck calls
`GET /api/health`, which runs `SELECT 1`.

## 9. Seed data

Use the accounts and counts in `docs/SPEC.md` section 11.

- Run the seed in one transaction.
- Guard with `SELECT COUNT(*) FROM users`. If any user exists, skip the whole
  seed. This makes a second startup a no-op.
- Hash `Demo1234!` at seed time; do not hardcode a password hash.
- Insert 30 tickets with the exact distribution from `docs/SPEC.md`.
- For every non-`Open` seeded ticket, insert history rows that trace a valid
  path through the transition matrix. Add some priority, category, and assignee
  changes. Keep `created_at <= changed_at <= updated_at` and `created_at <=
  updated_at`.
- Insert 6 notes authored by agents.
- Use deterministic values so tests and screenshots are repeatable.
- If `SEED_DEMO_DATA=false`, do not seed and log a warning. Do not create a
  bootstrap account.

## 10. Data invariants

- Email uniqueness is case-insensitive through normalization plus a unique
  index.
- `tickets.customer_id` points to a `customer`.
- `tickets.assignee_id`, when set, points to an `agent`.
- `tickets.created_by_id` points to an `agent`.
- Enum columns contain only the listed values.
- History `field` contains only the four tracked fields.
- History rows are never updated or deleted.
- Notes are never updated or deleted.
- `updated_at >= created_at` for every ticket.
- All stored times are UTC.
