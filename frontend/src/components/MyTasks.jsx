import React, { useEffect, useState } from "react";
import { apiFetch } from "../api";

export default function MyTasks({ onDataChanged }) {
  const [tasks, setTasks] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [note, setNote] = useState("");
  const [evidenceUrl, setEvidenceUrl] = useState("");
  const [reqDate, setReqDate] = useState("");
  const [reqReason, setReqReason] = useState("");
  const [history, setHistory] = useState({});
  const [msg, setMsg] = useState("");

  const load = () => {
    apiFetch("/api/tasks/my")
      .then(setTasks)
      .catch((e) => setMsg(e.message));
  };

  useEffect(() => {
    load();
  }, []);

  const transition = async (assignmentId, newStatus) => {
    try {
      await apiFetch(`/api/tasks/assignments/${assignmentId}/transition`, {
        method: "POST",
        body: JSON.stringify({
          new_status: newStatus,
          note: note || null,
          evidence_url: evidenceUrl || null,
        }),
      });
      setNote("");
      setEvidenceUrl("");
      setActiveId(null);
      setMsg(`Updated status to ${newStatus}.`);
      load();
      if (onDataChanged) onDataChanged();
    } catch (e) {
      setMsg(e.message);
    }
  };

  const requestDeadline = async (assignmentId) => {
    try {
      await apiFetch(`/api/tasks/assignments/${assignmentId}/deadline-change`, {
        method: "POST",
        body: JSON.stringify({ requested_deadline: reqDate, reason: reqReason }),
      });
      setReqDate("");
      setReqReason("");
      setActiveId(null);
      setMsg("Deadline change request submitted for approval.");
    } catch (e) {
      setMsg(e.message);
    }
  };

  const toggleHistory = async (assignmentId) => {
    if (history[assignmentId]) {
      setHistory((prev) => ({ ...prev, [assignmentId]: null }));
      return;
    }
    try {
      const rows = await apiFetch(`/api/tasks/assignments/${assignmentId}/history`);
      setHistory((prev) => ({ ...prev, [assignmentId]: rows }));
    } catch (e) {
      setMsg(e.message);
    }
  };

  return (
    <section className="panel">
      <h2>My Tasks</h2>
      {msg && <p className="status-msg">{msg}</p>}
      {tasks.length === 0 && <p className="muted">No tasks assigned to you.</p>}

      <div className="cards-stack">
        {tasks.map((t) => (
          <div key={t.assignment_id} className="task-card">
            <div className="task-top">
              <div>
                <strong>{t.title}</strong>
                <div className="muted">
                  {t.task_type} • Priority: {t.priority} • Deadline: {t.deadline}
                </div>
              </div>
              <span className={`status-pill ${t.is_overdue ? "pill-red" : t.is_due_soon ? "pill-amber" : "pill-green"}`}>
                {t.is_overdue ? `Overdue (${t.status})` : t.status}
              </span>
            </div>

            {t.description && <p className="task-desc">{t.description}</p>}
            {t.required_evidence && <p className="muted">Required evidence: {t.required_evidence}</p>}
            {t.review_comment && (
              <p className="error-box">Lead comment: {t.review_comment}</p>
            )}

            <div className="action-row">
              {t.status === "Assigned" && (
                <button type="button" onClick={() => transition(t.assignment_id, "Acknowledged")}>
                  Acknowledge
                </button>
              )}
              {t.status !== "Completed" && t.status !== "Submitted" && (
                <button type="button" onClick={() => setActiveId(activeId === t.assignment_id ? null : t.assignment_id)}>
                  Update / Submit
                </button>
              )}
              <button type="button" onClick={() => toggleHistory(t.assignment_id)}>
                {history[t.assignment_id] ? "Hide History" : "History"}
              </button>
            </div>

            {activeId === t.assignment_id && (
              <div className="inline-form">
                <input
                  type="text"
                  placeholder="Progress note..."
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                />
                <input
                  type="url"
                  placeholder="Evidence link (SharePoint / Git / Cert URL)..."
                  value={evidenceUrl}
                  onChange={(e) => setEvidenceUrl(e.target.value)}
                />
                <div className="action-row">
                  <button type="button" onClick={() => transition(t.assignment_id, "In Progress")}>
                    Save Progress
                  </button>
                  <button type="button" className="btn-primary-sm" onClick={() => transition(t.assignment_id, "Submitted")}>
                    Submit for Review
                  </button>
                </div>

                <div className="deadline-box">
                  <small>Request deadline change:</small>
                  <input type="date" value={reqDate} onChange={(e) => setReqDate(e.target.value)} />
                  <input
                    type="text"
                    placeholder="Reason for extension..."
                    value={reqReason}
                    onChange={(e) => setReqReason(e.target.value)}
                  />
                  <button type="button" onClick={() => requestDeadline(t.assignment_id)}>
                    Request Extension
                  </button>
                </div>
              </div>
            )}

            {history[t.assignment_id] && (
              <ul className="history-list">
                {history[t.assignment_id].map((h) => (
                  <li key={h.id}>
                    <strong>{h.new_status}</strong> by {h.author_name} ({new Date(h.created_at).toLocaleString()})
                    {h.note ? ` — "${h.note}"` : ""}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
