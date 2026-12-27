import React, { useEffect, useState } from "react";
import { apiFetch } from "../api";

export default function ReviewQueue({ user, onDataChanged }) {
  const [submissions, setSubmissions] = useState([]);
  const [deadlineReqs, setDeadlineReqs] = useState([]);
  const [teamTasks, setTeamTasks] = useState([]);
  const [assignable, setAssignable] = useState([]);
  const [comments, setComments] = useState({});
  const [msg, setMsg] = useState("");

  // Create task form state
  const [title, setTitle] = useState("");
  const [taskType, setTaskType] = useState("certification");
  const [priority, setPriority] = useState("medium");
  const [deadline, setDeadline] = useState("");
  const [description, setDescription] = useState("");
  const [requiredEvidence, setRequiredEvidence] = useState("");
  const [assignWholeTeam, setAssignWholeTeam] = useState(false);
  const [selectedIds, setSelectedIds] = useState([]);

  const load = () => {
    apiFetch("/api/tasks/pending-review")
      .then((d) => {
        setSubmissions(d.submissions || []);
        setDeadlineReqs(d.deadline_requests || []);
      })
      .catch((e) => setMsg(e.message));

    apiFetch("/api/tasks/team")
      .then(setTeamTasks)
      .catch(() => {});

    apiFetch("/api/tasks/assignable-users")
      .then(setAssignable)
      .catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/tasks", {
        method: "POST",
        body: JSON.stringify({
          title,
          task_type: taskType,
          priority,
          deadline,
          description: description || null,
          required_evidence: requiredEvidence || null,
          team_id: assignWholeTeam ? user.team_id : null,
          assignee_ids: assignWholeTeam ? [] : selectedIds,
        }),
      });
      setTitle("");
      setDescription("");
      setRequiredEvidence("");
      setSelectedIds([]);
      setMsg("Task created and assigned.");
      load();
      if (onDataChanged) onDataChanged();
    } catch (err) {
      setMsg(err.message);
    }
  };

  const reviewTask = async (assignmentId, decision) => {
    try {
      await apiFetch(`/api/tasks/assignments/${assignmentId}/review`, {
        method: "POST",
        body: JSON.stringify({ decision, comment: comments[assignmentId] || "" }),
      });
      setMsg(`Task ${decision.toLowerCase()}.`);
      load();
      if (onDataChanged) onDataChanged();
    } catch (err) {
      setMsg(err.message);
    }
  };

  const reviewDeadline = async (reqId, decision) => {
    try {
      await apiFetch(`/api/tasks/deadline-requests/${reqId}/review`, {
        method: "POST",
        body: JSON.stringify({ decision, comment: comments[`d_${reqId}`] || "" }),
      });
      setMsg(`Deadline request ${decision.toLowerCase()}.`);
      load();
      if (onDataChanged) onDataChanged();
    } catch (err) {
      setMsg(err.message);
    }
  };

  const toggleUser = (uid) => {
    setSelectedIds((prev) => (prev.includes(uid) ? prev.filter((x) => x !== uid) : [...prev, uid]));
  };

  return (
    <section className="panel">
      <h2>Assign & Review Tasks</h2>
      {msg && <p className="status-msg">{msg}</p>}

      <form onSubmit={handleCreate} className="create-task-form">
        <h3>Create Task</h3>
        <div className="form-grid">
          <input required placeholder="Task title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <select value={taskType} onChange={(e) => setTaskType(e.target.value)}>
            <option value="certification">Certification</option>
            <option value="training">Training</option>
            <option value="poc">POC</option>
            <option value="bootcamp">Bootcamp</option>
            <option value="initiative">Internal Initiative</option>
            <option value="project_update">Project Update</option>
          </select>
          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="low">Low Priority</option>
            <option value="medium">Medium Priority</option>
            <option value="high">High Priority</option>
          </select>
          <input required type="date" value={deadline} onChange={(e) => setDeadline(e.target.value)} />
        </div>
        <input placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
        <input placeholder="Required evidence (e.g. Certificate PDF link)" value={requiredEvidence} onChange={(e) => setRequiredEvidence(e.target.value)} />

        {user.team_id && (
          <label className="checkbox-row">
            <input type="checkbox" checked={assignWholeTeam} onChange={(e) => setAssignWholeTeam(e.target.checked)} />
            Assign to whole team ({user.team_name})
          </label>
        )}

        {!assignWholeTeam && (
          <div className="assignee-chips">
            {assignable.map((u) => (
              <label key={u.id} className="chip">
                <input type="checkbox" checked={selectedIds.includes(u.id)} onChange={() => toggleUser(u.id)} />
                {u.full_name} ({u.team_name || u.role})
              </label>
            ))}
          </div>
        )}
        <button type="submit" className="btn-primary-sm">Create & Assign</button>
      </form>

      <h3>Team Tasks ({teamTasks.length})</h3>
      <div className="cards-stack">
        {teamTasks.map((t) => (
          <div key={t.assignment_id} className="task-card">
            <div className="task-top">
              <div>
                <strong>{t.title}</strong> — {t.assignee_name} ({t.team_name})
                <div className="muted">
                  {t.task_type} • Priority: {t.priority} • Deadline: {t.deadline}
                </div>
              </div>
              <span className={`status-pill ${t.is_overdue ? "pill-red" : t.is_due_soon ? "pill-amber" : "pill-green"}`}>
                {t.is_overdue ? `Overdue (${t.status})` : t.status}
              </span>
            </div>
          </div>
        ))}
      </div>

      <h3>Pending Submissions ({submissions.length})</h3>
      <div className="cards-stack">
        {submissions.map((s) => (
          <div key={s.assignment_id} className="task-card">
            <strong>{s.title}</strong> — {s.assignee_name} ({s.team_name})
            <div className="muted">
              Deadline: {s.deadline} • Evidence: {s.evidence_url ? <a href={s.evidence_url} target="_blank" rel="noreferrer">{s.evidence_url}</a> : "None"}
            </div>
            <div className="action-row">
              <input
                placeholder="Review comment (required if returning)..."
                value={comments[s.assignment_id] || ""}
                onChange={(e) => setComments((p) => ({ ...p, [s.assignment_id]: e.target.value }))}
              />
              <button type="button" onClick={() => reviewTask(s.assignment_id, "Completed")}>Approve</button>
              <button type="button" onClick={() => reviewTask(s.assignment_id, "Returned")}>Return</button>
            </div>
          </div>
        ))}
      </div>

      <h3>Deadline Change Requests ({deadlineReqs.length})</h3>
      <div className="cards-stack">
        {deadlineReqs.map((r) => (
          <div key={r.id} className="task-card">
            <strong>{r.task_title}</strong> — {r.requester_name}
            <div className="muted">
              {r.current_deadline} → <strong>{r.requested_deadline}</strong> • Reason: "{r.reason}"
            </div>
            <div className="action-row">
              <input
                placeholder="Optional comment..."
                value={comments[`d_${r.id}`] || ""}
                onChange={(e) => setComments((p) => ({ ...p, [`d_${r.id}`]: e.target.value }))}
              />
              <button type="button" onClick={() => reviewDeadline(r.id, "Approved")}>Approve</button>
              <button type="button" onClick={() => reviewDeadline(r.id, "Rejected")}>Reject</button>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
