import { useSearchParams } from "react-router-dom";
import { api } from "../api";
import { useAsync } from "../hooks";
import { when } from "../format";
import type { Run } from "../types";

/** Resolves the run from ?run=, falling back to the newest one. */
export function useSelectedRun() {
  const [params, setParams] = useSearchParams();
  const runs = useAsync(api.runs, [], (r) => (r.some((x) => x.status === "running") ? 2000 : 0));
  const id = params.get("run") ?? runs.data?.[0]?.id ?? null;
  const select = (value: string) => setParams((p) => { p.set("run", value); p.delete("page"); return p; });
  return { runs, id, select };
}

export function RunPicker({ runs, value, onChange }: { runs: Run[]; value: string | null; onChange: (id: string) => void }) {
  if (!runs.length) return null;
  return (
    <div className="field"><label htmlFor="run">Analysis run</label>
      <select id="run" value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
        {runs.map((r) => (
          <option key={r.id} value={r.id}>{`${r.filename ?? r.id} · ${r.mode} · ${when(r.created_at)} · ${r.status}`}</option>))}
      </select></div>
  );
}
