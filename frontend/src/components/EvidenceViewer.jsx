import React from "react";
import { FileSearch } from "lucide-react";

export default function EvidenceViewer({ reasonings = [], session }) {
  const uniqueEvidence = Array.from(
    new Set(reasonings.flatMap((r) => r.supporting_evidence || []))
  );

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <FileSearch className="w-4 h-4 text-cyan-400" />
          Grounded Evidence & Telemetry Viewer
        </h2>
        <span className="text-xs text-slate-400">{uniqueEvidence.length} Grounded Signals</span>
      </div>

      {uniqueEvidence.length === 0 ? (
        <p className="text-xs text-slate-400">
          No domain evidence artifacts matched in current challenge context.
        </p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {uniqueEvidence.map((ev, idx) => (
            <div
              key={idx}
              className="bg-slate-950/70 border border-slate-800 rounded-lg p-3 text-xs text-slate-200 font-mono"
            >
              {ev}
            </div>
          ))}
        </div>
      )}

      {session?.summary && (
        <div className="bg-slate-950/80 border border-slate-800 rounded-lg p-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
            Session Summary JSON
          </h3>
          <pre className="text-xs text-cyan-300 overflow-x-auto">
            {JSON.stringify(session.summary, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
