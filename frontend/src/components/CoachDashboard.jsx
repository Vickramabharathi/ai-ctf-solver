import React, { useState } from "react";
import {
  GraduationCap,
  MessageSquare,
  Radar,
  TrendingUp,
  Compass,
  FileSpreadsheet,
  Download,
  Flame,
  Send,
  ShieldCheck,
} from "lucide-react";

const QUICK_PROMPTS = [
  "Why did the AI choose this tool?",
  "Why did the previous strategy fail?",
  "Explain this command.",
  "Explain this exploit.",
  "Explain this vulnerability.",
  "Give another solution.",
  "Provide a beginner explanation.",
  "Provide an expert explanation.",
];

function SkillRadarSvg({ skills }) {
  if (!skills || skills.length === 0) {
    return <p className="text-xs text-slate-500">Load skills to render the 8-domain radar chart.</p>;
  }
  const cx = 135;
  const cy = 135;
  const maxR = 95;
  const n = skills.length;
  const angleStep = (2 * Math.PI) / n;

  const pointAt = (idx, pct) => {
    const a = -Math.PI / 2 + idx * angleStep;
    const r = (Math.max(0, Math.min(100, pct)) / 100) * maxR;
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
  };

  const polygonPts = skills
    .map((s, idx) => pointAt(idx, s.skill_score).map((v) => v.toFixed(1)).join(","))
    .join(" ");

  return (
    <svg viewBox="0 0 270 270" className="w-full max-w-[270px] mx-auto">
      {[25, 50, 75, 100].map((ring) => {
        const pts = skills
          .map((_, idx) => pointAt(idx, ring).map((v) => v.toFixed(1)).join(","))
          .join(" ");
        return (
          <polygon
            key={ring}
            points={pts}
            fill="none"
            stroke="#334155"
            strokeWidth="1"
            strokeDasharray="2 2"
          />
        );
      })}
      {skills.map((s, idx) => {
        const [x2, y2] = pointAt(idx, 100);
        const [lx, ly] = pointAt(idx, 118);
        return (
          <g key={s.category}>
            <line x1={cx} y1={cy} x2={x2} y2={y2} stroke="#334155" strokeWidth="1" />
            <text
              x={lx}
              y={ly}
              textAnchor="middle"
              dominantBaseline="middle"
              fill="#cbd5e1"
              fontSize="7.5"
            >
              {s.category.split(" ")[0]}
            </text>
          </g>
        );
      })}
      <polygon
        points={polygonPts}
        fill="rgba(34, 211, 238, 0.25)"
        stroke="#22d3ee"
        strokeWidth="2"
      />
    </svg>
  );
}

export default function CoachDashboard({ token, challengeId }) {
  const [difficultyMode, setDifficultyMode] = useState("beginner");
  const [guidanceStyle, setGuidanceStyle] = useState("interactive");
  const [question, setQuestion] = useState("Why did the AI choose this tool?");
  const [chatHistory, setChatHistory] = useState([]);
  const [latestXai, setLatestXai] = useState(null);

  const [profile, setProfile] = useState(null);
  const [skillsBundle, setSkillsBundle] = useState(null);
  const [progress, setProgress] = useState(null);
  const [recsBundle, setRecsBundle] = useState(null);
  const [reports, setReports] = useState([]);
  const [reportType, setReportType] = useState("learning");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const authHeaders = () => {
    const h = { "Content-Type": "application/json" };
    if (token) h.Authorization = `Bearer ${token}`;
    return h;
  };

  const refreshAnalytics = async (selectedReportType = reportType) => {
    setLoading(true);
    setError("");
    try {
      const [pRes, sRes, prRes, rRes, repRes] = await Promise.all([
        fetch("/api/v1/coach/profile", { headers: authHeaders() }),
        fetch("/api/v1/coach/skills", { headers: authHeaders() }),
        fetch("/api/v1/coach/progress", { headers: authHeaders() }),
        fetch("/api/v1/coach/recommendations", { headers: authHeaders() }),
        fetch(`/api/v1/coach/reports?report_type=${encodeURIComponent(selectedReportType)}`, {
          headers: authHeaders(),
        }),
      ]);
      if (pRes.ok) setProfile(await pRes.json());
      if (sRes.ok) setSkillsBundle(await sRes.json());
      if (prRes.ok) setProgress(await prRes.json());
      if (rRes.ok) setRecsBundle(await rRes.json());
      if (repRes.ok) setReports(await repRes.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSendChat = async (customPrompt) => {
    const activeQ = (customPrompt || question).trim();
    if (!activeQ) return;
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/v1/coach/chat", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
          question: activeQ,
          challenge_id: challengeId || null,
          difficulty_mode: difficultyMode,
          guidance_style: guidanceStyle,
        }),
      });
      if (!res.ok) throw new Error(`Coach chat failed (${res.status})`);
      const data = await res.json();
      setChatHistory((prev) => [data, ...prev]);
      setLatestXai(data.explanation);
      await refreshAnalytics();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const downloadBlob = (content, filename, mimeType, isBase64 = false) => {
    let blob;
    if (isBase64) {
      const bin = atob(content);
      const arr = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i += 1) arr[i] = bin.charCodeAt(i);
      blob = new Blob([arr], { type: mimeType });
    } else {
      blob = new Blob([content], { type: mimeType });
    }
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Top Learning Analytics KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Challenges Solved</span>
            <GraduationCap className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">
            {profile ? `${profile.challenges_solved} / ${profile.total_attempts}` : "--"}
          </p>
          <p className="text-[11px] text-slate-400">
            Success Rate: {profile ? `${Math.round(profile.success_rate * 100)}%` : "--"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Skill Index (8 Domains)</span>
            <Radar className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-emerald-300">
            {skillsBundle ? `${skillsBundle.overall_skill_index} / 100` : "--"}
          </p>
          <p className="text-[11px] text-slate-400 truncate">
            Strong: {skillsBundle?.strong_areas?.join(", ") || "Calibrating"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Learning Streak</span>
            <Flame className="w-4 h-4 text-amber-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-amber-300">
            {profile ? `${profile.learning_streak_days} day(s)` : "--"}
          </p>
          <p className="text-[11px] text-slate-400">
            Coaching Sessions: {profile?.total_coaching_sessions ?? 0}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Analytics Sync</span>
            <TrendingUp className="w-4 h-4 text-purple-400" />
          </div>
          <button
            type="button"
            onClick={() => refreshAnalytics()}
            disabled={loading}
            className="mt-3 w-full py-2 px-3 rounded-lg bg-purple-700 hover:bg-purple-600 text-white text-xs font-semibold"
          >
            {loading ? "Syncing..." : "Load Learning Dashboard"}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-950/70 border border-rose-800 text-rose-200 text-xs">
          {error}
        </div>
      )}

      {/* AI Coach Interactive Chat + XAI Explanation Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100 uppercase tracking-wide flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-cyan-400" />
              Interactive AI Cybersecurity Tutor
            </h2>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Difficulty Mode</label>
              <select
                value={difficultyMode}
                onChange={(e) => setDifficultyMode(e.target.value)}
                className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
              >
                <option value="beginner">Beginner Mode</option>
                <option value="intermediate">Intermediate Mode</option>
                <option value="expert">Expert Mode</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Guidance Style</label>
              <select
                value={guidanceStyle}
                onChange={(e) => setGuidanceStyle(e.target.value)}
                className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
              >
                <option value="interactive">Interactive Learning</option>
                <option value="hints_only">Hints Only</option>
                <option value="step_by_step">Step-by-Step Guidance</option>
                <option value="qa">Question & Answer</option>
                <option value="concept">Concept Explanation</option>
                <option value="command">Command Explanation</option>
                <option value="tool">Tool Explanation</option>
                <option value="mistakes">Common Mistakes</option>
                <option value="alternative">Alternative Solutions</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {QUICK_PROMPTS.map((qp) => (
              <button
                key={qp}
                type="button"
                onClick={() => {
                  setQuestion(qp);
                  handleSendChat(qp);
                }}
                className="px-2.5 py-1 rounded-full bg-slate-800 hover:bg-slate-700 text-[11px] text-cyan-200 border border-slate-700"
              >
                {qp}
              </button>
            ))}
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask the AI coach about strategy, tools, exploits, or concepts..."
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
            />
            <button
              type="button"
              onClick={() => handleSendChat()}
              disabled={loading}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium"
            >
              <Send className="w-3.5 h-3.5" /> Ask Coach
            </button>
          </div>

          <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
            {chatHistory.map((item) => (
              <div
                key={item.session_id}
                className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1.5"
              >
                <div className="flex justify-between text-[11px] text-slate-400">
                  <span>Q: {item.user_question}</span>
                  <span>
                    {item.difficulty_mode} • {item.response_time_ms} ms
                  </span>
                </div>
                <pre className="whitespace-pre-wrap font-sans text-slate-200">
                  {item.coach_response}
                </pre>
              </div>
            ))}
          </div>
        </div>

        {/* Evidence-Based Explainability Engine Viewer */}
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <h2 className="text-sm font-semibold text-slate-100 uppercase tracking-wide flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            Explainability Engine (XAI — Zero CoT)
          </h2>
          {latestXai ? (
            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <p className="font-semibold text-cyan-300">Decision Summary (Conf: {Math.round(latestXai.confidence_score * 100)}%)</p>
                <p className="mt-1 text-slate-200">{latestXai.decision_summary}</p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                  <p className="font-semibold text-slate-200">Evidence Used</p>
                  <ul className="mt-1 list-disc list-inside text-slate-400 space-y-0.5">
                    {latestXai.evidence_used.map((ev, i) => (
                      <li key={i}>{ev}</li>
                    ))}
                  </ul>
                </div>
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                  <p className="font-semibold text-slate-200">Alternative Approaches</p>
                  <ul className="mt-1 list-disc list-inside text-slate-400 space-y-0.5">
                    {latestXai.alternative_approaches.map((alt, i) => (
                      <li key={i}>{alt}</li>
                    ))}
                  </ul>
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <p className="font-semibold text-amber-300">Risk Assessment & Learning Notes</p>
                <p className="mt-1 text-slate-300">{latestXai.risk_assessment}</p>
                <p className="mt-1 text-slate-400">
                  Concepts: {latestXai.concepts_involved.join(", ")}
                </p>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              Ask a question to inspect evidence-backed XAI reasoning summaries.
            </p>
          )}
        </div>
      </div>

      {/* Skill Radar + Skill Matrix + Adaptive Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide">
            8-Domain Skill Radar
          </h3>
          <SkillRadarSvg skills={skillsBundle?.skills} />
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide">
            Skill Matrix
          </h3>
          {skillsBundle?.skills ? (
            <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
              {skillsBundle.skills.map((s) => (
                <div key={s.category} className="text-xs space-y-1">
                  <div className="flex justify-between">
                    <span className="text-slate-200 font-medium">{s.category}</span>
                    <span className="text-cyan-300">
                      {s.skill_score}/100 ({s.proficiency_level})
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-cyan-500"
                      style={{ width: `${Math.min(100, s.skill_score)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">Sync dashboard to evaluate all 8 skills.</p>
          )}
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide flex items-center gap-2">
            <Compass className="w-4 h-4 text-amber-400" />
            Recommendation Center
          </h3>
          {recsBundle?.recommendations?.length ? (
            <div className="space-y-2 max-h-64 overflow-y-auto pr-1 text-xs">
              <p className="text-[11px] text-slate-400">
                Cadence: {recsBundle.recommended_practice_frequency} • Target: {recsBundle.preferred_difficulty_progression}
              </p>
              {recsBundle.recommendations.map((r, i) => (
                <div
                  key={`${r.title}-${i}`}
                  className="p-2.5 rounded-lg bg-slate-950 border border-slate-800"
                >
                  <div className="flex justify-between font-medium text-amber-300">
                    <span>{r.title}</span>
                    <span>{r.estimated_time_minutes}m</span>
                  </div>
                  <p className="text-slate-400 mt-1">{r.rationale}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">Sync dashboard to compute adaptive recommendations.</p>
          )}
        </div>
      </div>

      {/* Progress Timeline + Report Viewer & Export */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide">
            Learning Timeline & Activity
          </h3>
          {progress?.recent_timeline?.length ? (
            <ul className="space-y-2 max-h-64 overflow-y-auto pr-1 text-xs">
              {progress.recent_timeline.map((item) => (
                <li
                  key={item.id}
                  className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 flex justify-between"
                >
                  <div>
                    <span className="font-semibold text-slate-200">{item.category}</span>{" "}
                    <span className="text-slate-400">({item.difficulty})</span>
                    <p className="text-[11px] text-slate-400">
                      Tools: {item.tools_used.join(", ") || "Baseline"} • Retries: {item.retry_count}
                    </p>
                  </div>
                  <span
                    className={`px-2 py-0.5 h-fit rounded text-[10px] ${
                      item.outcome === "SOLVED"
                        ? "bg-emerald-950 text-emerald-300"
                        : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    {item.outcome}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500">No challenge timeline records synced yet.</p>
          )}
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-100 uppercase tracking-wide flex items-center gap-2">
              <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
              Report Viewer & Export
            </h3>
            <div className="flex items-center gap-2">
              <select
                value={reportType}
                onChange={(e) => setReportType(e.target.value)}
                className="px-2 py-1 rounded bg-slate-950 border border-slate-700 text-xs text-slate-100"
              >
                <option value="learning">Learning Report</option>
                <option value="performance">Performance Report</option>
                <option value="skill_assessment">Skill Assessment</option>
                <option value="improvement_plan">Improvement Plan</option>
                <option value="weekly">Weekly Summary</option>
                <option value="monthly">Monthly Summary</option>
              </select>
              <button
                type="button"
                onClick={() => refreshAnalytics(reportType)}
                className="px-3 py-1 rounded bg-emerald-700 hover:bg-emerald-600 text-xs text-white"
              >
                Generate
              </button>
            </div>
          </div>

          {reports.length > 0 ? (
            <div className="space-y-2 text-xs">
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() =>
                    downloadBlob(reports[0].markdown_content, `${reports[0].report_type}-report.md`, "text/markdown")
                  }
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 text-cyan-300 border border-slate-700"
                >
                  <Download className="w-3 h-3" /> Markdown
                </button>
                <button
                  type="button"
                  onClick={() =>
                    downloadBlob(reports[0].html_content, `${reports[0].report_type}-report.html`, "text/html")
                  }
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 text-amber-300 border border-slate-700"
                >
                  <Download className="w-3 h-3" /> HTML
                </button>
                <button
                  type="button"
                  onClick={() =>
                    downloadBlob(reports[0].pdf_base64, `${reports[0].report_type}-report.pdf`, "application/pdf", true)
                  }
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-700 text-white"
                >
                  <Download className="w-3 h-3" /> PDF
                </button>
              </div>
              <pre className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-[11px] text-slate-200 whitespace-pre-wrap max-h-48 overflow-y-auto">
                {reports[0].markdown_content}
              </pre>
            </div>
          ) : (
            <p className="text-xs text-slate-500">Click Generate to export PDF, HTML, or Markdown reports.</p>
          )}
        </div>
      </div>
    </div>
  );
}
