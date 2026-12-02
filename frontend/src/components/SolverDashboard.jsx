import React, { useState } from "react";
import {
  Play,
  Square,
  CheckCircle2,
  ShieldAlert,
  Clock,
  FileText,
  Download,
  Activity,
  Sparkles,
} from "lucide-react";

export default function SolverDashboard({ token }) {
  const [challengeId, setChallengeId] = useState("1");
  const [customPattern, setCustomPattern] = useState("");
  const [session, setSession] = useState(null);
  const [timeline, setTimeline] = useState(null);
  const [verification, setVerification] = useState(null);
  const [writeup, setWriteup] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [writeupMode, setWriteupMode] = useState("markdown");

  const authHeaders = () => {
    const h = { "Content-Type": "application/json" };
    if (token) h.Authorization = `Bearer ${token}`;
    return h;
  };

  const fetchMetrics = async () => {
    const res = await fetch("/api/v1/solver/metrics", { headers: authHeaders() });
    if (res.ok) setMetrics(await res.json());
  };

  const loadSessionDetails = async (sid) => {
    const [tlRes, verRes, wpRes] = await Promise.all([
      fetch(`/api/v1/solver/${sid}/timeline`, { headers: authHeaders() }),
      fetch(`/api/v1/solver/${sid}/verification`, { headers: authHeaders() }),
      fetch(`/api/v1/solver/${sid}/writeup`, { headers: authHeaders() }),
    ]);
    if (tlRes.ok) setTimeline(await tlRes.json());
    if (verRes.ok) setVerification(await verRes.json());
    if (wpRes.ok) setWriteup(await wpRes.json());
    await fetchMetrics();
  };

  const handleStartSolve = async () => {
    setLoading(true);
    setError("");
    try {
      const patterns = customPattern
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const res = await fetch(`/api/v1/solver/start/${challengeId}`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ custom_flag_patterns: patterns }),
      });
      if (!res.ok) {
        const msg = await res.text();
        throw new Error(`Solver start failed (${res.status}): ${msg}`);
      }
      const data = await res.json();
      setSession(data);
      await loadSessionDetails(data.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleStopSolve = async () => {
    if (!session?.id) return;
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`/api/v1/solver/${session.id}/stop`, {
        method: "POST",
        headers: authHeaders(),
      });
      if (!res.ok) throw new Error(`Stop failed (${res.status})`);
      const data = await res.json();
      setSession(data);
      await loadSessionDetails(data.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const downloadFile = (content, filename, mimeType, isBase64 = false) => {
    let blob;
    if (isBase64) {
      const byteChars = atob(content);
      const byteNums = new Array(byteChars.length);
      for (let i = 0; i < byteChars.length; i += 1) {
        byteNums[i] = byteChars.charCodeAt(i);
      }
      blob = new Blob([new Uint8Array(byteNums)], { type: mimeType });
    } else {
      blob = new Blob([content], { type: mimeType });
    }
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Session Status</span>
            <Activity className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">{session?.status ?? "IDLE"}</p>
          <p className="text-[11px] text-slate-400">
            Retries: {session?.retry_count ?? 0} | Tools: {session?.tool_execution_count ?? 0}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Verified Flag</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-sm font-mono font-semibold text-emerald-300 truncate">
            {session?.verified_flag ?? "Unverified"}
          </p>
          <p className="text-[11px] text-slate-400">
            Confidence: {session ? `${Math.round(session.confidence_score * 100)}%` : "--"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Solve Duration</span>
            <Clock className="w-4 h-4 text-amber-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">
            {session ? `${session.total_duration_ms} ms` : "--"}
          </p>
          <p className="text-[11px] text-slate-400">
            RAG Hits: {session?.rag_memories_used ?? 0}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Overall Solve Rate</span>
            <Sparkles className="w-4 h-4 text-purple-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-purple-300">
            {metrics ? `${Math.round(metrics.overall_solve_rate * 100)}%` : "--"}
          </p>
          <p className="text-[11px] text-slate-400">
            Sessions: {metrics?.total_sessions ?? 0} | Writeups: {metrics?.sessions_with_writeups ?? 0}
          </p>
        </div>
      </div>

      {/* Autonomous Solver Controls */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-slate-100">Autonomous CTF Solver</h2>
            <p className="text-xs text-slate-400">
              LangGraph 6-node orchestration with RAG retrieval, sandboxed Phase 6 execution, and independent flag verification.
            </p>
          </div>
          <button
            type="button"
            onClick={fetchMetrics}
            className="px-3 py-1.5 text-xs rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700"
          >
            Refresh Metrics
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Challenge ID</label>
            <input
              type="number"
              min="1"
              value={challengeId}
              onChange={(e) => setChallengeId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-slate-100"
            />
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs text-slate-400 mb-1">
              Custom Flag Regexes (comma-separated, optional)
            </label>
            <input
              type="text"
              placeholder="e.g. CUSTOM\{[A-Za-z0-9_]+\}"
              value={customPattern}
              onChange={(e) => setCustomPattern(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-slate-100"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={handleStartSolve}
            disabled={loading}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-medium"
          >
            <Play className="w-4 h-4" />
            {loading ? "Running Solver..." : "Start Autonomous Solve"}
          </button>
          <button
            type="button"
            onClick={handleStopSolve}
            disabled={loading || !session?.id}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-rose-700 hover:bg-rose-600 disabled:opacity-40 text-white text-sm font-medium"
          >
            <Square className="w-4 h-4" />
            Stop Session
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-800 text-rose-200 text-xs">
            {error}
          </div>
        )}
      </div>

      {/* Execution Timeline + Reasoning & Evidence Viewer */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide">
            Execution Timeline
          </h3>
          {timeline?.timeline_events?.length ? (
            <ul className="space-y-2 max-h-80 overflow-y-auto pr-1">
              {timeline.timeline_events.map((ev, idx) => (
                <li
                  key={`${ev.step}-${idx}`}
                  className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-cyan-300">{ev.step}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 text-[10px]">
                      {ev.status} ({ev.duration_ms} ms)
                    </span>
                  </div>
                  <p className="mt-1 text-slate-300">{ev.detail}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500">Start a solver run to inspect node transitions.</p>
          )}
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide">
            Reasoning & Evidence Viewer
          </h3>
          {timeline?.solution_steps?.length ? (
            <ul className="space-y-2 max-h-80 overflow-y-auto pr-1">
              {timeline.solution_steps.map((st) => (
                <li
                  key={st.id}
                  className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-200">
                      #{st.step_number} • {st.agent_name} ({st.tool_name || st.phase_name})
                    </span>
                    <span className="text-[10px] text-emerald-300">{st.outcome_status}</span>
                  </div>
                  <p className="mt-1 text-slate-300">{st.action_summary}</p>
                  {st.reasoning_excerpt && (
                    <p className="mt-1 text-[11px] text-slate-400 italic">{st.reasoning_excerpt}</p>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500">No reasoning steps persisted yet.</p>
          )}
        </div>
      </div>

      {/* Verification Panel */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-emerald-400" />
            Independent Flag Verification Panel
          </h3>
          {verification && (
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                verification.is_solved
                  ? "bg-emerald-950 text-emerald-300 border border-emerald-700"
                  : "bg-amber-950 text-amber-300 border border-amber-700"
              }`}
            >
              {verification.is_solved ? "VERIFIED" : "UNVERIFIED"}
            </span>
          )}
        </div>

        {verification?.verifications?.length ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {verification.verifications.map((v) => (
              <div
                key={v.id}
                className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-xs space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-300">{v.verification_method}</span>
                  <span className={v.is_verified ? "text-emerald-400" : "text-rose-400"}>
                    {v.is_verified ? "PASS" : "FAIL"}
                  </span>
                </div>
                <p className="text-slate-300">{v.evidence_reference}</p>
                {v.candidate_flag && (
                  <p className="font-mono text-emerald-300">Candidate: {v.candidate_flag}</p>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-500">Run a session to review multi-method verification records.</p>
        )}
      </div>

      {/* Write-up Viewer & Export Center */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide flex items-center gap-2">
            <FileText className="w-4 h-4 text-cyan-400" />
            Write-up Viewer & Export Center
          </h3>
          {writeup && (
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => setWriteupMode(writeupMode === "markdown" ? "html" : "markdown")}
                className="px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 border border-slate-700"
              >
                View: {writeupMode === "markdown" ? "HTML" : "Markdown"}
              </button>
              <button
                type="button"
                onClick={() =>
                  downloadFile(
                    writeup.markdown_content,
                    `challenge-${writeup.challenge_id}-writeup.md`,
                    "text/markdown"
                  )
                }
                className="inline-flex items-center gap-1 px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-cyan-300 border border-slate-700"
              >
                <Download className="w-3.5 h-3.5" /> Markdown
              </button>
              <button
                type="button"
                onClick={() =>
                  downloadFile(
                    writeup.html_content,
                    `challenge-${writeup.challenge_id}-writeup.html`,
                    "text/html"
                  )
                }
                className="inline-flex items-center gap-1 px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-amber-300 border border-slate-700"
              >
                <Download className="w-3.5 h-3.5" /> HTML
              </button>
              <button
                type="button"
                onClick={() =>
                  downloadFile(
                    writeup.pdf_base64,
                    `challenge-${writeup.challenge_id}-writeup.pdf`,
                    "application/pdf",
                    true
                  )
                }
                className="inline-flex items-center gap-1 px-3 py-1 rounded bg-emerald-700 hover:bg-emerald-600 text-xs text-white"
              >
                <Download className="w-3.5 h-3.5" /> PDF
              </button>
            </div>
          )}
        </div>

        {writeup ? (
          writeupMode === "markdown" ? (
            <pre className="p-4 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 whitespace-pre-wrap max-h-96 overflow-y-auto font-mono">
              {writeup.markdown_content}
            </pre>
          ) : (
            <iframe
              title="Writeup HTML Preview"
              sandbox=""
              srcDoc={writeup.html_content}
              className="w-full h-96 rounded-lg bg-white border border-slate-700"
            />
          )
        ) : (
          <p className="text-xs text-slate-500">
            Generated write-ups with Markdown, HTML, and PDF exports will appear after solving.
          </p>
        )}
      </div>
    </div>
  );
}
