-- Seed 001: Sample data for 1 VP, 1 Practice Head, 4 Teams (1 Lead + 5 members each), and 1 Admin

BEGIN;

-- 1. Roles
INSERT INTO roles (name, rank_order) VALUES
    ('vp', 1),
    ('practice_head', 2),
    ('lead', 3),
    ('senior_consultant', 4),
    ('consultant', 5),
    ('associate', 6),
    ('admin', 99)
ON CONFLICT (name) DO NOTHING;

-- 2. Teams
INSERT INTO teams (name) VALUES
    ('Databricks'),
    ('Snowflake'),
    ('ADF'),
    ('Fabric')
ON CONFLICT (name) DO NOTHING;

-- 3. Leadership & Admin
INSERT INTO users (email, full_name, role_id) VALUES
    ('vp@practice.local', 'Balaji', (SELECT id FROM roles WHERE name = 'vp')),
    ('admin@practice.local', 'System Admin', (SELECT id FROM roles WHERE name = 'admin'))
ON CONFLICT (email) DO NOTHING;

INSERT INTO users (email, full_name, role_id, manager_id) VALUES
    ('head@practice.local', 'Sam',
        (SELECT id FROM roles WHERE name = 'practice_head'),
        (SELECT id FROM users WHERE email = 'vp@practice.local'))
ON CONFLICT (email) DO NOTHING;

-- 4. Four Practice Leads
INSERT INTO users (email, full_name, role_id, team_id, manager_id) VALUES
    ('lead.databricks@practice.local', 'Kamalesh', (SELECT id FROM roles WHERE name = 'lead'), (SELECT id FROM teams WHERE name = 'Databricks'), (SELECT id FROM users WHERE email = 'head@practice.local')),
    ('lead.snowflake@practice.local',  'Lokesh',   (SELECT id FROM roles WHERE name = 'lead'), (SELECT id FROM teams WHERE name = 'Snowflake'),  (SELECT id FROM users WHERE email = 'head@practice.local')),
    ('lead.adf@practice.local',        'Dinesh',   (SELECT id FROM roles WHERE name = 'lead'), (SELECT id FROM teams WHERE name = 'ADF'),        (SELECT id FROM users WHERE email = 'head@practice.local')),
    ('lead.fabric@practice.local',     'Bharani',  (SELECT id FROM roles WHERE name = 'lead'), (SELECT id FROM teams WHERE name = 'Fabric'),     (SELECT id FROM users WHERE email = 'head@practice.local'))
ON CONFLICT (email) DO NOTHING;

UPDATE teams SET lead_id = (SELECT id FROM users WHERE email = 'lead.databricks@practice.local') WHERE name = 'Databricks';
UPDATE teams SET lead_id = (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local')  WHERE name = 'Snowflake';
UPDATE teams SET lead_id = (SELECT id FROM users WHERE email = 'lead.adf@practice.local')        WHERE name = 'ADF';
UPDATE teams SET lead_id = (SELECT id FROM users WHERE email = 'lead.fabric@practice.local')     WHERE name = 'Fabric';

-- 5. Team Members (5 per team: 1 Senior Consultant, 2 Consultants, 2 Associates)
-- Databricks
INSERT INTO users (email, full_name, role_id, team_id, manager_id, can_assign_review) VALUES
    ('db.sc1@practice.local', 'Abishek',       (SELECT id FROM roles WHERE name = 'senior_consultant'), (SELECT id FROM teams WHERE name = 'Databricks'), (SELECT id FROM users WHERE email = 'lead.databricks@practice.local'), TRUE),
    ('db.c1@practice.local',  'Alima',         (SELECT id FROM roles WHERE name = 'consultant'),        (SELECT id FROM teams WHERE name = 'Databricks'), (SELECT id FROM users WHERE email = 'lead.databricks@practice.local'), FALSE),
    ('db.c2@practice.local',  'Dharmender',    (SELECT id FROM roles WHERE name = 'consultant'),        (SELECT id FROM teams WHERE name = 'Databricks'), (SELECT id FROM users WHERE email = 'lead.databricks@practice.local'), FALSE),
    ('db.a1@practice.local',  'Bharath',       (SELECT id FROM roles WHERE name = 'associate'),         (SELECT id FROM teams WHERE name = 'Databricks'), (SELECT id FROM users WHERE email = 'lead.databricks@practice.local'), FALSE),
    ('db.a2@practice.local',  'Jamal',         (SELECT id FROM roles WHERE name = 'associate'),         (SELECT id FROM teams WHERE name = 'Databricks'), (SELECT id FROM users WHERE email = 'lead.databricks@practice.local'), FALSE),
-- Snowflake
    ('sf.sc1@practice.local', 'Divya Menon',   (SELECT id FROM roles WHERE name = 'senior_consultant'), (SELECT id FROM teams WHERE name = 'Snowflake'),  (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local'), FALSE),
    ('sf.c1@practice.local',  'Rahul Sharma',  (SELECT id FROM roles WHERE name = 'consultant'),        (SELECT id FROM teams WHERE name = 'Snowflake'),  (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local'), FALSE),
    ('sf.c2@practice.local',  'Pooja Patel',   (SELECT id FROM roles WHERE name = 'consultant'),        (SELECT id FROM teams WHERE name = 'Snowflake'),  (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local'), FALSE),
    ('sf.a1@practice.local',  'Nikhil Jain',   (SELECT id FROM roles WHERE name = 'associate'),         (SELECT id FROM teams WHERE name = 'Snowflake'),  (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local'), FALSE),
    ('sf.a2@practice.local',  'Tanvi Deshmukh',(SELECT id FROM roles WHERE name = 'associate'),         (SELECT id FROM teams WHERE name = 'Snowflake'),  (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local'), FALSE),
-- ADF
    ('adf.sc1@practice.local','Suresh Babu',   (SELECT id FROM roles WHERE name = 'senior_consultant'), (SELECT id FROM teams WHERE name = 'ADF'),        (SELECT id FROM users WHERE email = 'lead.adf@practice.local'), FALSE),
    ('adf.c1@practice.local', 'Kavya Reddy',   (SELECT id FROM roles WHERE name = 'consultant'),        (SELECT id FROM teams WHERE name = 'ADF'),        (SELECT id FROM users WHERE email = 'lead.adf@practice.local'), FALSE),
    ('adf.c2@practice.local', 'Manish Tiwari', (SELECT id FROM roles WHERE name = 'consultant'),        (SELECT id FROM teams WHERE name = 'ADF'),        (SELECT id FROM users WHERE email = 'lead.adf@practice.local'), FALSE),
    ('adf.a1@practice.local', 'Ritu Kapoor',   (SELECT id FROM roles WHERE name = 'associate'),         (SELECT id FROM teams WHERE name = 'ADF'),        (SELECT id FROM users WHERE email = 'lead.adf@practice.local'), FALSE),
    ('adf.a2@practice.local', 'Aditya Bose',   (SELECT id FROM roles WHERE name = 'associate'),         (SELECT id FROM teams WHERE name = 'ADF'),        (SELECT id FROM users WHERE email = 'lead.adf@practice.local'), FALSE),
-- Fabric
    ('fabric.sc1@practice.local', 'Ishaan Malhotra',(SELECT id FROM roles WHERE name = 'senior_consultant'),(SELECT id FROM teams WHERE name = 'Fabric'),     (SELECT id FROM users WHERE email = 'lead.fabric@practice.local'), TRUE),
    ('fabric.c1@practice.local',  'Shreya Kulkarni',(SELECT id FROM roles WHERE name = 'consultant'),       (SELECT id FROM teams WHERE name = 'Fabric'),     (SELECT id FROM users WHERE email = 'lead.fabric@practice.local'), FALSE),
    ('fabric.c2@practice.local',  'Varun Krishnan', (SELECT id FROM roles WHERE name = 'consultant'),       (SELECT id FROM teams WHERE name = 'Fabric'),     (SELECT id FROM users WHERE email = 'lead.fabric@practice.local'), FALSE),
    ('fabric.a1@practice.local',  'Aditi Saxena',   (SELECT id FROM roles WHERE name = 'associate'),        (SELECT id FROM teams WHERE name = 'Fabric'),     (SELECT id FROM users WHERE email = 'lead.fabric@practice.local'), FALSE),
    ('fabric.a2@practice.local',  'Omkar Patil',    (SELECT id FROM roles WHERE name = 'associate'),        (SELECT id FROM teams WHERE name = 'Fabric'),     (SELECT id FROM users WHERE email = 'lead.fabric@practice.local'), FALSE)
ON CONFLICT (email) DO NOTHING;

-- 6. Sample Tasks & Assignments (covering Completed, Submitted, In Progress, Returned, and Overdue)
INSERT INTO tasks (title, task_type, description, priority, required_evidence, deadline, team_id, created_by) VALUES
    ('Complete Databricks Lakehouse Certification', 'certification', 'Pass the Databricks Data Engineer Associate exam.', 'high', 'Certificate PDF link', CURRENT_DATE + INTERVAL '14 days', (SELECT id FROM teams WHERE name = 'Databricks'), (SELECT id FROM users WHERE email = 'lead.databricks@practice.local')),
    ('Submit Weekly Fabric Lakehouse POC Update', 'poc', 'Share architecture diagram and latency benchmarks.', 'high', 'Confluence/Git link', CURRENT_DATE - INTERVAL '2 days', (SELECT id FROM teams WHERE name = 'Fabric'), (SELECT id FROM users WHERE email = 'lead.fabric@practice.local')),
    ('Snowflake Cost Optimization Training', 'training', 'Complete the internal Snowflake FinOps module.', 'medium', 'Completion screenshot', CURRENT_DATE + INTERVAL '2 days', (SELECT id FROM teams WHERE name = 'Snowflake'), (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local'));

INSERT INTO task_assignments (task_id, assignee_id, status, submitted_at, completed_at, reviewed_by, review_comment) VALUES
    (1, (SELECT id FROM users WHERE email = 'db.c1@practice.local'), 'Completed', NOW() - INTERVAL '1 day', NOW(), (SELECT id FROM users WHERE email = 'lead.databricks@practice.local'), 'Verified certificate.'),
    (1, (SELECT id FROM users WHERE email = 'db.a1@practice.local'), 'In Progress', NULL, NULL, NULL, NULL),
    (2, (SELECT id FROM users WHERE email = 'fabric.c1@practice.local'), 'In Progress', NULL, NULL, NULL, NULL), -- Overdue (deadline was 2 days ago)
    (2, (SELECT id FROM users WHERE email = 'fabric.sc1@practice.local'), 'Submitted', NOW() - INTERVAL '1 day', NULL, NULL, NULL),
    (3, (SELECT id FROM users WHERE email = 'sf.c1@practice.local'), 'Returned', NOW() - INTERVAL '1 day', NULL, (SELECT id FROM users WHERE email = 'lead.snowflake@practice.local'), 'Please attach the quiz score screenshot.');

COMMIT;
