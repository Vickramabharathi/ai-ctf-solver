import React from "react";
import { Cpu, ShieldCheck, Clock, Coins, Sparkles } from "lucide-react";

export default function AgentDashboard({ session, agentsCatalog, onRunSession, isLoading }) {
  return (
    <div className="space-y-6">
      {/* Header Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs uppercase tracking-wider">
            <span>Selected Domain</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">
            {session?.primary_domain || "Pending"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs uppercase tracking-wider">
            <span>Final Confidence</span>
            <Sparkles className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-cyan-300">
            {session ? `${Math.round(session.final_confidence * 100)}%` : "--"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs uppercase tracking-wider">
            <span>Reasoning Latency</span>
            <Clock className="w-4 h-4 text-amber-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">
            {session ? `${session.total_latency_ms} ms` : "--"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs uppercase tracking-wider">
            <span>Total LLM Tokens</span>
            <Coins className="w-4 h-4 text-violet-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">
            {session ? session.total_tokens.toLocaleString() : "--"}
          </p>
        </div>
      </div>

      {/* Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-slate-900/70 border border-slate-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-semibold text-slate-100">
            Autonomous Cybersecurity Expert Panel (8 Specialist Agents)
          </h2>
          <p className="text-xs text-slate-400">
            LangGraph orchestrates independent domain agents in parallel before Judge arbitration and Planning.
          </p>
        </div>
        <button
          onClick={onRunSession}
          disabled={isLoading}
          className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-sm font-medium text-white transition"
        >
          {isLoading ? "Running Collaborative Reasoning..." : "Run Multi-Agent Reasoning"}
        </button>
      </div>

      {/* Registered Experts Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {agentsCatalog.map((agent) => {
          const isWinner = session?.summary?.selected_agent === agent.name;
          return (
            <div
              key={agent.name}
              className={`rounded-xl border p-4 transition ${
                isWinner
                  ? "bg-emerald-950/30 border-emerald-500/60"
                  : "bg-slate-900/80 border-slate-800"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Cpu className="w-4 h-4 text-cyan-400" />
                  <h3 className="font-semibold text-sm text-slate-100">{agent.name}</h3>
                </div>
                {isWinner && (
                  <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                    Selected
                  </span>
                )}
              </div>
              <p className="text-xs text-cyan-400 mt-1">{agent.domain}</p>
              <p className="text-xs text-slate-400 mt-2 line-clamp-2">{agent.description}</p>
              <div className="mt-3 flex flex-wrap gap-1">
                {agent.toolkit.slice(0, 4).map((tool) => (
                  <span
                    key={tool}
                    className="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-300"
                  >
                    {tool}
                  </span>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
