import React, { useState } from "react";
import { Shield } from "lucide-react";
import AgentDashboard from "./components/AgentDashboard";
import ReasoningTimeline from "./components/ReasoningTimeline";
import AgentConfidenceGraph from "./components/AgentConfidenceGraph";
import DecisionTree from "./components/DecisionTree";
import PlannerView from "./components/PlannerView";
import EvidenceViewer from "./components/EvidenceViewer";
import SelfCorrectionView from "./components/SelfCorrectionView";
import MemoryDashboard from "./components/MemoryDashboard";
import SolverDashboard from "./components/SolverDashboard";
import CoachDashboard from "./components/CoachDashboard";

const DEFAULT_CATALOG = [
  { name: "CryptoAgent", domain: "Cryptography", description: "Classical ciphers, RSA, AES, ECC, JWT, hashes", toolkit: ["CyberChef", "Hashcat", "John", "RsaCtfTool"] },
  { name: "WebSecurityAgent", domain: "Web Security", description: "SQLi, XSS, SSRF, SSTI, XXE, IDOR, auth bypass", toolkit: ["sqlmap", "ffuf", "Gobuster", "curl"] },
  { name: "ReverseEngineeringAgent", domain: "Reverse Engineering", description: "ELF, PE, Mach-O, bytecode, Android APK", toolkit: ["Ghidra", "IDA", "Radare2", "readelf"] },
  { name: "ForensicsAgent", domain: "Forensics", description: "PCAP, memory dumps, disk images, PDF, logs", toolkit: ["Volatility", "Wireshark", "Foremost", "Binwalk"] },
  { name: "BinaryExploitationAgent", domain: "Binary Exploitation", description: "Buffer overflow, ROP, format strings, heap", toolkit: ["Pwntools", "GDB", "ROPgadget", "checksec"] },
  { name: "SteganographyAgent", domain: "Steganography", description: "Hidden images, LSB, audio stego, metadata", toolkit: ["Steghide", "zsteg", "binwalk", "ExifTool"] },
  { name: "OSINTAgent", domain: "OSINT", description: "Domains, WHOIS, DNS, GitHub, Shodan", toolkit: ["Amass", "theHarvester", "Subfinder", "Shodan"] },
  { name: "MiscAgent", domain: "Misc", description: "Encoding, logic puzzles, custom formats", toolkit: ["Python scripts", "CyberChef", "file", "strings"] },
];

const TABS = [
  { id: "dashboard", label: "Agent Dashboard" },
  { id: "timeline", label: "Reasoning Timeline" },
  { id: "confidence", label: "Confidence Graph" },
  { id: "decision", label: "Decision Tree" },
  { id: "planner", label: "Planner View" },
  { id: "evidence", label: "Evidence Viewer" },
  { id: "self_correction", label: "Self-Correction Loop" },
  { id: "memory_rag", label: "Memory & RAG" },
  { id: "autonomous_solver", label: "Autonomous Solver" },
  { id: "ai_coach", label: "AI Coach & Learning" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [challengeId, setChallengeId] = useState(1);
  const [token, setToken] = useState("");
  const [catalog, setCatalog] = useState(DEFAULT_CATALOG);
  const [sessionDetail, setSessionDetail] = useState(null);
  const [scDetail, setScDetail] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleRunReasoning = async () => {
    setLoading(true);
    setError("");
    try {
      const headers = { "Content-Type": "application/json" };
      if (token) headers.Authorization = `Bearer ${token}`;

      const catRes = await fetch("/api/v1/reasoning/agents", { headers });
      if (catRes.ok) setCatalog(await catRes.json());

      const res = await fetch(`/api/v1/reasoning/${challengeId}/run`, {
        method: "POST",
        headers,
        body: JSON.stringify({}),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Request failed (${res.status})`);
      }
      setSessionDetail(await res.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleStartSelfCorrection = async () => {
    setLoading(true);
    setError("");
    try {
      const headers = { "Content-Type": "application/json" };
      if (token) headers.Authorization = `Bearer ${token}`;
      const res = await fetch(`/api/v1/reasoning/${challengeId}/start`, {
        method: "POST",
        headers,
        body: JSON.stringify({}),
      });
      if (!res.ok) throw new Error(`Self-correction failed (${res.status})`);
      setScDetail(await res.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleApproveSession = async (sessionId) => {
    const headers = { "Content-Type": "application/json" };
    if (token) headers.Authorization = `Bearer ${token}`;
    const res = await fetch(`/api/v1/reasoning/${sessionId}/approve`, {
      method: "POST",
      headers,
      body: JSON.stringify({}),
    });
    if (res.ok) setScDetail(await res.json());
  };

  const handleStopSession = async (sessionId) => {
    const headers = { "Content-Type": "application/json" };
    if (token) headers.Authorization = `Bearer ${token}`;
    const res = await fetch(`/api/v1/reasoning/${sessionId}/stop`, {
      method: "POST",
      headers,
      body: JSON.stringify({ reason: "Stopped via UI" }),
    });
    if (res.ok) setScDetail(await res.json());
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/70 backdrop-blur sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Shield className="w-6 h-6 text-cyan-400" />
            <div>
              <h1 className="text-lg font-bold tracking-tight">CTF Solver — Multi-Agent Reasoning</h1>
              <p className="text-xs text-slate-400">Phase 7 Autonomous Explainable Cybersecurity Analyst</p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <input
              type="number"
              min="1"
              value={challengeId}
              onChange={(e) => setChallengeId(Number(e.target.value))}
              className="w-24 px-2.5 py-1.5 rounded bg-slate-950 border border-slate-700 text-slate-100"
              placeholder="Challenge ID"
            />
            <input
              type="password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="w-48 px-2.5 py-1.5 rounded bg-slate-950 border border-slate-700 text-slate-100"
              placeholder="JWT Bearer Token"
            />
          </div>
        </div>

        <nav className="max-w-7xl mx-auto px-6 flex gap-1 overflow-x-auto">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              className={`px-3 py-2 text-xs font-medium border-b-2 transition ${
                activeTab === t.id
                  ? "border-cyan-400 text-cyan-300"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-4">
        {error && (
          <div className="bg-rose-950/50 border border-rose-700 text-rose-200 text-xs rounded-lg p-3">
            {error}
          </div>
        )}

        {activeTab === "dashboard" && (
          <AgentDashboard
            session={sessionDetail?.session}
            agentsCatalog={catalog}
            onRunSession={handleRunReasoning}
            isLoading={loading}
          />
        )}
        {activeTab === "timeline" && (
          <ReasoningTimeline reasonings={sessionDetail?.agent_reasonings} />
        )}
        {activeTab === "confidence" && (
          <AgentConfidenceGraph assessments={sessionDetail?.confidence_assessments} />
        )}
        {activeTab === "decision" && (
          <DecisionTree judgeDecision={sessionDetail?.judge_decision} />
        )}
        {activeTab === "planner" && <PlannerView plan={sessionDetail?.plan} />}
        {activeTab === "evidence" && (
          <EvidenceViewer
            reasonings={sessionDetail?.agent_reasonings}
            session={sessionDetail?.session}
          />
        )}
        {activeTab === "self_correction" && (
          <SelfCorrectionView
            scDetail={scDetail}
            onStartSelfCorrection={handleStartSelfCorrection}
            onApprove={handleApproveSession}
            onStop={handleStopSession}
            isLoading={loading}
          />
        )}
        {activeTab === "memory_rag" && <MemoryDashboard token={token} />}
        {activeTab === "autonomous_solver" && <SolverDashboard token={token} />}
        {activeTab === "ai_coach" && <CoachDashboard token={token} challengeId={challengeId} />}
      </main>
    </div>
  );
}
