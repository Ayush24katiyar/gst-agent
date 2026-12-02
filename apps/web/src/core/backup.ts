/** Workspace backup and restore — the data lives only in this browser. */

import * as repo from "@/core/repo";
import { getSession } from "@/core/session";
import type { WorkspaceBackup } from "@/core/types";

function downloadJson(payload: unknown, filename: string): void {
  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export async function downloadWorkspace(): Promise<void> {
  const [backup, session] = [await repo.exportWorkspace(), getSession()];
  downloadJson(
    { ...backup, session },
    `gst-agent-workspace-${new Date().toISOString().slice(0, 10)}.json`,
  );
}

export async function restoreWorkspace(file: File): Promise<void> {
  const parsed = JSON.parse(await file.text()) as WorkspaceBackup;
  if (!parsed || parsed.version !== 1 || typeof parsed.stores !== "object") {
    throw new Error("This file is not a GST workspace backup.");
  }
  await repo.importWorkspace(parsed);
}
