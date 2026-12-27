# Step 1: Requirements and Role Permission Matrix

## 1. Scope & Phasing
Aligned with [playbook.md](../playbook.md):
- **Phase 1 (First Release — Prompts 1 to 5):** Authentication (Microsoft Entra ID + dev dummy accounts), org hierarchy tree map, role-based access control (RBAC), task & deadline management, and automated Outlook email reminders/escalations via Microsoft Graph.
- **Phase 2 (Follow-up — Prompts 6, 8 to 11):** Activity trackers (project updates, certifications, trainings, bootcamps, POCs, initiatives, appreciations, interviews), role-based dashboards with Excel export, bulk Excel onboarding, and Microsoft Teams reminders.
- **On Hold (Prompt 7):** Performance ratings and rating dashboards are excluded until explicitly requested.

---

## 2. Roles
1. **Practice VP** — Top-level executive overseeing the entire Data & AI practice.
2. **Practice Head** — Oversees all technology teams and leads under the VP.
3. **Practice Lead** — Manages a specific technology team (e.g., Databricks, Snowflake, ADF, AI) of ~5 members.
4. **Senior Consultant** — Team member who can optionally receive delegated permission from their Lead to assign and review tasks.
5. **Consultant** — Team member who views and updates their own tasks and activities.
6. **Associate** — Entry-level team member with the same data scope as Consultant.
7. **Admin** — System administrator managing users, teams, roles, and master lists (task types, priorities, reminder timings).

---

## 3. Role Permission Matrix

| Capability | VP | Practice Head | Practice Lead | Senior Consultant | Consultant / Associate | Admin |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| View full org tree map | Yes | Yes | Own team + self | Own node only | Own node only | Yes (structure) |
| View progress roll-ups & compare teams | Yes | Yes | Own team only | No | No | No |
| View all tasks & activity details | Yes | Yes | Own team only | Own (+ team if delegated) | Own only | No |
| Create & assign tasks with deadlines | Yes (any) | Yes (any) | Own team | Own team **only if delegated** | No | No |
| Acknowledge, add notes, upload evidence, submit task | Yes (own) | Yes (own) | Yes (own) | Yes (own) | Yes (own) | No |
| Approve / return submitted tasks | Yes (any) | Yes (any) | Own team | Own team **only if delegated** | No | No |
| Approve deadline change requests | Yes (any) | Yes (any) | Own team | No | No | No |
| Submit activity entries (certs, POCs, etc.) | Yes | Yes | Yes | Yes | Yes | No |
| Verify/approve team activity entries | Yes | Yes | Own team | No | No | No |
| Export dashboards to Excel (Phase 2) | Yes | Yes | Own team | Own data | Own data | No |
| Manage users, teams, CSV/Excel import, master lists | No | No | No | No | No | Yes |
| Configure reminder schedules (Phase 1) | No | No | No | No | No | Yes |

> **Note:** Permissions are enforced on every backend API endpoint, not just in the UI.

---

## 4. User Stories & Acceptance Criteria

### Phase 1: Foundation, Hierarchy, Tasks & Reminders

#### US-1.1: Single Sign-On & Role Resolution (`Phase 1`)
- **As a** user, **I want to** sign in with my Microsoft 365 account (or a dev dummy account in non-production), **so that** I see only the screens and data my role allows.
- **Acceptance Criteria:**
  - Unauthenticated requests to any protected API return `401 Unauthorized`.
  - Authenticated users are matched to their `users` record by Entra ID OID/email.
  - A Consultant requesting another member's or team's data via API receives `403 Forbidden`.

#### US-1.2: Admin User, Team & Master List Management (`Phase 1`)
- **As an** Admin, **I want to** create/deactivate users, assign reporting lines (`manager_id`), manage teams, and import users via CSV, **so that** the org hierarchy stays accurate.
- **Acceptance Criteria:**
  - Admin can CRUD users, teams, and master lists (task types, priorities).
  - CSV upload validates required columns, email uniqueness, and valid manager/team references before saving, reporting row-by-row errors.
  - Circular reporting lines (e.g., A manages B and B manages A) are rejected.

#### US-1.3: Interactive Org Tree Map & Progress Roll-Up (`Phase 1`)
- **As a** VP, Practice Head, or Lead, **I want to** view an interactive org tree map with open/overdue counts and on-time completion roll-ups, **so that** I can spot bottlenecks at a glance.
- **Acceptance Criteria:**
  - Tree renders `VP > Practice Head > Leads > Team Members` with expand/collapse, search, zoom, and an indented list view on mobile.
  - Nodes display green, amber (due within 3 days), and red (overdue) markers plus text labels.
  - Overdue is calculated dynamically from `deadline < today` for non-submitted/non-completed tasks.
  - Lead and Head nodes display approved completions and on-time % (`approved on-time / (approved + open overdue)`), showing `-` when denominator is 0.
  - Clicking a node opens that person's or team's tasks (subject to RBAC).

#### US-1.4: Task Creation & Assignment (`Phase 1`)
- **As a** Lead (or delegated Senior Consultant), **I want to** create a task with title, type, description, deadline, priority, and required evidence and assign it to individuals or my whole team, **so that** expectations are clear.
- **Acceptance Criteria:**
  - Assigning to a team creates individual `task_assignments` for each active member so each tracks their own status.
  - Assignees immediately see the task under "My tasks" and receive an assignment email with a direct link.

#### US-1.5: Task Execution & Review Workflow (`Phase 1`)
- **As a** member, **I want to** acknowledge a task, add progress notes, attach evidence, and submit it; **and as a** Lead, **I want to** approve or return it with comments, **so that** work is tracked without manual chasing.
- **Acceptance Criteria:**
  - Valid status transitions: `Assigned -> Acknowledged -> In Progress -> Submitted -> Completed` or `Submitted -> Returned -> In Progress`.
  - Every status change is recorded in `audit_log` with actor and timestamp.
  - On submission, the Lead receives an email notification. Returning a task requires a comment.

#### US-1.6: Deadline Change Control (`Phase 1`)
- **As a** member, **I want to** request a deadline extension with a reason, **so that** approved changes are documented.
- **Acceptance Criteria:**
  - A deadline cannot be edited directly by an assignee; submitting a request requires a non-empty reason.
  - The Lead approves or rejects the request; approved changes update the deadline and log old/new values and reason in `audit_log`.

#### US-1.7: Automated Email Reminders & Escalations (`Phase 1`)
- **As a** practice member or Lead, **I want** automated Outlook emails sent via Microsoft Graph from a shared mailbox, **so that** deadlines are not missed.
- **Acceptance Criteria:**
  - Reminders fire at configurable offsets: 3 days before, 1 day before, and on the due date.
  - Overdue tasks send an assignee reminder and appear in the Lead's daily digest.
  - Tasks overdue by 3+ days appear in the Practice Head's weekly summary.
  - Reminders stop when status becomes `Submitted` or `Completed`, and resume if `Returned`.
  - Duplicate reminders are prevented via a unique notification key per rule/task/user/date.

---

### Phase 2: Activity Trackers, Dashboards, Bulk Onboarding & Teams

#### US-2.1: Activity Trackers & Lead Verification (`Phase 2`)
- **As a** member, **I want to** log weekly project updates, certifications, trainings, bootcamps delivered, POCs, internal initiatives, appreciations, and interviews, **so that** all practice contributions are captured in one place.
- **Acceptance Criteria:**
  - Each activity type captures its specific fields (e.g., certification expiry date & proof; bootcamp hours & feedback).
  - Member entries show as `Pending` until approved by the Lead, after which they are marked `Verified`.
  - Certifications trigger an expiry reminder before expiration.

#### US-2.2: Role-Based Dashboards & Excel Export (`Phase 2`)
- **As a** Member, Lead, Head, or VP, **I want** role-tailored dashboards with filters (team, period, type) and Excel export, **so that** I can review progress and share reports.
- **Acceptance Criteria:**
  - Member sees own tasks, deadlines, certifications, and activity history.
  - Lead sees team task breakdown, overdue items, and pending approvals.
  - Head/VP see cross-team comparisons, certification counts, POC/initiative progress, and on-time completion rates.
  - No rating scores or rating widgets are included.

#### US-2.3: Bulk Historical Data Import (`Phase 2`)
- **As an** Admin, **I want** Excel templates for users, teams, reporting lines, and existing certifications with row-by-row validation, **so that** we can onboard existing records cleanly for a pilot.
- **Acceptance Criteria:**
  - Upload previews all validation errors row by row and commits nothing until all rows pass.

#### US-2.4: Microsoft Teams Reminders (`Phase 2`)
- **As a** user, **I want to** receive assignment, due-date, and overdue reminders in Microsoft Teams (with preference for Email, Teams, or Both, defaulting to Email), **so that** I get alerts where I work.
- **Acceptance Criteria:**
  - User notification preference defaults to `Email` and can be toggled to `Teams` or `Both`.
  - Teams messages include a direct link to the task.
