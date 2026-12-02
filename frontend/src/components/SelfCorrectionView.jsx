import React from "react";
import {
  RefreshCw,
  CheckCircle2,
  XCircle,
  AlertOctagon,
  ShieldCheck,
  Hand,
  Square,
  TrendingUp,
} from "lucide-react";

export default function SelfCorrectionView({
  scDetail,
  onStartSelfCorrection,
  onApprove,
  onStop,
  isLoading,
}) {
  const session = scDetail?.session;
  const attempts = scDetail?.attempts || [];
  const failures = scDetail?.failures || [];
  const strategies = scDetail?.strategies || [];
  const reflections = scDetail?.reflections || [];
  const retries = scDetail?.retries || [];
  const verifications = scDetail?.verifications || [];

  const retryCount = retries.length;

  return (
    <div className="space-y-6">
      {/* Control Header & Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <span className="text-xs uppercase text-slate-400">Session Status</span>
          <p className="mt-1 text-lg font-bold text-cyan-300">{session?.status || "IDLE"}</p>
          <p className="text-[11px] text-slate-400 mt-1 truncate">{session?.stop_reason || "Ready"}</p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <span className="text-xs uppercase text-slate-400">Retry Counter</span>
          <p className="mt-1 text-lg font-bold text-slate-100">
            {retryCount} / {session?.max_retries ?? 3}
          </p>
          <p className="text-[11px] text-slate-400 mt-1">Attempts: {attempts.length}</p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <span className="text-xs uppercase text-slate-400">Success Verification</span>
          <div className="mt-1 flex items-center gap-2">
            {session?.verified_flag ? (
              <>
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                <span className="text-sm font-mono text-emerald-300 truncate">
                  {session.verified_flag}
                </span>
              </>
            ) : (
              <span className="text-sm text-slate-300">
                {verifications.some((v) => v.is_verified) ? "Verified" : "Unverified"}
              </span>
            )}
          </div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
          <button
            onClick={onStartSelfCorrection}
            disabled={isLoading}
            className="w-full py-2 px-3 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-xs font-semibold text-white flex items-center justify-center gap-2"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
            {isLoading ? "Running Loop..." : "Start Self-Correcting Loop"}
          </button>

          {session?.status === "WAITING_APPROVAL" && (
            <div className="flex gap-2 mt-2">
              <button
                onClick={() => onApprove(session.id)}
                className="flex-1 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white flex items-center justify-center gap-1"
              >
                <Hand className="w-3.5 h-3.5" /> Approve
              </button>
              <button
                onClick={() => onStop(session.id)}
                className="flex-1 py-1.5 rounded bg-rose-600 hover:bg-rose-500 text-xs font-medium text-white flex items-center justify-center gap-1"
              >
                <Square className="w-3.5 h-3.5" /> Stop
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Confidence History Chart */}
      {attempts.length > 0 && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-cyan-400" />
            Confidence Progression Across Attempts
          </h3>
          <div className="space-y-2">
            {attempts.map((a) => {
              const pct = Math.round(a.confidence_score * 100);
              return (
                <div key={a.id || a.attempt_number} className="space-y-1">
                  <div className="flex justify-between text-xs text-slate-300">
                    <span>
                      Attempt #{a.attempt_number}: <strong>{a.tool_name}</strong> ({a.status})
                    </span>
                    <span>{pct}%</span>
                  </div>
                  <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className={`h-full ${
                        a.status === "SUCCEEDED" ? "bg-emerald-500" : "bg-amber-500"
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Attempt Timeline & Reflection Viewer */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100">Attempt Timeline</h3>
          {attempts.length === 0 ? (
            <p className="text-xs text-slate-400">No attempts executed yet.</p>
          ) : (
            <div className="space-y-3">
              {attempts.map((a) => (
                <div
                  key={a.id || a.attempt_number}
                  className="bg-slate-950/70 border border-slate-800 rounded-lg p-3 text-xs space-y-1"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-100">
                      Attempt #{a.attempt_number} — {a.tool_name}
                    </span>
                    <span className="flex items-center gap-1">
                      {a.status === "SUCCEEDED" ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      ) : (
                        <XCircle className="w-3.5 h-3.5 text-rose-400" />
                      )}
                      {a.status}
                    </span>
                  </div>
                  <p className="text-slate-300">{a.result_summary}</p>
                  <p className="text-slate-500">Duration: {a.duration_ms} ms</p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Failure Analysis & Reflections */}
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <AlertOctagon className="w-4 h-4 text-rose-400" />
            Failure Analysis & Reflections
          </h3>
          {failures.length === 0 ? (
            <p className="text-xs text-slate-400">No failures recorded.</p>
          ) : (
            <div className="space-y-3">
              {failures.map((f, idx) => (
                <div
                  key={f.id || idx}
                  className="bg-rose-950/20 border border-rose-800/40 rounded-lg p-3 text-xs space-y-1"
                >
                  <div className="font-semibold text-rose-300">
                    {f.failure_category} ({f.severity})
                  </div>
                  <p className="text-slate-200">{f.root_cause}</p>
                  {reflections[idx] && (
                    <div className="mt-2 pt-2 border-t border-slate-800 text-slate-300">
                      <strong>Reflection Adjustment:</strong>{" "}
                      {reflections[idx].recommended_changes?.join("; ")}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Strategy Comparison Table */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-slate-100">Adaptive Strategy Comparison</h3>
        {strategies.length === 0 ? (
          <p className="text-xs text-slate-400">No strategies proposed yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 pr-3">#</th>
                  <th className="py-2 pr-3">Tool</th>
                  <th className="py-2 pr-3">Risk</th>
                  <th className="py-2 pr-3">Rank</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2">Signature</th>
                </tr>
              </thead>
              <tbody>
                {strategies.map((s) => (
                  <tr key={s.id || s.strategy_signature} className="border-b border-slate-800/60">
                    <td className="py-2 pr-3">{s.attempt_number}</td>
                    <td className="py-2 pr-3 font-mono text-cyan-300">{s.tool_name}</td>
                    <td className="py-2 pr-3">{s.risk_level}</td>
                    <td className="py-2 pr-3">{s.rank_score}</td>
                    <td className="py-2 pr-3">{s.status}</td>
                    <td className="py-2 font-mono text-slate-500">{s.strategy_signature.slice(0, 10)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
