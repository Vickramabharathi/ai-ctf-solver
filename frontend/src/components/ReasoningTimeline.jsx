import React from "react";
import { MessageSquare, AlertTriangle, Wrench } from "lucide-react";

export default function ReasoningTimeline({ reasonings = [] }) {
  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <MessageSquare className="w-4 h-4 text-cyan-400" />
          Explainable Reasoning Timeline
        </h2>
        <span className="text-xs text-slate-400">{reasonings.length} Specialist Submissions</span>
      </div>

      <div className="space-y-4 border-l-2 border-slate-800 pl-4 ml-2">
        {reasonings.map((item) => (
          <div key={item.agent_name} className="relative bg-slate-950/70 border border-slate-800 rounded-lg p-4">
            <span className="absolute -left-[25px] top-5 w-3 h-3 rounded-full bg-cyan-500 ring-4 ring-slate-950" />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-semibold text-sm text-slate-100">{item.agent_name}</span>
                <span className="ml-2 text-xs px-2 py-0.5 rounded bg-slate-800 text-cyan-300">
                  {item.domain}
                </span>
              </div>
              <div className="flex items-center gap-3 text-xs text-slate-400">
                <span>Confidence: <strong className="text-emerald-300">{Math.round(item.confidence * 100)}%</strong></span>
                <span>Success Est: <strong>{Math.round(item.estimated_success * 100)}%</strong></span>
                <span>{item.latency_ms} ms</span>
              </div>
            </div>

            <p className="mt-2 text-sm text-slate-300 leading-relaxed">{item.reasoning}</p>

            {item.supporting_evidence?.length > 0 && (
              <div className="mt-3">
                <p className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold">
                  Supporting Evidence
                </p>
                <ul className="mt-1 list-disc list-inside text-xs text-slate-300 space-y-0.5">
                  {item.supporting_evidence.map((ev, idx) => (
                    <li key={idx}>{ev}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-800/80">
              <div className="flex items-center gap-1.5 flex-wrap">
                <Wrench className="w-3.5 h-3.5 text-slate-400" />
                {item.recommended_tools?.map((t) => (
                  <span key={t} className="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-200">
                    {t}
                  </span>
                ))}
              </div>
              <span className="text-xs text-cyan-400">Next: {item.next_action}</span>
            </div>

            {item.warnings?.length > 0 && (
              <div className="mt-2 flex items-start gap-2 text-xs text-amber-300 bg-amber-950/30 border border-amber-800/40 rounded p-2">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <div>{item.warnings.join(" | ")}</div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
