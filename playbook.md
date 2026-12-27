# Practice Tracker: Build Prompts

A step-by-step prompt playbook for building the web application and database

## How to use this

Paste Prompt 0 into your AI coding tool first, then run the other prompts one at a time. Test each step before moving to the next. Nothing needs to be built until you are ready.

These are starting assumptions, so change them to match your company:

- **Tech stack:** React, Python FastAPI and PostgreSQL, with Microsoft Entra ID sign-on and Outlook email through Microsoft Graph.
- **Rating scale:** 1 to 5, with final rating = 65% project + 35% practice. Ratings are on hold for now.
- **First release:** tasks, deadlines and email reminders come first (Prompts 1 to 5). The rest can follow.

## Approval steps

No step starts until you approve the one before it. After each prompt, review and test the result, then reply with one of these.

To request fixes:

```
FIX Step [number]: [what is wrong and what you expect]. Change only this step, show me what changed, then wait for approval.
```

To approve:

```
APPROVED Step [number]. Summarize what was agreed, then wait for my next prompt.
```

Tick each step once approved:

- [ ] Step 0: Project context
- [ ] Step 0A: Open decisions
- [x] Step 1: Requirements and roles
- [x] Step 2: Database design
- [x] Step 3: Login and hierarchy
- [x] Step 4: Tasks and deadlines
- [x] Step 5: Emails, reminders and escalation
- [ ] Step 6: Activity trackers
- [ ] Step 7: Ratings (on hold, skip)
- [ ] Step 8: Dashboards
- [ ] Step 9: Testing and deployment
- [ ] Step 10: Existing records and pilot
- [ ] Step 11: Teams reminders

## Prompt 0: Project context

```
You are helping me build "Practice Tracker", an internal web application for a data and AI practice.

Hierarchy: Practice VP > Practice Head > Practice Leads (Databricks, Snowflake, ADF, Fabric, and more later) > Senior Consultants > Consultants > Associates. Each team has about 5 members plus a lead.

We track: project updates, certifications, trainings to attend, bootcamps we deliver, POCs, internal initiatives, project appreciations and interview participation.

Problem: collecting status and assigning internal work is hard. Leads set tasks with deadlines, members update them themselves, and the system sends reminders so nobody has to chase.

Ratings are on hold: do not build rating tables, screens or dashboards until I ask.

Stack: React, FastAPI, PostgreSQL. We use Microsoft 365: sign-in is Microsoft Entra ID and all email goes to Outlook through Microsoft Graph. Approval rule for every step: do only the step I give you. At the end, list what you did, how I can test it and any open questions, then stop. Do not start the next step until I reply APPROVED. If I reply FIX, change only that step and ask for approval again. If a fix affects an approved step, tell me before changing it. Do not write code yet. Summarize your understanding, list open questions, then wait for my instruction.
```

## Prompt 0A: Open decisions

```
Before requirements, help me settle these. Ask me one topic at a time, suggest options with pros and cons, and record my answers in a decision log. Mark anything I cannot answer yet as Pending, with who must decide.

1. Rating rules: on hold. Do not ask about them now.
2. Microsoft setup: write the request to our Microsoft 365 admin to register the app in Entra ID, create a shared mailbox and approve Mail.Send for that mailbox only.
3. Hosting and cost: compare Azure options, estimate monthly cost, and ask who pays and who maintains the application.
4. Data privacy: list questions for HR on who can see ratings and appraisal evidence, how long we keep them and how they are deleted.
```

## Prompt 1: Requirements and roles

```
Write the requirements and a role permission matrix for Practice Tracker.

- VP and Practice Head: see everything, compare teams.
- Lead: manage own team, assign tasks and deadlines, review submissions.
- Senior Consultant: update own items and, if the lead delegates it, assign and review tasks.
- Consultant and Associate: see and update only their own items.
- Admin: manage users, teams and master lists.

Include user stories with acceptance criteria. Mark each as Phase 1 or Phase 2. Wait for my approval.
```

## Prompt 2: Database design

```
Design the PostgreSQL schema for Practice Tracker.

Tables should cover: users (with manager_id so the hierarchy works as a tree), teams, roles, tasks, task_assignments, status_updates, project_updates, certifications, trainings, bootcamps, pocs, initiatives, appreciations, interviews, notifications and audit_log.

Task statuses: Assigned, Acknowledged, In Progress, Submitted, Completed, Returned. Overdue is calculated from the deadline, not typed by anyone.

Deliver an ER diagram, SQL migrations and sample data for one VP (Balaji), one head (Sam) and four teams (Databricks: Kamalesh, Snowflake: Lokesh, ADF: Dinesh, Fabric: Bharani).
```

## Prompt 3: Login and hierarchy

```
Build the backend and frontend foundation: single sign-on, role-based access, user and team management, a Technologies highlights landing page (clicking a technology opens that Lead's dashboard with each member as a card), and a tree map.

Tree map design: Practice VP > Practice Head > Leads by technology > team members, drawn as connected nodes that expand and collapse. Each node shows name, role and counts of open and overdue tasks, with green, amber (due within 3 days) and red (overdue) markers plus a text label. Clicking a node opens that person's or team's tasks and updates. Include search, zoom, and an indented list view for mobile. People see details only where their role allows.

Success roll-up: a lead's success is their own approved work plus their team's. The Practice Head's success is the sum of all leads' teams plus the Head's own items, and the VP sees the same roll-up for the whole practice. Each lead and head node shows approved completions and on-time percentage (approved tasks submitted by the deadline, divided by approved tasks plus open overdue tasks), along with certifications, POCs, bootcamps and appreciations. Calculate it automatically from approved records, count each item once, and show a dash when there is nothing to measure. This is a progress view, not a rating.

Enforce permissions in the API, not only in the screens. Include CSV upload for users and tests proving a member cannot see another member's data.
```

## Prompt 4: Tasks and deadlines

```
Build the task module.

- A lead creates a task with title, type, description, deadline, priority and required evidence, and assigns it to one person, several people or the whole team.
- The assignee gets an email and sees it under "My tasks".
- The assignee acknowledges it, adds progress notes, attaches evidence and submits.
- The lead is notified, then approves or returns it with comments.
- Changing a deadline needs a reason and the lead's approval.
- Keep a full history of changes.
```

## Prompt 5: Emails, reminders and escalation

```
Add a scheduled notification service using Microsoft Graph. Send from a shared mailbox such as practice-tracker@ourcompany.com, give the app the Mail.Send permission limited to that mailbox, and keep credentials out of the code.

- On assignment: email the assignee with the deadline and a direct link.
- Reminders: 3 days before, 1 day before and on the due date.
- On submission or completion: notify the lead.
- Overdue: remind the assignee and add it to the lead's daily digest.
- Overdue by 3 days: include it in the Practice Head's weekly summary.
- Stop reminders once the task is submitted. Restart them if it is returned.

Make timings configurable, log every email and never send the same reminder twice.
```

## Prompt 6: Activity trackers

```
Build screens to add, view and approve:

- Project updates: weekly, with achievements, risks and next steps.
- Certifications: planned date, status, proof and expiry reminder.
- Trainings: nominated, attended, completed.
- Bootcamps delivered: topic, audience, role, hours, feedback.
- POCs and internal initiatives: owner, members, milestones, status.
- Project appreciations: from whom, date, proof.
- Interview participation: date, role interviewed for, outcome.

Member entries show as verified only after the lead approves them.
```

## Prompt 7: Ratings (on hold)

```
ON HOLD: skip this step until we decide to add ratings.

Build the rating module for a chosen review period.

- Project rating (1 to 5) is entered by the lead, with input from the project manager.
- Practice rating (1 to 5) is entered by the lead, supported by an evidence summary: on-time tasks, certifications, trainings, bootcamps, POCs, initiatives, appreciations and interviews.
- Final rating = project x 0.65 + practice x 0.35.
- Weights are configurable per period.
- Add member self-assessment, lead rating, Practice Head review, then lock.
- Members see only their own rating, and only after it is published.

Suggest how to score people fairly when they are on the bench with no project, but do not apply it until I decide.
```

Example: a project rating of 4 and a practice rating of 3 gives (4 x 0.65) + (3 x 0.35) = 3.65.

## Prompt 8: Dashboards

```
Build dashboards by role, opened from the tree map and using the same status colours.

- Member: my tasks, deadlines, certifications and activity history.
- Lead: team tasks by status, overdue items, pending approvals.
- Head and VP: team comparison, certification counts, POC and initiative progress, on-time completion rate.

Add filters by team, period and type, plus Excel export. Do not include rating scores or rating dashboards.
```

## Prompt 9: Testing and deployment

```
Prepare the application for a pilot with one team.

Add automated tests for permissions and reminders. Provide Docker setup, environment configuration, database backup steps, a deployment guide and a one-page user guide for members and leads.
```

## Prompt 10: Existing records and pilot

```
Help me load our current data and run a pilot.

- Provide Excel templates for users, teams, reporting lines and certifications.
- Validate uploads and show errors row by row before saving anything.
- Plan a one-month pilot with one lead and team: kickoff note, success measures (on-time updates, follow-ups the lead still had to make) and a feedback form.
- At the end, summarize what to fix before rolling out to all teams.
```

## Prompt 11: Teams reminders (later)

```
After the pilot, add Microsoft Teams reminders alongside Outlook email.

Send assignment, due date and overdue messages with a direct link to the task. Let users choose email, Teams or both, keep email as the default, and tell me what our Microsoft 365 admin must approve.
```

## Before you start

Agree these with your Practice Head, because they affect the design. The rating questions can wait until ratings resume:

- Who gives the project rating when a member reports to a client project manager?
- How often are ratings done: quarterly, half-yearly or yearly?
- Does a late task lower the practice rating, and by how much? Tell the team before it applies.
- Can your Microsoft 365 admin register the app in Entra ID, create a shared mailbox and approve the Mail.Send permission?

Pilot with one team for about a month before rolling out to all teams.
