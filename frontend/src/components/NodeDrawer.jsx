import React, { useEffect, useState } from "react";
import { apiFetch } from "../api";

export default function NodeDrawer({ node, onClose }) {
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!node) return;
    setLoading(true);
    setError("");
    apiFetch(`/api/users/${node.id}/tasks`)
      .then((data) => setTasks(data.tasks || []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [node]);

  if (!node) return null;

  return (
    <aside className="drawer">
      <div className="drawer-header">
        <div>
          <h3>{node.name}</h3>
          <p className="muted">
            {node.role.replace("_", " ")} {node.team_name ? `• ${node.team_name}` : ""}
          </p>
        </div>
        <button type="button" onClick={onClose}>Close</button>
      </div>

      {loading && <p>Loading tasks...</p>}
      {error && <p className="error-box">{error}</p>}
      {!loading && !error && tasks.length === 0 && <p className="muted">No assigned tasks.</p>}

      <ul className="task-list">
        {tasks.map((t) => (
          <li key={t.assignment_id} className="task-item">
            <div className="task-top">
              <strong>{t.title}</strong>
              <span className={`status-pill ${t.is_overdue ? "pill-red" : t.is_due_soon ? "pill-amber" : "pill-green"}`}>
                {t.is_overdue ? "Overdue" : t.status}
              </span>
            </div>
            <div className="muted">
              Type: {t.task_type} • Priority: {t.priority} • Deadline: {t.deadline}
            </div>
          </li>
        ))}
      </ul>
    </aside>
  );
}
