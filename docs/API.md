# API Contract

## 1. Conventions

- Base path: `/api`.
- JSON request and response bodies, UTF-8.
- Same origin only. Do not add CORS middleware.
- Authentication is the `session` cookie described below.
- Ids are positive integers.
- All timestamps are ISO-8601 UTC with a `Z` suffix.
- Reject unknown JSON body fields with `422`.
- Enforce roles on the server for every endpoint.
- No API versioning.

### Error envelope

Every non-2xx response uses one shape:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "fields": {
      "title": "Must be 1-200 characters."
    }
  }
}
```

`fields` is optional. Keys are JSON field names or query parameter names.
Messages are short and safe. Never include stack traces, SQL, or passwords.

| HTTP | `code` | Use |
| --- | --- | --- |
| 401 | `invalid_credentials` | Bad login email or password |
| 401 | `unauthenticated` | Missing, expired, or invalid session |
| 403 | `forbidden` | Authenticated customer on an agent-only endpoint |
| 404 | `not_found` | Missing ticket or another customer's ticket |
| 405 | `method_not_allowed` | Unsupported method |
| 409 | `invalid_transition` | Disallowed status change |
| 409 | `email_is_agent` | Customer email belongs to an agent |
| 422 | `validation_error` | Invalid body, query, enum, or empty PATCH |
| 500 | `internal_error` | Unexpected failure |
| 503 | `unavailable` | Health check cannot reach the database |

## 2. Types

### `User`

```json
{
  "id": 1,
  "name": "Avery Agent",
  "email": "agent1@example.com",
  "role": "agent"
}
```

`role` is `agent` or `customer`.

### `TicketSummary`

```json
{
  "id": 1,
  "title": "Duplicate charge",
  "customer": {
    "id": 4,
    "name": "Casey Customer",
    "email": "customer1@example.com"
  },
  "assignee": {
    "id": 1,
    "name": "Avery Agent"
  },
  "priority": "High",
  "status": "Open",
  "category": "Billing",
  "created_at": "2026-12-01T10:00:00Z",
  "updated_at": "2026-12-01T10:00:00Z"
}
```

`assignee` is `null` when unassigned. `customer` and `assignee` never include
password data.

### `TicketDetail`

`TicketSummary` plus:

- `description`
- `created_by`: `{ "id": 1, "name": "Avery Agent" }`

Notes and history are never embedded. They are separate agent-only endpoints.

### `Note`

```json
{
  "id": 1,
  "body": "Requested a screenshot.",
  "author": {
    "id": 1,
    "name": "Avery Agent"
  },
  "created_at": "2026-12-01T11:00:00Z"
}
```

### `HistoryEntry`

```json
{
  "id": 1,
  "field": "status",
  "old_value": "Open",
  "new_value": "In Progress",
  "changed_by": {
    "id": 1,
    "name": "Avery Agent"
  },
  "changed_at": "2026-12-01T12:00:00Z"
}
```

`field` is `status`, `priority`, `category`, or `assignee`. `old_value` and
`new_value` are human-readable labels or agent names. `null` means unassigned.

## 3. Authentication

### `POST /api/auth/login`

Public. Body:

```json
{
  "email": "agent1@example.com",
  "password": "Demo1234!"
}
```

- Trim and lowercase email.
- Verify the Argon2id hash. For an unknown email, verify against a dummy hash.
- Success: `200` with `{ "user": User }` and a `Set-Cookie` for `session`.
- Bad credentials: `401 invalid_credentials`.
- Invalid body: `422 validation_error`.

Cookie:

- Name: `session`
- Value: JWT signed with HS256
- Claims: `sub` (user id as a string), `iat`, `exp`
- Lifetime: 7 days
- Attributes: `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure=false` for localhost

The API loads the user from the database on every request and uses the database
role. A token for a deleted user is treated as unauthenticated.

### `POST /api/auth/logout`

Public and idempotent. Always returns `204` and clears the `session` cookie,
even when no valid session is present.

### `GET /api/auth/me`

Requires a session. Returns `200` with `{ "user": User }`, or `401
unauthenticated`.

## 4. Tickets

### `GET /api/tickets`

Both roles. Customers see only tickets where `customer_id` is their own.

Query parameters:

| Name | Type | Default | Rules |
| --- | --- | --- | --- |
| `q` | string | none | Trim; empty ignored; max 200; case-insensitive substring over title, customer name, customer email; escape `%`, `_`, and `\` |
| `status` | enum | none | Exact status |
| `priority` | enum | none | Exact priority |
| `category` | enum | none | Exact category |
| `assignee` | string | none | Agent id or `unassigned` |
| `page` | integer | 1 | Minimum 1 |
| `page_size` | integer | 10 | 1-100 |

- Filters combine with AND.
- `q` matches any of its three fields with OR.
- Sort by `created_at DESC, id DESC`.
- Run filtering, counting, sorting, and pagination in the database.
- Customers may send any filter; the role scope always applies.
- Invalid enum, assignee, page, or page_size: `422 validation_error`.

Response:

```json
{
  "items": [TicketSummary],
  "total": 30,
  "page": 1,
  "page_size": 10
}
```

`total` is the count before pagination. A page beyond the end returns `items: []`
with the correct total.

### `POST /api/tickets`

Agent only. Customer: `403 forbidden`.

Body:

```json
{
  "title": "Duplicate charge",
  "description": "Charged twice for the same order.",
  "customer_name": "Casey Customer",
  "customer_email": "customer1@example.com",
  "priority": "High",
  "category": "Billing",
  "assignee_id": 1
}
```

Rules:

- `title`, `description`, `customer_email`, `priority`, and `category` are
  required.
- `customer_name` is required only when `customer_email` does not match an
  existing customer. It may be omitted for an existing customer.
- If the email matches an existing customer, reuse that account and ignore any
  supplied name. Never rename the customer.
- If the email matches an agent, return `409 email_is_agent` and create nothing.
- If a new customer is created, generate a 16-character URL-safe temporary
  password, hash it, and return it once.
- `assignee_id` is optional and may be `null`; when set it must be an agent.
- Status is always `Open`. The body does not accept `status` or `customer_id`.
- The ticket, any new customer account, and any history rows commit atomically.
- If a concurrent insert creates the same email, roll back and reuse that
  customer instead of creating a duplicate.

Success: `201`

```json
{
  "ticket": TicketDetail,
  "temporary_password": "aB3dE5gH7jK9mN2p"
}
```

`temporary_password` is `null` for an existing customer. It is never available
again from any endpoint.

### `GET /api/tickets/{id}`

Both roles. Agents may read any ticket. Customers may read only their own; any
other or missing id returns `404 not_found`.

Success: `200` with `TicketDetail`.

### `PATCH /api/tickets/{id}`

Agent only. Customer: `403 forbidden`.

Body is a partial update. Only supplied fields change:

```json
{
  "title": "Duplicate charge on order 42",
  "description": "Updated description.",
  "priority": "Urgent",
  "category": "Technical",
  "assignee_id": null,
  "status": "In Progress"
}
```

Rules:

- Omitting a field leaves it unchanged.
- `assignee_id: null` unassigns. Omitting `assignee_id` does not unassign.
- `assignee_id` must identify an agent when non-null.
- An empty body is `422 validation_error`.
- Unknown fields are `422 validation_error`.
- Status must be the current status or an allowed next status. A same-status
  update is a no-op. Any other transition is `409 invalid_transition`.
- Validate the whole request before writing. If any part fails, change nothing.
- A status, priority, category, or assignee change writes one history row per
  changed field in the same transaction.
- A title or description change updates `updated_at` but writes no history.
- A request that changes no values returns the ticket unchanged and writes no
  history.
- The customer cannot be changed through this endpoint.

Success: `200` with `TicketDetail`.

## 5. Notes

### `GET /api/tickets/{id}/notes`

Agent only. Customer: `403 forbidden`. Missing ticket: `404 not_found`.

Returns `200`:

```json
{
  "items": [Note]
}
```

Oldest first. No pagination.

### `POST /api/tickets/{id}/notes`

Agent only. Customer: `403 forbidden`. Missing ticket: `404 not_found`.

Body:

```json
{
  "body": "Requested a screenshot."
}
```

- Trimmed body, 1-10,000 characters.
- Author is the current agent.
- Notes are append-only. There is no edit or delete endpoint.
- Adding a note does not change the ticket's `updated_at`.

Success: `201` with the created `Note`.

## 6. History

### `GET /api/tickets/{id}/history`

Agent only. Customer: `403 forbidden`. Missing ticket: `404 not_found`.

Returns `200`:

```json
{
  "items": [HistoryEntry]
}
```

Oldest first. No pagination. Only the four tracked fields appear.

## 7. Agents

### `GET /api/agents`

Agent only. Customer: `403 forbidden`.

Returns `200`, sorted by name:

```json
{
  "items": [
    { "id": 1, "name": "Avery Agent" },
    { "id": 2, "name": "Blake Agent" }
  ]
}
```

Only users with role `agent` appear.

## 8. Analytics

### `GET /api/analytics`

Agent only. Customer: `403 forbidden`.

Returns `200`:

```json
{
  "total": 30,
  "by_status": [
    { "status": "Open", "count": 6 },
    { "status": "In Progress", "count": 6 },
    { "status": "Awaiting Customer", "count": 6 },
    { "status": "Resolved", "count": 6 },
    { "status": "Closed", "count": 6 }
  ],
  "by_category": [
    { "category": "Billing", "count": 8 },
    { "category": "Technical", "count": 8 },
    { "category": "Account", "count": 7 },
    { "category": "General", "count": 7 }
  ]
}
```

Return every enum value in that order, including zero counts. Counts cover all
tickets.

## 9. Health

### `GET /api/health`

Public. Runs `SELECT 1` against the database.

- Success: `200` with `{ "status": "ok" }`.
- Database failure: `503` with `code: "unavailable"`.

This endpoint is also the Docker healthcheck target.

## 10. Validation limits

| Field | Rule |
| --- | --- |
| `email` | Trim, lowercase, max 254, valid email |
| `name` | Trim, 1-200 |
| `title` | Trim, 1-200 |
| `description` | Trim for emptiness, 1-10,000; preserve internal newlines |
| `note.body` | Trim, 1-10,000 |
| `password` | 1-128 on login; generated temp password is 16 characters |
| `q` | Trim, max 200; empty ignored |
| `page` | Integer, minimum 1 |
| `page_size` | Integer, 1-100 |
| enums | Exact, case-sensitive values |
| `assignee_id` | Positive integer and an existing agent |
| ids | Positive integers |

Unknown JSON body fields are rejected. `PATCH` with no supplied fields is
rejected.

## 11. Role matrix

| Endpoint | Agent | Customer | Anonymous |
| --- | --- | --- | --- |
| `POST /api/auth/login` | Yes | Yes | Yes |
| `POST /api/auth/logout` | Yes | Yes | Yes |
| `GET /api/auth/me` | Yes | Yes | 401 |
| `GET /api/tickets` | All | Own only | 401 |
| `POST /api/tickets` | Yes | 403 | 401 |
| `GET /api/tickets/{id}` | Any | Own only; else 404 | 401 |
| `PATCH /api/tickets/{id}` | Yes | 403 | 401 |
| `GET /api/tickets/{id}/notes` | Yes | 403 | 401 |
| `POST /api/tickets/{id}/notes` | Yes | 403 | 401 |
| `GET /api/tickets/{id}/history` | Yes | 403 | 401 |
| `GET /api/agents` | Yes | 403 | 401 |
| `GET /api/analytics` | Yes | 403 | 401 |
| `GET /api/health` | Yes | Yes | Yes |

## 12. Static application

- Unknown `/api/*` paths return the JSON `404 not_found` envelope.
- Non-API paths serve the built React `index.html` so client-side routes work on
  refresh.
- Built assets are served from the same origin. There is no separate frontend
  server in production.
