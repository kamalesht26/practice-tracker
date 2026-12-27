import React, { useState } from "react";

function formatRollup(rollup) {
  if (!rollup) return null;
  const pct = rollup.on_time_pct === null || rollup.on_time_pct === undefined ? "-" : `${rollup.on_time_pct}%`;
  return (
    <div className="rollup-grid">
      <span>Done: <strong>{rollup.approved_completions}</strong></span>
      <span>On-Time: <strong>{pct}</strong></span>
      <span>Certs: <strong>{rollup.certifications}</strong></span>
      <span>POCs: <strong>{rollup.pocs}</strong></span>
      <span>Bootcamps: <strong>{rollup.bootcamps}</strong></span>
      <span>Apprec.: <strong>{rollup.appreciations}</strong></span>
    </div>
  );
}

function matchesSearch(node, query) {
  if (!query) return true;
  const q = query.toLowerCase();
  const selfMatch =
    node.name.toLowerCase().includes(q) ||
    node.role.toLowerCase().includes(q) ||
    (node.team_name || "").toLowerCase().includes(q);
  return selfMatch || node.children.some((c) => matchesSearch(c, query));
}

function TreeNode({ node, query, onSelect }) {
  const [expanded, setExpanded] = useState(true);
  const visibleChildren = node.children.filter((c) => matchesSearch(c, query));

  if (!matchesSearch(node, query)) return null;

  return (
    <li className="tree-branch">
      <div className={`tree-card marker-${node.status_color}`} onClick={() => onSelect(node)}>
        <div className="card-header">
          <span className={`dot dot-${node.status_color}`} />
          <span className="node-name">{node.name}</span>
          <span className={`status-pill pill-${node.status_color}`}>{node.status_label}</span>
        </div>
        <div className="node-meta">
          <span>{node.role.replace("_", " ")}</span>
          {node.team_name && <span> • {node.team_name}</span>}
        </div>
        <div className="node-counts">
          <span>Open: <strong>{node.open_tasks}</strong></span>
          <span>Overdue: <strong>{node.overdue_tasks}</strong></span>
        </div>
        {formatRollup(node.rollup)}
        {node.children.length > 0 && (
          <button
            type="button"
            className="collapse-btn"
            onClick={(e) => {
              e.stopPropagation();
              setExpanded(!expanded);
            }}
          >
            {expanded ? `− Collapse (${node.children.length})` : `+ Expand (${node.children.length})`}
          </button>
        )}
      </div>

      {expanded && visibleChildren.length > 0 && (
        <ul className="tree-children">
          {visibleChildren.map((child) => (
            <TreeNode key={child.id} node={child} query={query} onSelect={onSelect} />
          ))}
        </ul>
      )}
    </li>
  );
}

export default function TreeMap({ tree, query, zoom, onSelect }) {
  if (!tree.length) return <p className="empty-state">No hierarchy nodes visible for your role.</p>;
  return (
    <div className="tree-canvas">
      <ul className="tree-root" style={{ transform: `scale(${zoom})`, transformOrigin: "top left" }}>
        {tree.map((root) => (
          <TreeNode key={root.id} node={root} query={query} onSelect={onSelect} />
        ))}
      </ul>
    </div>
  );
}
