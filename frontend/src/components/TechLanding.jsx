import React, { useMemo, useState } from "react";

function collectLeads(nodes) {
  const leads = [];
  const walk = (list) => {
    for (const n of list) {
      if (n.role === "lead") leads.push(n);
      if (n.children && n.children.length) walk(n.children);
    }
  };
  walk(nodes);
  return leads;
}

function collectPracticeRoot(nodes) {
  if (!nodes.length) return null;
  return nodes[0];
}

export default function TechLanding({ tree, onSelectMember, onOpenMyTasks }) {
  const [selectedTeamId, setSelectedTeamId] = useState(null);

  const leads = useMemo(() => collectLeads(tree), [tree]);
  const rootNode = useMemo(() => collectPracticeRoot(tree), [tree]);
  const activeLead = useMemo(
    () => leads.find((l) => l.id === selectedTeamId) || null,
    [leads, selectedTeamId]
  );

  // If a Lead's dashboard is selected, show the Lead Dashboard with each member as a card
  if (activeLead) {
    const r = activeLead.rollup || {};
    const onTime = r.on_time_pct === null || r.on_time_pct === undefined ? "—" : `${r.on_time_pct}%`;

    return (
      <section className="landing-wrap">
        <div className="lead-dash-header">
          <button type="button" className="back-btn" onClick={() => setSelectedTeamId(null)}>
            ← All Technologies
          </button>
          <div className="lead-dash-title">
            <div>
              <h2>{activeLead.team_name || "Team"} Dashboard</h2>
              <p className="muted">
                Practice Lead: <strong>{activeLead.name}</strong> • {activeLead.children.length} Team Members
              </p>
            </div>
            <span className={`status-pill pill-${activeLead.status_color}`}>
              {activeLead.status_label}
            </span>
          </div>
        </div>

        <div className="kpi-strip">
          <div className="kpi-card">
            <span className="kpi-label">Open Tasks</span>
            <strong className="kpi-value">{activeLead.open_tasks}</strong>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Overdue</span>
            <strong className={`kpi-value ${activeLead.overdue_tasks > 0 ? "text-red" : ""}`}>
              {activeLead.overdue_tasks}
            </strong>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Approved Done</span>
            <strong className="kpi-value">{r.approved_completions ?? 0}</strong>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">On-Time Rate</span>
            <strong className="kpi-value">{onTime}</strong>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Certifications</span>
            <strong className="kpi-value">{r.certifications ?? 0}</strong>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">POCs</span>
            <strong className="kpi-value">{r.pocs ?? 0}</strong>
          </div>
        </div>

        <div className="section-heading">
          <h3>Team Members</h3>
          <span className="muted">Click any member card to inspect their tasks</span>
        </div>

        <div className="member-grid">
          <div
            className={`member-card marker-${activeLead.status_color}`}
            onClick={() => onSelectMember(activeLead)}
          >
            <div className="member-card-top">
              <div className="avatar-circle">{activeLead.name.slice(0, 2).toUpperCase()}</div>
              <div className="member-info">
                <strong>{activeLead.name}</strong>
                <span className="role-tag">Practice Lead</span>
              </div>
              <span className={`status-pill pill-${activeLead.status_color}`}>
                {activeLead.status_label}
              </span>
            </div>
            <div className="member-metrics">
              <div><span>Open</span><strong>{activeLead.open_tasks}</strong></div>
              <div><span>Due Soon</span><strong>{activeLead.due_soon_tasks}</strong></div>
              <div><span>Overdue</span><strong>{activeLead.overdue_tasks}</strong></div>
            </div>
          </div>

          {activeLead.children.map((m) => (
            <div
              key={m.id}
              className={`member-card marker-${m.status_color}`}
              onClick={() => onSelectMember(m)}
            >
              <div className="member-card-top">
                <div className="avatar-circle">{m.name.slice(0, 2).toUpperCase()}</div>
                <div className="member-info">
                  <strong>{m.name}</strong>
                  <span className="role-tag">{m.role.replace("_", " ")}</span>
                </div>
                <span className={`status-pill pill-${m.status_color}`}>{m.status_label}</span>
              </div>
              <div className="member-metrics">
                <div><span>Open</span><strong>{m.open_tasks}</strong></div>
                <div><span>Due Soon</span><strong>{m.due_soon_tasks}</strong></div>
                <div><span>Overdue</span><strong>{m.overdue_tasks}</strong></div>
              </div>
            </div>
          ))}
        </div>
      </section>
    );
  }

  // Consultant / Associate landing view (no lead subtrees visible)
  if (!leads.length && rootNode) {
    return (
      <section className="landing-wrap">
        <div className="hero-banner">
          <div>
            <h2>Welcome, {rootNode.name}</h2>
            <p className="muted">{rootNode.role.replace("_", " ")} • {rootNode.team_name || "Practice"}</p>
          </div>
          <button type="button" className="btn-primary-sm" onClick={onOpenMyTasks}>
            Open My Tasks →
          </button>
        </div>
        <div className="member-grid">
          <div className={`member-card marker-${rootNode.status_color}`} onClick={() => onSelectMember(rootNode)}>
            <div className="member-card-top">
              <div className="avatar-circle">{rootNode.name.slice(0, 2).toUpperCase()}</div>
              <div className="member-info">
                <strong>{rootNode.name}</strong>
                <span className="role-tag">{rootNode.role.replace("_", " ")}</span>
              </div>
              <span className={`status-pill pill-${rootNode.status_color}`}>{rootNode.status_label}</span>
            </div>
            <div className="member-metrics">
              <div><span>Open</span><strong>{rootNode.open_tasks}</strong></div>
              <div><span>Due Soon</span><strong>{rootNode.due_soon_tasks}</strong></div>
              <div><span>Overdue</span><strong>{rootNode.overdue_tasks}</strong></div>
            </div>
          </div>
        </div>
      </section>
    );
  }

  // Practice-wide Technologies Landing Page
  const rootRollup = rootNode?.rollup || {};
  const totalMembers = leads.reduce((sum, l) => sum + 1 + (l.children?.length || 0), 0);
  const overallOnTime =
    rootRollup.on_time_pct === null || rootRollup.on_time_pct === undefined
      ? "—"
      : `${rootRollup.on_time_pct}%`;

  return (
    <section className="landing-wrap">
      <div className="hero-banner">
        <div>
          <h1>Data &amp; AI Practice Highlights</h1>
          <p className="muted">
            {rootNode ? `${rootNode.name} (${rootNode.role.replace("_", " ")})` : "Practice Overview"} •{" "}
            {leads.length} Technologies • {totalMembers} Members
          </p>
        </div>
        <div className="hero-stats">
          <div className="hero-stat">
            <span>On-Time Rate</span>
            <strong>{overallOnTime}</strong>
          </div>
          <div className="hero-stat">
            <span>Completed</span>
            <strong>{rootRollup.approved_completions ?? 0}</strong>
          </div>
          <div className="hero-stat">
            <span>Overdue</span>
            <strong className={rootNode?.overdue_tasks > 0 ? "text-red" : ""}>
              {rootNode?.overdue_tasks ?? 0}
            </strong>
          </div>
        </div>
      </div>

      <div className="section-heading">
        <h2>Technologies</h2>
        <span className="muted">Select a technology card to open its Lead Dashboard</span>
      </div>

      <div className="tech-grid">
        {leads.map((lead) => {
          const r = lead.rollup || {};
          const pct = r.on_time_pct === null || r.on_time_pct === undefined ? "—" : `${r.on_time_pct}%`;
          return (
            <div
              key={lead.id}
              className={`tech-card marker-${lead.status_color}`}
              onClick={() => setSelectedTeamId(lead.id)}
            >
              <div className="tech-card-top">
                <div>
                  <h3>{lead.team_name || "Technology"}</h3>
                  <p className="muted">Lead: <strong>{lead.name}</strong> • {lead.children.length} members</p>
                </div>
                <span className={`status-pill pill-${lead.status_color}`}>{lead.status_label}</span>
              </div>

              <div className="tech-highlights">
                <div className="hl-box">
                  <span>Open</span>
                  <strong>{lead.open_tasks}</strong>
                </div>
                <div className="hl-box">
                  <span>Overdue</span>
                  <strong className={lead.overdue_tasks > 0 ? "text-red" : ""}>{lead.overdue_tasks}</strong>
                </div>
                <div className="hl-box">
                  <span>On-Time</span>
                  <strong>{pct}</strong>
                </div>
                <div className="hl-box">
                  <span>Done</span>
                  <strong>{r.approved_completions ?? 0}</strong>
                </div>
              </div>

              <div className="tech-card-footer">
                <span>Certs: {r.certifications ?? 0} • POCs: {r.pocs ?? 0}</span>
                <span className="cta-link">Open Dashboard →</span>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
