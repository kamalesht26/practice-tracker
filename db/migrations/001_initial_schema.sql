-- Migration 001: Initial Practice Tracker PostgreSQL Schema
-- Ratings are intentionally excluded (on hold per Step 0).

BEGIN;

-- 1. Roles
CREATE TABLE roles (
    id          SERIAL PRIMARY KEY,
    name        TEXT UNIQUE NOT NULL,
    rank_order  INT NOT NULL
);

-- 2. Teams
CREATE TABLE teams (
    id          SERIAL PRIMARY KEY,
    name        TEXT UNIQUE NOT NULL,
    lead_id     INT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Users (tree hierarchy via manager_id)
CREATE TABLE users (
    id                SERIAL PRIMARY KEY,
    entra_oid         TEXT UNIQUE,              -- NULL allowed for dummy/dev accounts
    email             TEXT UNIQUE NOT NULL,
    full_name         TEXT NOT NULL,
    role_id           INT NOT NULL REFERENCES roles(id),
    team_id           INT REFERENCES teams(id),
    manager_id        INT REFERENCES users(id),
    can_assign_review BOOLEAN NOT NULL DEFAULT FALSE, -- Lead delegation for Senior Consultants
    notify_channel    TEXT NOT NULL DEFAULT 'email' CHECK (notify_channel IN ('email', 'teams', 'both')),
    is_active         BOOLEAN NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_no_self_manager CHECK (manager_id IS NULL OR manager_id <> id)
);

ALTER TABLE teams
    ADD CONSTRAINT fk_teams_lead FOREIGN KEY (lead_id) REFERENCES users(id);

-- 4. Tasks & Assignments
CREATE TABLE tasks (
    id                SERIAL PRIMARY KEY,
    title             TEXT NOT NULL,
    task_type         TEXT NOT NULL,
    description       TEXT,
    priority          TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high')),
    required_evidence TEXT,
    deadline          DATE NOT NULL,
    team_id           INT REFERENCES teams(id),
    created_by        INT NOT NULL REFERENCES users(id),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE task_assignments (
    id                 SERIAL PRIMARY KEY,
    task_id            INT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    assignee_id        INT NOT NULL REFERENCES users(id),
    status             TEXT NOT NULL DEFAULT 'Assigned'
                       CHECK (status IN ('Assigned', 'Acknowledged', 'In Progress', 'Submitted', 'Completed', 'Returned')),
    effective_deadline DATE,                    -- NULL means use tasks.deadline; updated only on approved extension
    evidence_url       TEXT,
    acknowledged_at    TIMESTAMPTZ,
    submitted_at       TIMESTAMPTZ,
    completed_at       TIMESTAMPTZ,
    reviewed_by        INT REFERENCES users(id),
    review_comment     TEXT,
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (task_id, assignee_id)
);

CREATE TABLE status_updates (
    id                 BIGSERIAL PRIMARY KEY,
    assignment_id      INT NOT NULL REFERENCES task_assignments(id) ON DELETE CASCADE,
    author_id          INT NOT NULL REFERENCES users(id),
    old_status         TEXT,
    new_status         TEXT NOT NULL,
    note               TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE deadline_change_requests (
    id                 SERIAL PRIMARY KEY,
    assignment_id      INT NOT NULL REFERENCES task_assignments(id) ON DELETE CASCADE,
    requested_by       INT NOT NULL REFERENCES users(id),
    current_deadline   DATE NOT NULL,
    requested_deadline DATE NOT NULL,
    reason             TEXT NOT NULL,
    status             TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Approved', 'Rejected')),
    reviewed_by        INT REFERENCES users(id),
    review_comment     TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at        TIMESTAMPTZ
);

-- 5. Activity Trackers (Phase 2, schema included now)
CREATE TABLE project_updates (
    id                  SERIAL PRIMARY KEY,
    user_id             INT NOT NULL REFERENCES users(id),
    project_name        TEXT NOT NULL,
    week_ending         DATE NOT NULL,
    achievements        TEXT NOT NULL,
    risks               TEXT,
    next_steps          TEXT,
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE certifications (
    id                  SERIAL PRIMARY KEY,
    user_id             INT NOT NULL REFERENCES users(id),
    name                TEXT NOT NULL,
    provider            TEXT NOT NULL,
    planned_date        DATE,
    completed_date      DATE,
    expiry_date         DATE,
    status              TEXT NOT NULL DEFAULT 'Planned' CHECK (status IN ('Planned', 'In Progress', 'Completed', 'Expired')),
    proof_url           TEXT,
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE trainings (
    id                  SERIAL PRIMARY KEY,
    user_id             INT NOT NULL REFERENCES users(id),
    title               TEXT NOT NULL,
    provider            TEXT,
    status              TEXT NOT NULL DEFAULT 'Nominated' CHECK (status IN ('Nominated', 'Attended', 'Completed')),
    completed_date      DATE,
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE bootcamps (
    id                  SERIAL PRIMARY KEY,
    user_id             INT NOT NULL REFERENCES users(id),
    topic               TEXT NOT NULL,
    audience            TEXT NOT NULL,
    delivery_role       TEXT NOT NULL,
    hours               NUMERIC(5,2) NOT NULL CHECK (hours > 0),
    delivered_date      DATE NOT NULL,
    feedback_summary    TEXT,
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE pocs (
    id                  SERIAL PRIMARY KEY,
    owner_id            INT NOT NULL REFERENCES users(id),
    title               TEXT NOT NULL,
    description         TEXT,
    milestones          TEXT,
    status              TEXT NOT NULL DEFAULT 'Proposed' CHECK (status IN ('Proposed', 'In Progress', 'Completed', 'Paused')),
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE initiatives (
    id                  SERIAL PRIMARY KEY,
    owner_id            INT NOT NULL REFERENCES users(id),
    title               TEXT NOT NULL,
    description         TEXT,
    milestones          TEXT,
    status              TEXT NOT NULL DEFAULT 'Proposed' CHECK (status IN ('Proposed', 'In Progress', 'Completed', 'Paused')),
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE appreciations (
    id                  SERIAL PRIMARY KEY,
    user_id             INT NOT NULL REFERENCES users(id),
    from_whom           TEXT NOT NULL,
    received_date       DATE NOT NULL,
    summary             TEXT NOT NULL,
    proof_url           TEXT,
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE interviews (
    id                  SERIAL PRIMARY KEY,
    user_id             INT NOT NULL REFERENCES users(id),
    interview_date      DATE NOT NULL,
    role_interviewed    TEXT NOT NULL,
    outcome             TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Returned')),
    verified_by         INT REFERENCES users(id),
    verified_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Notifications & Audit Log
CREATE TABLE notifications (
    id            BIGSERIAL PRIMARY KEY,
    user_id       INT NOT NULL REFERENCES users(id),
    task_id       INT REFERENCES tasks(id) ON DELETE SET NULL,
    reminder_key  TEXT UNIQUE NOT NULL,
    channel       TEXT NOT NULL DEFAULT 'email' CHECK (channel IN ('email', 'teams')),
    subject       TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'Sent' CHECK (status IN ('Sent', 'Failed')),
    sent_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE audit_log (
    id          BIGSERIAL PRIMARY KEY,
    actor_id    INT REFERENCES users(id),
    entity_type TEXT NOT NULL,
    entity_id   INT NOT NULL,
    action      TEXT NOT NULL,
    old_value   JSONB,
    new_value   JSONB,
    reason      TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Dynamic Overdue View (never stored manually)
CREATE VIEW v_task_assignments AS
SELECT
    ta.id AS assignment_id,
    ta.task_id,
    t.title,
    t.task_type,
    t.priority,
    COALESCE(ta.effective_deadline, t.deadline) AS deadline,
    ta.assignee_id,
    ta.status,
    ta.submitted_at,
    ta.completed_at,
    (
        COALESCE(ta.effective_deadline, t.deadline) < CURRENT_DATE
        AND ta.status NOT IN ('Submitted', 'Completed')
    ) AS is_overdue,
    (
        COALESCE(ta.effective_deadline, t.deadline) >= CURRENT_DATE
        AND COALESCE(ta.effective_deadline, t.deadline) <= CURRENT_DATE + INTERVAL '3 days'
        AND ta.status NOT IN ('Submitted', 'Completed')
    ) AS is_due_soon
FROM task_assignments ta
JOIN tasks t ON t.id = ta.task_id;

-- 8. Indexes
CREATE INDEX idx_users_manager ON users(manager_id);
CREATE INDEX idx_users_team ON users(team_id);
CREATE INDEX idx_assignments_assignee_status ON task_assignments(assignee_id, status);
CREATE INDEX idx_tasks_deadline ON tasks(deadline);
CREATE INDEX idx_status_updates_assignment ON status_updates(assignment_id);
CREATE INDEX idx_audit_entity ON audit_log(entity_type, entity_id);

COMMIT;
