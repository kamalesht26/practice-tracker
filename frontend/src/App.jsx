import React, { useEffect, useState } from "react";
import { API_BASE, apiFetch, getToken, setToken } from "./api";
import AdminPanel from "./components/AdminPanel";
import MobileTreeList from "./components/MobileTreeList";
import MyTasks from "./components/MyTasks";
import NodeDrawer from "./components/NodeDrawer";
import ReviewQueue from "./components/ReviewQueue";
import TechLanding from "./components/TechLanding";
import TreeMap from "./components/TreeMap";

export default function App() {
  const [user, setUser] = useState(null);
  const [tree, setTree] = useState([]);
  const [devUsers, setDevUsers] = useState([]);
  const [selectedEmail, setSelectedEmail] = useState("");
  const [selectedNode, setSelectedNode] = useState(null);
  const [query, setQuery] = useState("");
  const [zoom, setZoom] = useState(1);
  const [tab, setTab] = useState("home");
  const [error, setError] = useState("");

  const loadApp = async () => {
    try {
      const data = await apiFetch("/api/tree");
      setUser(data.viewer);
      setTree(data.tree);
      setError("");
    } catch (err) {
      setError(err.message);
      setUser(null);
    }
  };

  useEffect(() => {
    if (window.location.hash.startsWith("#token=")) {
      setToken(window.location.hash.slice("#token=".length));
      window.location.hash = "";
    }
    if (getToken()) {
      loadApp();
    } else {
      apiFetch("/api/auth/dev-users")
        .then((list) => {
          setDevUsers(list);
          if (list.length) setSelectedEmail(list[0].email);
        })
        .catch(() => {});
    }
  }, []);

  const handleDevLogin = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/auth/dev-login", {
        method: "POST",
        body: JSON.stringify({ email: selectedEmail }),
      });
      setToken(res.access_token);
      await loadApp();
    } catch (err) {
      setError(err.message);
    }
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    setTree([]);
    setSelectedNode(null);
  };

  if (!user) {
    return (
      <main className="login-box">
        <h1>Practice Tracker</h1>
        <p className="muted">Sign in with Microsoft 365 or choose a dummy account for local testing.</p>
        <a className="btn-primary" href={`${API_BASE}/api/auth/entra/login`}>
          Sign in with Microsoft Entra ID
        </a>
        {devUsers.length > 0 && (
          <form onSubmit={handleDevLogin} className="dev-login">
            <label>Dev Dummy Account:</label>
            <select value={selectedEmail} onChange={(e) => setSelectedEmail(e.target.value)}>
              {devUsers.map((u) => (
                <option key={u.id} value={u.email}>
                  {u.full_name} ({u.role}{u.team_name ? ` - ${u.team_name}` : ""})
                </option>
              ))}
            </select>
            <button type="submit">Sign in (Dev)</button>
          </form>
        )}
        {error && <p className="error-box">{error}</p>}
      </main>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <strong>Practice Tracker</strong>
          <span className="muted"> • {user.full_name} ({user.role})</span>
        </div>
        <div className="topbar-actions">
          <button type="button" className={tab === "home" ? "nav-active" : ""} onClick={() => { setTab("home"); loadApp(); }}>Technologies</button>
          <button type="button" className={tab === "tree" ? "nav-active" : ""} onClick={() => { setTab("tree"); loadApp(); }}>Tree Map</button>
          {user.role !== "admin" && (
            <button type="button" className={tab === "my-tasks" ? "nav-active" : ""} onClick={() => setTab("my-tasks")}>My Tasks</button>
          )}
          {(["vp", "practice_head", "lead"].includes(user.role) || (user.role === "senior_consultant" && user.can_assign_review)) && (
            <button type="button" className={tab === "review" ? "nav-active" : ""} onClick={() => setTab("review")}>Assign &amp; Review</button>
          )}
          {user.role === "admin" && (
            <button type="button" className={tab === "admin" ? "nav-active" : ""} onClick={() => setTab("admin")}>Admin</button>
          )}
          <button type="button" onClick={logout}>Sign Out</button>
        </div>
      </header>

      {tab === "admin" ? (
        <AdminPanel />
      ) : tab === "my-tasks" ? (
        <MyTasks onDataChanged={loadApp} />
      ) : tab === "review" ? (
        <ReviewQueue user={user} onDataChanged={loadApp} />
      ) : tab === "home" ? (
        <>
          <TechLanding
            tree={tree}
            onSelectMember={setSelectedNode}
            onOpenMyTasks={() => setTab("my-tasks")}
          />
          <NodeDrawer node={selectedNode} onClose={() => setSelectedNode(null)} />
        </>
      ) : (
        <>
          <div className="toolbar">
            <input
              type="search"
              placeholder="Search name, role, or team..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <div className="zoom-controls">
              <button type="button" onClick={() => setZoom((z) => Math.max(0.6, +(z - 0.1).toFixed(1)))}>−</button>
              <span>{Math.round(zoom * 100)}%</span>
              <button type="button" onClick={() => setZoom((z) => Math.min(1.4, +(z + 0.1).toFixed(1)))}>+</button>
              <button type="button" onClick={() => setZoom(1)}>Reset</button>
            </div>
          </div>
          <div className="desktop-only">
            <TreeMap tree={tree} query={query} zoom={zoom} onSelect={setSelectedNode} />
          </div>
          <div className="mobile-only">
            <MobileTreeList tree={tree} query={query} onSelect={setSelectedNode} />
          </div>
          <NodeDrawer node={selectedNode} onClose={() => setSelectedNode(null)} />
        </>
      )}
    </div>
  );
}
