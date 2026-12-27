from datetime import date
from email.message import EmailMessage
import logging
import smtplib
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings

logger = logging.getLogger(__name__)


def _parse_offsets() -> list[int]:
    offsets: list[int] = []
    for part in settings.reminder_days_before.split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            offsets.append(int(part))
    return offsets or [3, 1, 0]


def send_email(to_email: str, subject: str, body_html: str) -> bool:
    """
    Send an email via Microsoft Graph (shared mailbox with Mail.Send)
    or via local SMTP (Mailpit) when EMAIL_PROVIDER=smtp.
    """
    if settings.email_provider == "graph":
        if not (settings.entra_tenant_id and settings.entra_client_id and settings.entra_client_secret):
            logger.warning("Graph email requested but Entra credentials are not configured")
            return False
        token_url = f"https://login.microsoftonline.com/{settings.entra_tenant_id}/oauth2/v2.0/token"
        token_resp = httpx.post(
            token_url,
            data={
                "client_id": settings.entra_client_id,
                "client_secret": settings.entra_client_secret,
                "scope": "https://graph.microsoft.com/.default",
                "grant_type": "client_credentials",
            },
            timeout=15.0,
        )
        if token_resp.status_code != 200:
            logger.error("Graph token error: %s", token_resp.text)
            return False
        access_token = token_resp.json()["access_token"]
        send_url = f"https://graph.microsoft.com/v1.0/users/{settings.shared_mailbox}/sendMail"
        mail_resp = httpx.post(
            send_url,
            headers={"Authorization": f"Bearer {access_token}"},
            json={
                "message": {
                    "subject": subject,
                    "body": {"contentType": "HTML", "content": body_html},
                    "toRecipients": [{"emailAddress": {"address": to_email}}],
                },
                "saveToSentItems": True,
            },
            timeout=15.0,
        )
        if mail_resp.status_code not in (200, 202):
            logger.error("Graph sendMail failed (%s): %s", mail_resp.status_code, mail_resp.text)
            return False
        return True

    # Default: SMTP (e.g., Mailpit in Docker)
    try:
        msg = EmailMessage()
        msg["From"] = settings.shared_mailbox
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content("Please view this email in an HTML-capable client.")
        msg.add_alternative(body_html, subtype="html")
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("SMTP send failed to %s: %s", to_email, exc)
        return False


def send_once(
    db: Session,
    *,
    user_id: int,
    task_id: int | None,
    reminder_key: str,
    to_email: str,
    subject: str,
    body_html: str,
) -> bool:
    """
    Guarantee the same reminder_key is never sent twice, and log every email.
    """
    existing = db.execute(
        text("SELECT status FROM notifications WHERE reminder_key = :rk"),
        {"rk": reminder_key},
    ).scalar()
    if existing == "Sent":
        return False

    ok = send_email(to_email, subject, body_html)
    status_val = "Sent" if ok else "Failed"

    if existing is None:
        db.execute(
            text(
                """
                INSERT INTO notifications (user_id, task_id, reminder_key, channel, subject, status)
                VALUES (:uid, :tid, :rk, 'email', :subj, :st)
                """
            ),
            {"uid": user_id, "tid": task_id, "rk": reminder_key, "subj": subject, "st": status_val},
        )
    else:
        db.execute(
            text("UPDATE notifications SET status = :st, sent_at = NOW() WHERE reminder_key = :rk"),
            {"st": status_val, "rk": reminder_key},
        )
    db.commit()
    return ok


def notify_assignment(db: Session, assignment_id: int, task_id: int, title: str, deadline: date, assignee: dict[str, Any]) -> None:
    link = f"{settings.frontend_url}/?assignment={assignment_id}"
    subject = f"[Practice Tracker] New Task Assigned: {title} (Due {deadline})"
    body = (
        f"<p>Hi {assignee['full_name']},</p>"
        f"<p>You have been assigned a new task: <strong>{title}</strong>.</p>"
        f"<p><strong>Deadline:</strong> {deadline}</p>"
        f"<p><a href='{link}'>Open Practice Tracker</a></p>"
    )
    send_once(
        db,
        user_id=assignee["id"],
        task_id=task_id,
        reminder_key=f"assigned:{assignment_id}",
        to_email=assignee["email"],
        subject=subject,
        body_html=body,
    )


def notify_lead_on_submission_or_completion(
    db: Session, assignment_id: int, task_id: int, title: str, status_label: str, assignee_name: str, lead: dict[str, Any]
) -> None:
    link = f"{settings.frontend_url}/?assignment={assignment_id}"
    subject = f"[Practice Tracker] Task {status_label}: {title} ({assignee_name})"
    body = (
        f"<p>Hi {lead['full_name']},</p>"
        f"<p><strong>{assignee_name}</strong>'s task <strong>{title}</strong> is now <strong>{status_label}</strong>.</p>"
        f"<p><a href='{link}'>Review in Practice Tracker</a></p>"
    )
    send_once(
        db,
        user_id=lead["id"],
        task_id=task_id,
        reminder_key=f"status_{status_label.lower()}:{assignment_id}:{date.today().isoformat()}",
        to_email=lead["email"],
        subject=subject,
        body_html=body,
    )


def run_reminder_cycle(db: Session, today: date | None = None) -> dict[str, int]:
    """
    Evaluate all active (non-Submitted, non-Completed) assignments and send:
    - Due-date reminders (configurable: e.g. 3, 1, 0 days before)
    - Overdue reminders to assignees
    - Daily overdue digest per Practice Lead
    - Weekly escalation summary to Practice Head for tasks overdue >= 3 days
    """
    today = today or date.today()
    offsets = set(_parse_offsets())
    sent_counts = {"due_reminders": 0, "overdue_reminders": 0, "lead_digests": 0, "head_summaries": 0}

    # Reminders stop once Submitted or Completed, and resume automatically if Returned
    active_rows = db.execute(
        text(
            """
            SELECT v.assignment_id, v.task_id, v.title, v.deadline, v.status,
                   u.id AS assignee_id, u.full_name AS assignee_name, u.email AS assignee_email,
                   u.manager_id, t.lead_id
            FROM v_task_assignments v
            JOIN users u ON u.id = v.assignee_id
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE v.status NOT IN ('Submitted', 'Completed')
              AND u.is_active = TRUE
            """
        )
    ).mappings().all()

    overdue_by_lead: dict[int, list[dict]] = {}
    escalated_items: list[dict] = []

    for row in active_rows:
        days_left = (row["deadline"] - today).days
        link = f"{settings.frontend_url}/?assignment={row['assignment_id']}"

        # 1. Upcoming / due today reminders
        if days_left in offsets:
            label = "today" if days_left == 0 else f"in {days_left} day(s)"
            subj = f"[Practice Tracker] Reminder: '{row['title']}' is due {label}"
            body = (
                f"<p>Hi {row['assignee_name']},</p>"
                f"<p>Your task <strong>{row['title']}</strong> (status: {row['status']}) is due <strong>{label}</strong> ({row['deadline']}).</p>"
                f"<p><a href='{link}'>Update Task</a></p>"
            )
            if send_once(
                db,
                user_id=row["assignee_id"],
                task_id=row["task_id"],
                reminder_key=f"due_{days_left}d:{row['assignment_id']}:{row['deadline']}",
                to_email=row["assignee_email"],
                subject=subj,
                body_html=body,
            ):
                sent_counts["due_reminders"] += 1

        # 2. Overdue reminders + grouping for Lead daily digest & Head weekly summary
        if days_left < 0:
            overdue_days = -days_left
            subj = f"[Practice Tracker] Overdue ({overdue_days}d): '{row['title']}'"
            body = (
                f"<p>Hi {row['assignee_name']},</p>"
                f"<p>Your task <strong>{row['title']}</strong> was due on {row['deadline']} ({overdue_days} day(s) ago).</p>"
                f"<p><a href='{link}'>Submit Update</a></p>"
            )
            if send_once(
                db,
                user_id=row["assignee_id"],
                task_id=row["task_id"],
                reminder_key=f"overdue:{row['assignment_id']}:{today.isoformat()}",
                to_email=row["assignee_email"],
                subject=subj,
                body_html=body,
            ):
                sent_counts["overdue_reminders"] += 1

            lead_id = row["lead_id"] or row["manager_id"]
            if lead_id:
                overdue_by_lead.setdefault(lead_id, []).append({**dict(row), "overdue_days": overdue_days})

            if overdue_days >= settings.escalation_overdue_days:
                escalated_items.append({**dict(row), "overdue_days": overdue_days})

    # 3. Lead daily overdue digest
    for lead_id, items in overdue_by_lead.items():
        lead = db.execute(text("SELECT id, full_name, email FROM users WHERE id = :id"), {"id": lead_id}).mappings().first()
        if not lead:
            continue
        rows_html = "".join(
            f"<li><strong>{i['assignee_name']}</strong>: {i['title']} (overdue {i['overdue_days']}d)</li>"
            for i in items
        )
        subj = f"[Practice Tracker] Daily Overdue Digest ({len(items)} item(s)) - {today.isoformat()}"
        body = f"<p>Hi {lead['full_name']},</p><p>Team overdue tasks:</p><ul>{rows_html}</ul>"
        if send_once(
            db,
            user_id=lead["id"],
            task_id=None,
            reminder_key=f"lead_digest:{lead['id']}:{today.isoformat()}",
            to_email=lead["email"],
            subject=subj,
            body_html=body,
        ):
            sent_counts["lead_digests"] += 1

    # 4. Practice Head weekly summary (overdue >= 3 days)
    if escalated_items:
        heads = db.execute(
            text(
                """
                SELECT u.id, u.full_name, u.email
                FROM users u JOIN roles r ON r.id = u.role_id
                WHERE r.name = 'practice_head' AND u.is_active = TRUE
                """
            )
        ).mappings().all()
        iso_year, iso_week, _ = today.isocalendar()
        rows_html = "".join(
            f"<li><strong>{i['assignee_name']}</strong>: {i['title']} (overdue {i['overdue_days']}d)</li>"
            for i in escalated_items
        )
        for head in heads:
            subj = f"[Practice Tracker] Weekly Escalation Summary ({len(escalated_items)} overdue >= {settings.escalation_overdue_days}d)"
            body = f"<p>Hi {head['full_name']},</p><p>Tasks overdue by {settings.escalation_overdue_days}+ days:</p><ul>{rows_html}</ul>"
            if send_once(
                db,
                user_id=head["id"],
                task_id=None,
                reminder_key=f"head_weekly:{head['id']}:{iso_year}-W{iso_week}",
                to_email=head["email"],
                subject=subj,
                body_html=body,
            ):
                sent_counts["head_summaries"] += 1

    return sent_counts
