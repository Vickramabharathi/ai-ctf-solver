import React from "react";
import { BarChart3 } from "lucide-react";

export default function AgentConfidenceGraph({ assessments = [] }) {
  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <BarChart3 className="w-4 h-4 text-cyan-400" />
          Agent Confidence & Grounding Comparison Graph
        </h2>
        <span className="text-xs text-slate-400">Raw vs. Calibrated Score</span>
      </div>

      <div className="space-y-3">
        {assessments.map((item) => {
          const rawPct = Math.round(item.raw_confidence * 100);
          const calPct = Math.round(item.calibrated_confidence * 100);
          return (
            <div key={item.agent_name} className="space-y-1.5 bg-slate-950/60 p-3 rounded-lg border border-slate-800/70">
              <div className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-slate-100">{item.agent_name}</span>
                  {item.is_selected && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                      WINNER
                    </span>
                  )}
                </div>
                <div className="text-slate-400 space-x-3">
                  <span>Raw: {rawPct}%</span>
                  <span className="text-cyan-300 font-semibold">Calibrated: {calPct}%</span>
                  <span>Evidence Wt: {Math.round(item.evidence_weight * 100)}%</span>
                </div>
              </div>
              <div className="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden flex">
                <div
                  className={`h-full transition-all duration-500 ${
                    item.is_selected ? "bg-emerald-500" : "bg-cyan-500"
                  }`}
                  style={{ width: `${calPct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
