import React, { useState } from "react";

function MobileNode({ node, depth, query, onSelect }) {
  const [open, setOpen] = useState(true);
  const q = query.toLowerCase();
  const selfMatch =
    !q ||
    node.name.toLowerCase().includes(q) ||
    node.role.toLowerCase().includes(q) ||
    (node.team_name || "").toLowerCase().includes(q);

  if (!selfMatch && !node.children.length) return null;

  return (
    <div style={{ marginLeft: depth * 14 }} className="mobile-node">
      <div className={`mobile-row marker-${node.status_color}`} onClick={() => onSelect(node)}>
        <div>
          <strong>{node.name}</strong> <small>({node.role.replace("_", " ")})</small>
          <div className="node-counts">
            <span>Open: {node.open_tasks}</span> • <span>Overdue: {node.overdue_tasks}</span> •{" "}
            <span className={`status-pill pill-${node.status_color}`}>{node.status_label}</span>
          </div>
        </div>
        {node.children.length > 0 && (
          <button
            type="button"
            className="collapse-btn"
            onClick={(e) => {
              e.stopPropagation();
              setOpen(!open);
            }}
          >
            {open ? "−" : "+"}
          </button>
        )}
      </div>
      {open &&
        node.children.map((c) => (
          <MobileNode key={c.id} node={c} depth={depth + 1} query={query} onSelect={onSelect} />
        ))}
    </div>
  );
}

export default function MobileTreeList({ tree, query, onSelect }) {
  return (
    <div className="mobile-list">
      {tree.map((root) => (
        <MobileNode key={root.id} node={root} depth={0} query={query} onSelect={onSelect} />
      ))}
    </div>
  );
}
