import React from "react";
import { ListChecks, ShieldAlert, Clock, Layers } from "lucide-react";

export default function PlannerView({ plan }) {
  if (!plan) {
    return (
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 text-sm text-slate-400">
        No solving plan generated yet.
      </div>
    );
  }

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <ListChecks className="w-4 h-4 text-cyan-400" />
          Autonomous Solving Plan & Tool Order
        </h2>
        <div className="flex items-center gap-3 text-xs">
          <span className="flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 text-slate-200">
            <Clock className="w-3.5 h-3.5 text-amber-400" />
            ETA: {plan.estimated_time_minutes} min
          </span>
          <span className="flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 text-cyan-300">
            <Layers className="w-3.5 h-3.5 text-cyan-400" />
            Complexity: {plan.estimated_complexity}
          </span>
        </div>
      </div>

      {/* Safety Boundary Banner */}
      <div className="flex items-center gap-2 text-xs bg-cyan-950/30 border border-cyan-800/50 text-cyan-200 rounded-lg p-3">
        <ShieldAlert className="w-4 h-4 shrink-0 text-cyan-400" />
        <span>{plan.safety_boundary}</span>
      </div>

      {/* Ordered Solving Steps */}
      <div className="space-y-3">
        {plan.steps?.map((step) => (
          <div
            key={step.step_number}
            className="bg-slate-950/70 border border-slate-800 rounded-lg p-4 flex items-start justify-between gap-4"
          >
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-cyan-600/30 border border-cyan-500/40 text-cyan-300 text-xs font-bold flex items-center justify-center">
                  {step.step_number}
                </span>
                <h3 className="text-sm font-semibold text-slate-100">{step.title}</h3>
                <span className="text-[10px] uppercase px-2 py-0.5 rounded bg-slate-800 text-amber-300">
                  {step.priority}
                </span>
              </div>
              <p className="text-xs text-slate-300 pl-8">{step.description}</p>
            </div>
            <span className="shrink-0 text-xs px-2.5 py-1 rounded bg-slate-800 text-emerald-300 font-mono">
              {step.tool}
            </span>
          </div>
        ))}
      </div>

      {/* Tool Sequence & Fallback Strategies */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-slate-950/60 border border-slate-800 rounded-lg p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Recommended Tool Order
          </h4>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {plan.tool_order?.map((t, idx) => (
              <span key={t} className="text-xs px-2 py-1 rounded bg-slate-800 text-slate-200">
                {idx + 1}. {t}
              </span>
            ))}
          </div>
        </div>

        <div className="bg-slate-950/60 border border-slate-800 rounded-lg p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Fallback Strategies
          </h4>
          <ul className="mt-2 list-disc list-inside text-xs text-slate-300 space-y-1">
            {plan.fallback_strategies?.map((fb, idx) => (
              <li key={idx}>{fb}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
