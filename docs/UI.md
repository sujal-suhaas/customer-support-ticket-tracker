# UI Spec

## 1. Global shell

- App name: `Ticket Tracker`. It appears only in the header and the browser tab.
  No logo.
- Browser tab title: `Ticket Tracker`.
- Header: app name; `Tickets` link; `Analytics` link for agents only; current
  user name; `Sign out` button. No welcome text, marketing, breadcrumbs, or
  footer.
- Stack: React, TypeScript, Vite, react-router, TanStack Query, Tailwind. Use
  native form elements. No UI component, chart, icon, or form library.
- All displayed dates use the browser's local time via `Intl.DateTimeFormat`.
  The API supplies UTC.
- Loading, empty, and error states are one short line.
- Label every input. Do not use placeholder text that repeats the label. Do not
  add helper text that restates a heading, label, or button.
- Show field errors directly under the field, one line each. Show one short form
  error line for a request failure.
- Create one `StatusBadge` component and one `PriorityBadge` component. Badges
  always contain text; colour is never the only signal.
- If a value has an edit control, do not show the same value as a badge beside
  it.
- Accessibility: programmatic labels, visible focus, `aria-live` for success and
  error lines, real table headers, and sufficient contrast.

## 2. Routes and auth

| Route | Access | Content |
| --- | --- | --- |
| `/login` | Public | Sign-in form; authenticated users redirect to `/tickets` |
| `/tickets` | Both | Ticket dashboard |
| `/tickets/new` | Agent | Create form; customers redirect to `/tickets` |
| `/tickets/:id` | Both | Ticket detail; customers may open only their own |
| `/analytics` | Agent | Counts; customers redirect to `/tickets` |
| `*` | Both | Redirect to `/tickets` when authenticated, else `/login` |

On app load, call `GET /api/auth/me`. Show one `Loading…` line while it resolves.
On `401`, redirect to `/login`. Route guards are convenience only; the API still
enforces roles.

## 3. Login

- Header with the app name.
- Fields: `Email`, `Password`.
- Button: `Sign in`.
- Error: `Invalid email or password.` one line.
- Do not show demo credentials, registration, or password reset.
- On success, go to `/tickets`.

## 4. Tickets dashboard

### Filters

Agents see:

- `Search` text input.
- `Status`, `Priority`, `Category`, and `Assignee` selects.
- Select defaults are `All`. Assignee also offers `Unassigned` and each agent.

Customers see only the `Status` select. They get no search, priority, category,
or assignee control.

URL state:

- Keys: `q`, `status`, `priority`, `category`, `assignee`, `page`.
- Omit defaults from the URL. Changing any filter resets `page` to 1.
- Debounce search by 300 ms.
- Refresh, back, and forward must restore the same view.
- The API is still queried with the role scope; customers cannot widen it.

### Table

Agent columns: `Title` (link), `Customer`, `Assignee`, `Priority`, `Status`,
`Category`, `Updated`.

Customer columns: `Title` (link), `Assignee`, `Priority`, `Status`, `Category`,
`Updated`.

- `Priority` and `Status` use their badge components.
- `Assignee` shows the agent name or `Unassigned`.
- Dates are local.
- `New ticket` link appears for agents only.

### Pagination

- Server-side, page size 10. No page-size selector.
- `Previous` and `Next` buttons plus `Page {n} of {m}`.
- Disable at the bounds. Hide pagination when `total` is 0.

### States

- Loading: `Loading tickets…`
- Empty: `No tickets.`
- Error: `Could not load tickets.`

### Responsive

- At all widths: `Title`, `Status`, `Priority`, `Updated`.
- Below `md`: hide `Customer` and `Assignee`.
- Below `lg`: hide `Category`.
- Wrap the table in a horizontal-scroll container as a fallback.
- Stack filter controls in one column on narrow screens.

## 5. New ticket

Agent only.

Fields, in order:

1. `Title`
2. `Description`
3. `Customer name`
4. `Customer email`
5. `Priority`
6. `Category`
7. `Assignee` (optional; `Unassigned` by default)

Do not show a status field. New tickets are `Open`.

Buttons: `Create ticket` and `Cancel`. Cancel returns to `/tickets`.

Behavior:

- `Customer name` is always shown. The server requires it only for a new email
  and ignores it for an existing customer.
- On success with an existing customer: go to `/tickets/{id}`.
- On success with a new customer: stay on the page and show an inline panel:
  - Heading: `New customer account`
  - Customer email
  - Label `Temporary password` and the password in a `<code>` element
  - `Copy` button; after copying, `Copied.`
  - `Shown once.`
  - `View ticket` link
- Do not use a modal or a toast.
- On failure, show field errors and `Could not create ticket.`

## 6. Ticket detail

### Agent view

Use one edit form with:

- `Title`
- `Description`
- `Priority`
- `Category`
- `Assignee`
- `Status`
- `Save changes`

Rules:

- Status options are the current status plus only the allowed next statuses.
- Do not show a separate status or priority badge on this screen; the controls
  show the values.
- Read-only metadata: `Customer` (name and email), `Created`, `Updated`.
- Success: `Saved.` one line.
- Error: `Could not save changes.` one line.

Below the form:

- `Notes`: list oldest first with author, local time, and body. Empty: `No
  notes.` Label `Note`, button `Add note`. Loading: `Loading notes…`; error:
  `Could not load notes.`; add error: `Could not add note.`
- `History`: list oldest first. Each row reads like `Status: Open -> In
  Progress`, plus the actor and local time. Empty: `No changes.` Loading:
  `Loading history…`; error: `Could not load history.`

### Customer view

Read-only:

- Title
- Description
- `StatusBadge`
- `PriorityBadge`
- Category
- Assignee name or `Unassigned`
- Created
- Updated

No edit controls, notes, history, or analytics. A missing or foreign ticket shows
`Ticket not found.` Loading: `Loading ticket…`; error: `Could not load ticket.`

## 7. Analytics

Agent only.

- Heading: `Analytics`.
- `Total` line with the count.
- Section `By status`: one row per status in lifecycle order.
- Section `By category`: one row per category in enum order.
- Each row: label, count, and a simple CSS bar whose width is `count / total`.
- No chart library.
- If `total` is 0, show `No tickets.` and no rows.
- Loading: `Loading analytics…`; error: `Could not load analytics.`

## 8. Badge components

`StatusBadge` tones:

| Status | Tone |
| --- | --- |
| Open | slate |
| In Progress | blue |
| Awaiting Customer | amber |
| Resolved | green |
| Closed | zinc |

`PriorityBadge` tones:

| Priority | Tone |
| --- | --- |
| Low | slate |
| Medium | blue |
| High | amber |
| Urgent | red |

Use Tailwind classes that keep text legible. Always show the label text.

## 9. Copy inventory

Use these strings. Do not add decorative copy.

| Area | Strings |
| --- | --- |
| Header | `Tickets`, `Analytics`, `Sign out` |
| Login | `Email`, `Password`, `Sign in`, `Invalid email or password.` |
| Dashboard | `New ticket`, `Search`, `Status`, `Priority`, `Category`, `Assignee`, `All`, `Unassigned`, `Previous`, `Next`, `Page {n} of {m}`, `Loading tickets…`, `No tickets.`, `Could not load tickets.` |
| Create | `Title`, `Description`, `Customer name`, `Customer email`, `Priority`, `Category`, `Assignee`, `Create ticket`, `Cancel`, `New customer account`, `Temporary password`, `Copy`, `Copied.`, `Shown once.`, `View ticket`, `Could not create ticket.` |
| Detail | `Save changes`, `Saved.`, `Customer`, `Created`, `Updated`, `Loading notes…`, `Loading history…`, `Notes`, `Note`, `Add note`, `No notes.`, `History`, `No changes.`, `Ticket not found.`, `Loading ticket…`, `Could not load ticket.`, `Could not save changes.`, `Could not load notes.`, `Could not add note.`, `Could not load history.` |
| Analytics | `Analytics`, `Total`, `By status`, `By category`, `Loading analytics…`, `Could not load analytics.` |
| Auth shell | `Loading…`, `Something went wrong.` |

Do not add subtitles, intro paragraphs, helper sentences, welcome messages,
marketing copy, breadcrumbs, or footers.

## 10. Responsive and accessibility

- Usable at 375 px width. No page-level horizontal scroll.
- Header wraps without hiding `Sign out`.
- Filters stack; forms are single-column on narrow screens.
- Table column hiding follows the rules above; horizontal scroll is a fallback.
- Buttons have a minimum 44 px touch target.
- Every form control has a real `<label>`.
- Errors and success messages use an `aria-live` region.
- Tables use `<thead>` and `<th>`; links are real links.
- Focus is visible and tab order follows the visual order.

## 11. Explicit non-goals

No dark mode, animations, icons, illustrations, onboarding, tooltips, modals,
toasts, skeleton loaders, charts, drag-and-drop, bulk actions, exports, or
keyboard shortcuts.

