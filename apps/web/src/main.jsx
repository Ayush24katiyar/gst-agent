import React, { useState } from "react";
import { createRoot } from "react-dom/client";

const API = "http://localhost:8000";

function App() {
  const [token, setToken] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [periodId, setPeriodId] = useState("");
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  async function login(event) {
    event.preventDefault();
    setError("");
    const response = await fetch(`${API}/api/auth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!response.ok) return setError("Login failed");
    setToken((await response.json()).token);
  }

  async function loadItems(event) {
    event.preventDefault();
    setError("");
    const response = await fetch(`${API}/api/periods/${periodId}/items`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!response.ok) return setError("Could not load items");
    setItems(await response.json());
  }

  if (!token) {
    return (
      <form onSubmit={login}>
        <h1>GST ITC Resolution Workspace</h1>
        <input placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} />
        <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <button type="submit">Sign in</button>
        {error && <p role="alert">{error}</p>}
      </form>
    );
  }

  return (
    <main>
      <h1>Mismatch items</h1>
      <form onSubmit={loadItems}>
        <input placeholder="Period id" value={periodId} onChange={(e) => setPeriodId(e.target.value)} />
        <button type="submit">Load</button>
      </form>
      <table>
        <thead><tr><th>Bucket</th><th>Status</th><th>Owner</th><th>Due</th></tr></thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              <td>{item.bucket}</td><td>{item.status}</td>
              <td>{item.owner || ""}</td><td>{item.due_date || ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {error && <p role="alert">{error}</p>}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
