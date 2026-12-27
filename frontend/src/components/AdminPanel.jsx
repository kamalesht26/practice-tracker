import React, { useEffect, useState } from "react";
import { apiFetch } from "../api";

export default function AdminPanel() {
  const [users, setUsers] = useState([]);
  const [csvFile, setCsvFile] = useState(null);
  const [statusMsg, setStatusMsg] = useState("");

  const loadUsers = () => {
    apiFetch("/api/admin/users")
      .then(setUsers)
      .catch((e) => setStatusMsg(e.message));
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const handleCsvUpload = async (e) => {
    e.preventDefault();
    if (!csvFile) return;
    const form = new FormData();
    form.append("file", csvFile);
    try {
      const res = await apiFetch("/api/admin/users/import-csv", { method: "POST", body: form });
      setStatusMsg(`Imported ${res.imported} users successfully.`);
      loadUsers();
    } catch (err) {
      setStatusMsg(`Import error: ${err.message}`);
    }
  };

  return (
    <section className="admin-panel">
      <h3>Admin: Users & CSV Import</h3>
      <form onSubmit={handleCsvUpload} className="csv-form">
        <input type="file" accept=".csv" onChange={(e) => setCsvFile(e.target.files[0])} />
        <button type="submit">Upload Users CSV</button>
      </form>
      <p className="muted">Expected headers: <code>email,full_name,role,team,manager_email</code></p>
      {statusMsg && <p className="status-msg">{statusMsg}</p>}
      <table className="admin-table">
        <thead>
          <tr><th>Name</th><th>Email</th><th>Role</th><th>Team</th><th>Manager</th></tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}>
              <td>{u.full_name}</td>
              <td>{u.email}</td>
              <td>{u.role}</td>
              <td>{u.team_name || "-"}</td>
              <td>{u.manager_email || "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
