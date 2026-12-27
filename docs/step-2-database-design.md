# Step 2: PostgreSQL Database Design

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    ROLES ||--o{ USERS : "has"
    TEAMS ||--o{ USERS : "belongs to"
    USERS ||--o{ USERS : "manages (manager_id)"
    USERS ||--o| TEAMS : "leads (lead_id)"

    USERS ||--o{ TASKS : "creates"
    TASKS ||--o{ TASK_ASSIGNMENTS : "has"
    USERS ||--o{ TASK_ASSIGNMENTS : "assigned to"
    TASK_ASSIGNMENTS ||--o{ STATUS_UPDATES : "logs"
    TASK_ASSIGNMENTS ||--o{ DEADLINE_CHANGE_REQUESTS : "requests"

    USERS ||--o{ PROJECT_UPDATES : "submits"
    USERS ||--o{ CERTIFICATIONS : "earns"
    USERS ||--o{ TRAININGS : "attends"
    USERS ||--o{ BOOTCAMPS : "delivers"
    USERS ||--o{ POCS : "owns"
    USERS ||--o{ INITIATIVES : "owns"
    USERS ||--o{ APPRECIATIONS : "receives"
    USERS ||--o{ INTERVIEWS : "conducts"

    USERS ||--o{ NOTIFICATIONS : "receives"
    TASKS ||--o{ NOTIFICATIONS : "triggers"
    USERS ||--o{ AUDIT_LOG : "actors"
```

---

## 2. Schema Highlights
- **Tree Hierarchy (`users.manager_id`):** Self-referencing foreign key allows querying the full `VP -> Practice Head -> Leads -> Members` tree using a `WITH RECURSIVE` CTE.
- **Auth Flexibility (`users.entra_oid`):** Nullable `TEXT UNIQUE` so real Microsoft Entra ID users and local dummy accounts can coexist in the same table.
- **Computed Overdue (`v_task_assignments` view):** Overdue is never stored as a static column. It is computed dynamically as:
  `COALESCE(ta.effective_deadline, t.deadline) < CURRENT_DATE AND ta.status NOT IN ('Submitted', 'Completed')`.
- **Idempotent Notifications (`notifications.reminder_key`):** Unique key (e.g. `due_3d:assignment_12:2026-12-26`) prevents duplicate emails from scheduled jobs.
- **Verification on Activities:** All 8 activity tables (`project_updates`, `certifications`, `trainings`, `bootcamps`, `pocs`, `initiatives`, `appreciations`, `interviews`) include `verification_status` (`Pending`, `Verified`, `Returned`), `verified_by`, and `verified_at`.
- **Ratings Excluded:** No rating tables or columns are included (on hold per Step 0).

---

## 3. Files Delivered
- **Migration:** [001_initial_schema.sql](../db/migrations/001_initial_schema.sql)
- **Sample Seed Data:** [001_sample_data.sql](../db/seeds/001_sample_data.sql) (1 VP, 1 Practice Head, 4 teams with 1 Lead + 5 members each, 1 Admin, plus sample tasks and activities)
