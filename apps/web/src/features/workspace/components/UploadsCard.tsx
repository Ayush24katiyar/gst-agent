import { useRef, useState } from "react";
import { ClipboardCheck, CloudUpload, FileSpreadsheet, FileJson } from "lucide-react";
import { useSummary, useUpload } from "@/features/workspace/hooks";
import { formatDateTime, formatNumber } from "@/core/format";
import { cn } from "@/core/utils";
import type { UploadRow } from "@/core/types";
import { Alert } from "@/shared/ui/feedback";

type UploadKind = "2b" | "books" | "ims";

export function UploadsCard({ periodId }: { periodId: string }) {
  const { data: summary, refetch } = useSummary(periodId);
  const upload = useUpload();
  const [busy, setBusy] = useState<UploadKind | null>(null);
  const [error, setError] = useState<string | null>(null);
  const input2b = useRef<HTMLInputElement>(null);
  const inputBooks = useRef<HTMLInputElement>(null);
  const inputIms = useRef<HTMLInputElement>(null);

  async function handle(kind: UploadKind, file: File | undefined) {
    if (!file) return;
    setError(null);
    setBusy(kind);
    try {
      await upload.mutateAsync({ periodId, kind, file });
      await refetch();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
      if (kind === "2b" && input2b.current) input2b.current.value = "";
      if (kind === "books" && inputBooks.current) inputBooks.current.value = "";
      if (kind === "ims" && inputIms.current) inputIms.current.value = "";
    }
  }

  const uploads = summary?.uploads ?? [];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Dropzone
          title="GSTR-2B"
          hint="JSON download from the portal"
          icon={<FileJson className="h-5 w-5" />}
          accept=".json,application/json"
          inputRef={input2b}
          busy={busy === "2b"}
          onFile={(f) => handle("2b", f)}
          onClick={() => input2b.current?.click()}
        />
        <Dropzone
          title="Purchase register"
          hint="CSV or XLSX"
          icon={<FileSpreadsheet className="h-5 w-5" />}
          accept=".csv,.xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          inputRef={inputBooks}
          busy={busy === "books"}
          onFile={(f) => handle("books", f)}
          onClick={() => inputBooks.current?.click()}
        />
        <Dropzone
          title="IMS download"
          hint="Excel/CSV/JSON from IMS"
          icon={<ClipboardCheck className="h-5 w-5" />}
          accept=".csv,.xlsx,.json,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/json"
          inputRef={inputIms}
          busy={busy === "ims"}
          onFile={(f) => handle("ims", f)}
          onClick={() => inputIms.current?.click()}
        />
      </div>

      {error && <Alert variant="danger" title="Upload failed">{error}</Alert>}

      {uploads.length > 0 && (
        <div className="overflow-hidden rounded-lg border border-slate-200">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Kind</th>
                <th className="px-3 py-2">File</th>
                <th className="px-3 py-2 text-right">Rows</th>
                <th className="px-3 py-2">Uploaded</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {uploads.map((u) => (
                <UploadRowLine key={u.id} upload={u} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const KIND_STYLES: Record<UploadRow["kind"], { label: string; className: string }> = {
  "2b": { label: "2B", className: "bg-brand-50 text-brand-700 ring-brand-200" },
  books: { label: "Books", className: "bg-slate-100 text-slate-600 ring-slate-200" },
  ims: { label: "IMS", className: "bg-sky-50 text-sky-700 ring-sky-200" },
};

function UploadRowLine({ upload }: { upload: UploadRow }) {
  const style = KIND_STYLES[upload.kind] ?? KIND_STYLES.books;
  return (
    <tr>
      <td className="px-3 py-2">
        <span
          className={cn(
            "inline-flex rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset",
            style.className,
          )}
        >
          {style.label}
        </span>
      </td>
      <td className="max-w-md truncate px-3 py-2 text-slate-700">{upload.filename}</td>
      <td className="px-3 py-2 text-right tnum">{formatNumber(upload.records)}</td>
      <td className="px-3 py-2 text-slate-500">{formatDateTime(upload.uploaded_at)}</td>
    </tr>
  );
}

function Dropzone({
  title,
  hint,
  icon,
  accept,
  inputRef,
  busy,
  onFile,
  onClick,
}: {
  title: string;
  hint: string;
  icon: React.ReactNode;
  accept: string;
  inputRef: React.RefObject<HTMLInputElement>;
  busy: boolean;
  onFile: (file: File | undefined) => void;
  onClick: () => void;
}) {
  return (
    <div>
      <button
        type="button"
        onClick={onClick}
        className={cn(
          "flex w-full flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed px-4 py-6 text-center transition",
          busy
            ? "border-brand-300 bg-brand-50"
            : "border-slate-200 bg-slate-50 hover:border-brand-300 hover:bg-brand-50/50",
        )}
      >
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-white text-brand-600 shadow-sm">
          {busy ? <CloudUpload className="h-5 w-5 animate-pulse" /> : icon}
        </span>
        <span className="text-sm font-medium text-slate-800">{title}</span>
        <span className="text-xs text-slate-400">{hint}</span>
      </button>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => onFile(e.target.files?.[0])}
      />
    </div>
  );
}
