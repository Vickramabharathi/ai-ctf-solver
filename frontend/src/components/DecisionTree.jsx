import React from "react";
import { GitFork, CheckCircle2 } from "lucide-react";

export default function DecisionTree({ judgeDecision }) {
  if (!judgeDecision) {
    return (
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 text-sm text-slate-400">
        No Judge Decision available yet. Run a collaborative reasoning session.
      </div>
    );
  }

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-5">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <GitFork className="w-4 h-4 text-cyan-400" />
          Judge Arbitration & Collaborative Decision Tree
        </h2>
        <span className="text-xs px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
          Consensus: {judgeDecision.selected_agent} ({Math.round(judgeDecision.final_confidence * 100)}%)
        </span>
      </div>

      {/* Conflict Resolution & Rationale */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-slate-950/70 border border-slate-800 rounded-lg p-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Conflict Resolution
          </h3>
          <p className="mt-2 text-sm text-slate-200">{judgeDecision.conflict_resolution}</p>
        </div>
        <div className="bg-slate-950/70 border border-slate-800 rounded-lg p-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Selection Rationale
          </h3>
          <p className="mt-2 text-sm text-slate-200">{judgeDecision.rationale}</p>
        </div>
      </div>

      {/* Decision Matrix Tree */}
      <div className="space-y-2">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Cross-Agent Evaluation Matrix
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {judgeDecision.comparison_matrix?.map((node) => {
            const selected = node.agent === judgeDecision.selected_agent;
            return (
              <div
                key={node.agent}
                className={`p-3 rounded-lg border flex items-start gap-3 ${
                  selected
                    ? "bg-emerald-950/25 border-emerald-500/50"
                    : "bg-slate-950/60 border-slate-800"
                }`}
              >
                <CheckCircle2
                  className={`w-4 h-4 shrink-0 mt-0.5 ${
                    selected ? "text-emerald-400" : "text-slate-600"
                  }`}
                />
                <div className="text-xs space-y-1">
                  <div className="font-semibold text-slate-100">
                    {node.agent} <span className="text-slate-400">({node.domain})</span>
                  </div>
                  <p className="text-slate-300">{node.verdict_note}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
