# Product Spec

## 1. Summary

Build a small customer support ticket tracker with two roles. Agents manage all
tickets, notes, history, and analytics. Customers have a read-only view of their
own tickets. The app must be startable with one Docker Compose command and
demonstrate sound schema design, server-side authorization, working code, and
tests.

## 2. Source hierarchy and resolved conflicts

- The PDF asks for a GitHub repository link. `PROMPT.md` says do not create a
  remote or push. Build locally, leave submission to the user, and report the
  conflict.
- The PDF shows `Open -> In Progress -> Awaiting Customer -> Resolved -> Closed`
  as an arrow. Treat this as lifecycle order, not an exhaustive transition list.
  The transition table in section 6 is binding.
- The PDF lists "assigned agent" as a ticket field. `PROMPT.md` says assignee is
  optional. Assignee is optional and may be null.
- The PDF says "basic authentication." `PROMPT.md` fixes cookie-based session
  authentication. Use the cookie session in section 4.

## 3. Roles

| Action | Agent | Customer |
| --- | --- | --- |
| Log in, log out, read own session | Yes | Yes |
| List tickets | All tickets | Own tickets only |
| View a ticket | Any ticket | Own ticket only |
| Create a ticket | Yes | No |
| Update or assign a ticket | Yes | No |
| Read or write notes | Yes | No |
| Read change history | Yes | No |
| Read analytics | Yes | No |
| List agents for assignment | Yes | No |
| Delete tickets, users, notes, or history | No | No |

Enforcement:

- Missing or invalid session: `401 unauthenticated`.
- Authenticated customer on an agent-only endpoint: `403 forbidden`.
- Customer requests another customer's ticket: `404 not_found`. The response
  must not reveal that the ticket exists.
- Every rule is enforced by the API, independent of the UI.

## 4. Accounts and authentication

- Users have exactly one role: `agent` or `customer`.
- There is no self-registration, user management screen, password reset, or
  password-change flow.
- Email is trimmed and lowercased before storage and lookup. It is unique
  case-insensitively.
- Login takes email and password. A bad email or password returns `401
  invalid_credentials` with the same message for both cases.
- Passwords are hashed with Argon2id. Unknown emails run a dummy verification to
  reduce timing differences.
- A signed JWT is stored in an `HttpOnly`, `SameSite=Lax` cookie named
  `session`, with `Path=/` and `Secure=false` for localhost. Expiry is 7 days.
  Logout clears the cookie. There is no server-side revocation.
- The token contains `sub` (user id), `iat`, and `exp`. The API loads the user
  from the database on each request and uses the database role.

### Customer creation

Customers are created only as a side effect of an agent creating a ticket:

- Match `customer_email` case-insensitively after trimming and lowercasing.
- If no user exists, require `customer_name`, create a customer account, and
  generate a temporary password.
- The temporary password is 16 cryptographically random URL-safe characters,
  hashed with Argon2id, and returned exactly once in the ticket-creation
  response. It is never stored in plaintext or returned again.
- The customer can sign in immediately with that password. Do not force a
  password change.
- If the email belongs to an existing customer, reuse that account. If a
  `customer_name` is supplied, ignore it; there is no customer rename.
- If the email belongs to an agent, reject with `409 email_is_agent` and create
  nothing.

## 5. Ticket rules

| Field | Rule |
| --- | --- |
| `title` | Required, trimmed, 1-200 characters |
| `description` | Required, trimmed, 1-10,000 characters, plain text |
| `customer_id` | Required user with role `customer` |
| `assignee_id` | Optional user with role `agent`; null means unassigned |
| `created_by_id` | Required user with role `agent` |
| `priority` | `Low`, `Medium`, `High`, `Urgent` |
| `status` | `Open`, `In Progress`, `Awaiting Customer`, `Resolved`, `Closed` |
| `category` | `Billing`, `Technical`, `Account`, `General` |
| `created_at` | Set once in UTC |
| `updated_at` | Set on creation and on any actual ticket field change |

- New tickets are always `Open`. Create requests do not accept a status.
- Assignee may be set at creation or later, changed to another agent, or cleared
  with `null`.
- Agents may edit title, description, priority, category, and assignee at any
  status, including `Resolved` and `Closed`.
- Status changes are allowed only by the matrix in section 6. `Closed` is
  terminal for status only.
- Adding a note does not change `updated_at`.
- There is no ticket deletion.

## 6. Status transitions

| From | Allowed next |
| --- | --- |
| `Open` | `In Progress` |
| `In Progress` | `Awaiting Customer`, `Resolved` |
| `Awaiting Customer` | `In Progress`, `Resolved` |
| `Resolved` | `Closed`, `In Progress` |
| `Closed` | None |

- A request that sets the current status again is a no-op, not an error, and
  writes no history.
- Any other transition returns `409 invalid_transition`.
- A rejected update rolls back the whole request, including other fields sent in
  the same PATCH.
- The UI offers only the current status and the allowed next states.

## 7. Change history

- Track exactly four fields: `status`, `priority`, `category`, and `assignee`.
- Write one row per field that actually changes, in the same transaction as the
  ticket update.
- Store human-readable values: enum labels for the first three, agent names for
  assignee, and null for unassigned.
- Record the acting agent in `changed_by_id` and the UTC time in `changed_at`.
- Do not record title or description changes, or no-op changes.
- History is append-only. There are no update or delete endpoints, and database
  triggers abort `UPDATE` and `DELETE` on the history table.

## 8. Notes

- Agents only. Customers never receive notes.
- Notes are plain text, trimmed, 1-10,000 characters.
- Each note records its author and UTC creation time.
- Notes are append-only: no edit or delete.
- Lists are oldest first.

## 9. Listing, search, filters, and pagination

`GET /api/tickets` accepts:

- `q`: case-insensitive substring over ticket title, customer name, or customer
  email. Trim it, ignore an empty value, cap at 200 characters, and escape SQL
  `LIKE` wildcards.
- `status`, `priority`, `category`: exact enum values.
- `assignee`: an agent id or the literal `unassigned`.
- `page`: default 1, minimum 1.
- `page_size`: default 10, minimum 1, maximum 100.

- Agents see all tickets. Customers see only tickets where `customer_id` is
  their own. Filters never widen that scope.
- Filters combine with AND. `q` matches any of its three fields with OR.
- Sort by `created_at DESC, id DESC`.
- Return `total` before pagination. A page beyond the end returns an empty
  `items` array with the correct total.
- Filtering, counting, and pagination happen in database queries.

## 10. Analytics

- Agents only.
- Count every ticket by status and by category.
- Return every enum value, including zeros, in this order:
  - Status: `Open`, `In Progress`, `Awaiting Customer`, `Resolved`, `Closed`.
  - Category: `Billing`, `Technical`, `Account`, `General`.
- Include the total ticket count.

## 11. Demo data

`SEED_DEMO_DATA` defaults to `true`.

Accounts, all with password `Demo1234!`:

| Role | Name | Email |
| --- | --- | --- |
| Agent | Avery Agent | `agent1@example.com` |
| Agent | Blake Agent | `agent2@example.com` |
| Customer | Casey Customer | `customer1@example.com` |
| Customer | Drew Customer | `customer2@example.com` |
| Customer | Emery Customer | `customer3@example.com` |

Seed exactly:

- 30 tickets, 10 per customer.
- 6 tickets in each status.
- Priorities: 8 Low, 8 Medium, 7 High, 7 Urgent.
- Categories: 8 Billing, 8 Technical, 7 Account, 7 General.
- 4 unassigned tickets, spread across statuses.
- 6 notes across at least 4 tickets.
- History consistent with the allowed transition matrix, plus some priority,
  category, and assignee changes.

Seed rules:

- Use one transaction.
- If any user already exists, skip the entire seed. Running it again changes
  nothing.
- Use deterministic data and timestamps spread over roughly the previous 30
  days. `updated_at` must not be earlier than `created_at`.
- Demo credentials appear in the README and seed script only, never in the UI.
- If `SEED_DEMO_DATA=false`, create no users or tickets and log a warning. The
  app starts with an empty database and no bootstrap account.

## 12. Non-goals

No registration, password reset, password change, user management, customer
rename, ticket deletion, note editing or deletion, attachments, email
notifications, real-time updates, websockets, mentions, watchers, tags, SLAs, due
dates, exports, dark mode, localization, or mobile app.

## 13. Missing decisions

If a detail is not specified, choose the simplest option consistent with this
spec and record it in the final report. Do not invent a feature.
