from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


def _status_marker(open_count: int, due_soon_count: int, overdue_count: int) -> tuple[str, str]:
    if overdue_count > 0:
        return "red", "Overdue"
    if due_soon_count > 0:
        return "amber", "Due Soon"
    return "green", "On Track"


def build_org_tree(db: Session, viewer: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Build the Practice Tracker hierarchy tree with per-node task counts,
    status markers, and VP/Head/Lead progress roll-ups, filtered by viewer RBAC.
    """
    users = db.execute(
        text(
            """
            SELECT u.id, u.full_name, u.email, u.manager_id, u.team_id,
                   t.name AS team_name, r.name AS role, r.rank_order,
                   u.can_assign_review
            FROM users u
            JOIN roles r ON r.id = u.role_id
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE u.is_active = TRUE AND r.name <> 'admin'
            ORDER BY r.rank_order, u.full_name
            """
        )
    ).mappings().all()

    task_stats = {
        row["assignee_id"]: dict(row)
        for row in db.execute(
            text(
                """
                SELECT
                    assignee_id,
                    COUNT(*) FILTER (WHERE status NOT IN ('Submitted', 'Completed')) AS open_count,
                    COUNT(*) FILTER (WHERE is_due_soon) AS due_soon_count,
                    COUNT(*) FILTER (WHERE is_overdue) AS overdue_count,
                    COUNT(*) FILTER (WHERE status = 'Completed') AS approved_completions,
                    COUNT(*) FILTER (
                        WHERE status = 'Completed'
                          AND submitted_at IS NOT NULL
                          AND submitted_at::date <= deadline
                    ) AS approved_on_time
                FROM v_task_assignments
                GROUP BY assignee_id
                """
            )
        ).mappings().all()
    }

    activity_stats: dict[int, dict[str, int]] = {}
    for table, key in (
        ("certifications", "certifications"),
        ("pocs", "pocs"),
        ("bootcamps", "bootcamps"),
        ("appreciations", "appreciations"),
    ):
        user_col = "owner_id" if table == "pocs" else "user_id"
        rows = db.execute(
            text(
                f"""
                SELECT {user_col} AS uid, COUNT(*) AS cnt
                FROM {table}
                WHERE verification_status = 'Verified'
                GROUP BY {user_col}
                """
            )
        ).mappings().all()
        for r in rows:
            activity_stats.setdefault(r["uid"], {})[key] = r["cnt"]

    # Determine which user IDs the viewer is allowed to see in the tree
    role = viewer["role"]
    allowed_ids: set[int] = set()
    if role in ("vp", "practice_head", "admin"):
        allowed_ids = {u["id"] for u in users}
    elif role == "lead" or (role == "senior_consultant" and viewer["can_assign_review"]):
        allowed_ids = {u["id"] for u in users if u["team_id"] == viewer["team_id"] or u["id"] == viewer["id"]}
    else:
        allowed_ids = {viewer["id"]}

    nodes_by_id: dict[int, dict[str, Any]] = {}
    for u in users:
        if u["id"] not in allowed_ids:
            continue
        ts = task_stats.get(u["id"], {})
        acts = activity_stats.get(u["id"], {})
        open_c = ts.get("open_count", 0)
        due_soon_c = ts.get("due_soon_count", 0)
        overdue_c = ts.get("overdue_count", 0)
        marker, label = _status_marker(open_c, due_soon_c, overdue_c)

        nodes_by_id[u["id"]] = {
            "id": u["id"],
            "name": u["full_name"],
            "email": u["email"],
            "role": u["role"],
            "team_id": u["team_id"],
            "team_name": u["team_name"],
            "manager_id": u["manager_id"],
            "open_tasks": open_c,
            "due_soon_tasks": due_soon_c,
            "overdue_tasks": overdue_c,
            "status_color": marker,
            "status_label": label,
            "_own_approved": ts.get("approved_completions", 0),
            "_own_on_time": ts.get("approved_on_time", 0),
            "_own_certs": acts.get("certifications", 0),
            "_own_pocs": acts.get("pocs", 0),
            "_own_bootcamps": acts.get("bootcamps", 0),
            "_own_appreciations": acts.get("appreciations", 0),
            "rollup": None,
            "children": [],
        }

    roots: list[dict[str, Any]] = []
    for node in nodes_by_id.values():
        mid = node["manager_id"]
        if mid and mid in nodes_by_id:
            nodes_by_id[mid]["children"].append(node)
        else:
            roots.append(node)

    def _compute_rollup(node: dict[str, Any]) -> dict[str, int]:
        totals = {
            "open_tasks": node["open_tasks"],
            "due_soon_tasks": node["due_soon_tasks"],
            "open_overdue": node["overdue_tasks"],
            "approved_completions": node.pop("_own_approved"),
            "approved_on_time": node.pop("_own_on_time"),
            "certifications": node.pop("_own_certs"),
            "pocs": node.pop("_own_pocs"),
            "bootcamps": node.pop("_own_bootcamps"),
            "appreciations": node.pop("_own_appreciations"),
        }
        for child in node["children"]:
            child_totals = _compute_rollup(child)
            for k in totals:
                totals[k] += child_totals[k]

        if node["role"] in ("vp", "practice_head", "lead"):
            node["open_tasks"] = totals["open_tasks"]
            node["due_soon_tasks"] = totals["due_soon_tasks"]
            node["overdue_tasks"] = totals["open_overdue"]
            node["status_color"], node["status_label"] = _status_marker(
                totals["open_tasks"], totals["due_soon_tasks"], totals["open_overdue"]
            )
            denom = totals["approved_completions"] + totals["open_overdue"]
            on_time_pct = round((totals["approved_on_time"] * 100.0) / denom, 1) if denom > 0 else None
            node["rollup"] = {
                "approved_completions": totals["approved_completions"],
                "on_time_pct": on_time_pct,
                "certifications": totals["certifications"],
                "pocs": totals["pocs"],
                "bootcamps": totals["bootcamps"],
                "appreciations": totals["appreciations"],
            }
        return totals

    for r in roots:
        _compute_rollup(r)

    return roots
