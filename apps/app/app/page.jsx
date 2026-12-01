"use client";

import { useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, options);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status}: ${detail.slice(0, 200)}`);
  }
  if (response.status === 204) return null;
  return response.json();
}

export default function WorkspacePage() {
  const [clientName, setClientName] = useState("");
  const [gstin, setGstin] = useState("");
  const [fp, setFp] = useState("112025");
  const [periodId, setPeriodId] = useState("");
  const [items, setItems] = useState([]);
  const [items2b, setItems2b] = useState(null);
  const [planned, setPlanned] = useState("");
  const [claim, setClaim] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(label, work) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const result = await work();
      setMessage(label);
      return result;
    } catch (problem) {
      setError(problem.message);
      return null;
    } finally {
      setBusy(false);
    }
  }

  const createPeriod = (event) => {
    event.preventDefault();
    return run("Period created.", async () => {
      const client = await api("/api/clients", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: clientName }),
      });
      const g = await api(`/api/clients/${client.id}/gstins`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ gstin }),
      });
      const period = await api(`/api/gstins/${g.id}/periods`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fp }),
      });
      setPeriodId(period.id);
      return period.id;
    });
  };

  const upload = (kind) => async (event) => {
    event.preventDefault();
    const file = event.target.elements.file.files[0];
    if (!file || !periodId) return;
    const form = new FormData();
    form.append("file", file);
    return run(`Uploaded ${kind}: parsing done.`, () =>
      api(`/api/periods/${periodId}/uploads?kind=${kind}`, { method: "POST", body: form }),
    );
  };

  const matchNow = () =>
    run("Match complete.", async () => {
      const result = await api(`/api/periods/${periodId}/match-runs`, { method: "POST" });
      setItems2b(result);
      setItems(await api(`/api/periods/${periodId}/items`));
      return result;
    });

  const loadItems = () =>
    run("Items loaded.", async () => {
      setItems(await api(`/api/periods/${periodId}/items`));
    });

  const updateItem = (item) => async (event) => {
    event.preventDefault();
    const status = event.target.elements.status.value;
    const owner = event.target.elements.owner.value;
    return run("Item updated.", async () => {
      await api(`/api/items/${item.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status, owner }),
      });
      setItems(await api(`/api/periods/${periodId}/items`));
    });
  };

  const checkClaim = (event) => {
    event.preventDefault();
    return run("Claim checked.", async () => {
      const result = await api(`/api/periods/${periodId}/claims/check`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ planned_credit: Number(planned) }),
      });
      setClaim(result);
      return result;
    });
  };

  return (
    <>
      <h1>Workspace</h1>
      <p className="muted">
        No sign-in yet. This page talks to the API at <code>{API}</code>.
      </p>

      {message && <p className="notice" role="status">{message}</p>}
      {error && <p className="error" role="alert">{error}</p>}

      <form onSubmit={createPeriod}>
        <fieldset>
          <legend>1. Client and period</legend>
          <label htmlFor="clientName">Client name</label>
          <input id="clientName" value={clientName} onChange={(e) => setClientName(e.target.value)} required />
          <label htmlFor="gstin">GSTIN</label>
          <input id="gstin" value={gstin} onChange={(e) => setGstin(e.target.value)} required />
          <label htmlFor="fp">Return period (MMYYYY)</label>
          <input id="fp" value={fp} onChange={(e) => setFp(e.target.value)} required />
          <button type="submit" disabled={busy}>Create period</button>
          {periodId && <p className="muted">Period id: <code>{periodId}</code></p>}
        </fieldset>
      </form>

      <form onSubmit={upload("2b")}>
        <fieldset>
          <legend>2. Upload GSTR-2B JSON</legend>
          <label htmlFor="file-2b">GSTR-2B file</label>
          <input id="file-2b" name="file" type="file" accept=".json" disabled={!periodId} />
          <button type="submit" disabled={!periodId || busy}>Upload 2B</button>
        </fieldset>
      </form>

      <form onSubmit={upload("books")}>
        <fieldset>
          <legend>3. Upload purchase register</legend>
          <label htmlFor="file-books">Purchase register (.xlsx or .csv)</label>
          <input id="file-books" name="file" type="file" accept=".xlsx,.csv" disabled={!periodId} />
          <button type="submit" disabled={!periodId || busy}>Upload register</button>
        </fieldset>
      </form>

      <fieldset>
        <legend>4. Match</legend>
        <button type="button" onClick={matchNow} disabled={!periodId || busy}>Run match</button>{" "}
        <button type="button" className="secondary" onClick={loadItems} disabled={!periodId || busy}>Reload items</button>
        {items2b && (
          <p className="muted">
            Decisions: {items2b.decisions} · review queue: {items2b.review_queue} · items: {items2b.items}
          </p>
        )}
      </fieldset>

      <h2>Mismatch items ({items.length})</h2>
      {items.length === 0 ? (
        <p className="muted">Run a match to see items.</p>
      ) : (
        <table>
          <thead>
            <tr><th>Bucket</th><th>Status</th><th>Owner</th><th>Due</th><th>Update</th></tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td>{item.bucket}</td>
                <td>{item.status}</td>
                <td>{item.owner || "—"}</td>
                <td>{item.due_date || "—"}</td>
                <td>
                  <form onSubmit={updateItem(item)}>
                    <label htmlFor={`status-${item.id}`}>Status</label>
                    <input id={`status-${item.id}`} name="status" defaultValue={item.status} />
                    <label htmlFor={`owner-${item.id}`}>Owner</label>
                    <input id={`owner-${item.id}`} name="owner" defaultValue={item.owner || ""} />
                    <button type="submit" disabled={busy}>Save</button>
                  </form>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <form onSubmit={checkClaim}>
        <fieldset>
          <legend>5. Pre-filing check</legend>
          <label htmlFor="planned">Planned credit claim</label>
          <input id="planned" inputMode="decimal" value={planned} onChange={(e) => setPlanned(e.target.value)} />
          <button type="submit" disabled={!periodId || busy}>Check</button>
          {claim && (
            <p className={claim.warning ? "error" : "notice"}>
              Safe amount supported by 2B: {claim.safe_amount}.{" "}
              {claim.warning || "Planned credit is within the 2B amount."}
            </p>
          )}
        </fieldset>
      </form>
    </>
  );
}
