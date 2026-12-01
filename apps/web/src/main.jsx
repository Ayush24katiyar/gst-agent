import React, { useState } from "react";
import { createRoot } from "react-dom/client";

const API = "http://localhost:8000";

async function jsonRequest(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

function App() {
  const [name, setName] = useState("");
  const [gstin, setGstin] = useState("");
  const [fp, setFp] = useState("112025");
  const [periodId, setPeriodId] = useState("");
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  async function createPeriod(event) {
    event.preventDefault();
    setError("");
    try {
      const client = await jsonRequest("/api/clients", {
        method: "POST", body: JSON.stringify({ name }),
      });
      const g = await jsonRequest(`/api/clients/${client.id}/gstins`, {
        method: "POST", body: JSON.stringify({ gstin }),
      });
      const period = await jsonRequest(`/api/gstins/${g.id}/periods`, {
        method: "POST", body: JSON.stringify({ fp }),
      });
      setPeriodId(period.id);
    } catch (e) {
      setError(e.message);
    }
  }

  async function loadItems(event) {
    event.preventDefault();
    setError("");
    try {
      setItems(await jsonRequest(`/api/periods/${periodId}/items`));
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <main>
      <h1>GST ITC Resolution Workspace</h1>
      <p>No login yet — sign-in and sign-out will be added later.</p>

      <form onSubmit={createPeriod}>
        <h2>New client period</h2>
        <input placeholder="Client name" value={name} onChange={(e) => setName(e.target.value)} />
        <input placeholder="GSTIN" value={gstin} onChange={(e) => setGstin(e.target.value)} />
        <input placeholder="Return period (MMYYYY)" value={fp} onChange={(e) => setFp(e.target.value)} />
        <button type="submit">Create</button>
      </form>

      <form onSubmit={loadItems}>
        <h2>Mismatch items</h2>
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
