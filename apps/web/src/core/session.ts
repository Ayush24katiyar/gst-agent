/**
 * Workspace session — kept in localStorage on the user's machine.
 *
 * There is no account and no server-side session: the identity here only names
 * the browser workspace (useful for backups and future multi-workspace support).
 */

export interface WorkspaceSession {
  id: string;
  name: string;
  created_at: string;
  last_opened_at: string;
}

const KEY = "gst-agent:session";

export function getSession(): WorkspaceSession {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as WorkspaceSession;
      const session: WorkspaceSession = {
        ...parsed,
        last_opened_at: new Date().toISOString(),
      };
      localStorage.setItem(KEY, JSON.stringify(session));
      return session;
    }
  } catch {
    /* corrupted session: start a fresh one */
  }
  const session: WorkspaceSession = {
    id: typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : `${Date.now().toString(16)}-${Math.random().toString(16).slice(2)}`,
    name: "My workspace",
    created_at: new Date().toISOString(),
    last_opened_at: new Date().toISOString(),
  };
  localStorage.setItem(KEY, JSON.stringify(session));
  return session;
}

export function renameSession(name: string): WorkspaceSession {
  const session = { ...getSession(), name };
  localStorage.setItem(KEY, JSON.stringify(session));
  return session;
}
