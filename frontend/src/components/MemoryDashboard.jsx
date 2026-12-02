import React, { useState } from "react";
import { Database, Search, BookOpen, BarChart2, Clock, Sparkles } from "lucide-react";

export default function MemoryDashboard({ token }) {
  const [query, setQuery] = useState("RSA weak exponent PEM");
  const [collection, setCollection] = useState("all");
  const [ragResult, setRagResult] = useState(null);
  const [stats, setStats] = useState(null);
  const [knowledge, setKnowledge] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const authHeaders = () => {
    const h = { "Content-Type": "application/json" };
    if (token) h.Authorization = `Bearer ${token}`;
    return h;
  };

  const handleSearch = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/v1/rag/query", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ query, collection_name: collection, top_k: 5 }),
      });
      if (!res.ok) throw new Error(`RAG search failed (${res.status})`);
      setRagResult(await res.json());

      const stRes = await fetch("/api/v1/memory/statistics", { headers: authHeaders() });
      if (stRes.ok) setStats(await stRes.json());

      const kbRes = await fetch("/api/v1/memory/knowledge", { headers: authHeaders() });
      if (kbRes.ok) setKnowledge(await kbRes.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Memory Statistics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Active Memories</span>
            <Database className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">{stats?.active_memories ?? "--"}</p>
          <p className="text-[11px] text-slate-400">Vectors: {stats?.total_vectors_indexed ?? "--"}</p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Hit Rate & Avg Sim</span>
            <Sparkles className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-emerald-300">
            {stats ? `${Math.round(stats.memory_hit_rate * 100)}%` : "--"}
          </p>
          <p className="text-[11px] text-slate-400">
            Top-K Sim: {stats?.avg_top_k_similarity ?? "--"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Retrieval Latency</span>
            <Clock className="w-4 h-4 text-amber-400" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-100">
            {ragResult ? `${ragResult.retrieval_latency_ms} ms` : "--"}
          </p>
          <p className="text-[11px] text-slate-400">
            Embed: {ragResult ? `${ragResult.embedding_latency_ms} ms` : "--"}
          </p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase">
            <span>Embedding Model</span>
            <BarChart2 className="w-4 h-4 text-violet-400" />
          </div>
          <p className="mt-2 text-sm font-semibold text-slate-100 truncate">
            {stats?.embedding_model || "all-MiniLM-L6-v2"}
          </p>
          <p className="text-[11px] text-slate-400">Backend: {stats?.vector_backend || "chromadb"}</p>
        </div>
      </div>

      {/* Vector Search Explorer */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-4">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <Search className="w-4 h-4 text-cyan-400" />
          Semantic Vector Search & RAG Context Explorer
        </h2>

        <div className="flex flex-wrap gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="flex-1 min-w-[240px] px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
            placeholder="Describe a CTF artifact, vulnerability, or technique..."
          />
          <select
            value={collection}
            onChange={(e) => setCollection(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
          >
            <option value="all">All Collections</option>
            <option value="challenge_memory">challenge_memory</option>
            <option value="strategy_memory">strategy_memory</option>
            <option value="reflection_memory">reflection_memory</option>
            <option value="knowledge_memory">knowledge_memory</option>
            <option value="tool_memory">tool_memory</option>
            <option value="learning_memory">learning_memory</option>
          </select>
          <button
            onClick={handleSearch}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-xs font-semibold text-white"
          >
            {loading ? "Searching..." : "Query RAG"}
          </button>
        </div>

        {error && <p className="text-xs text-rose-400">{error}</p>}

        {ragResult?.results?.length > 0 && (
          <div className="space-y-3">
            {ragResult.results.map((hit) => (
              <div
                key={hit.memory_uid}
                className="bg-slate-950/70 border border-slate-800 rounded-lg p-3 text-xs space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-100">{hit.title}</span>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-cyan-300">
                      {hit.memory_type}
                    </span>
                    <span className="text-emerald-300 font-mono">
                      rank={hit.rank_score} | sim={hit.similarity}
                    </span>
                  </div>
                </div>
                <p className="text-slate-300">{hit.content_summary}</p>
              </div>
            ))}
          </div>
        )}

        {ragResult?.context_text && (
          <div className="bg-slate-950/90 border border-slate-800 rounded-lg p-3">
            <h3 className="text-xs font-semibold uppercase text-slate-400 mb-1">
              Assembled Sanitized Context ({ragResult.context_token_count} tokens)
            </h3>
            <pre className="text-xs text-cyan-200 whitespace-pre-wrap">{ragResult.context_text}</pre>
          </div>
        )}
      </div>

      {/* Knowledge Base Viewer */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-3">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-cyan-400" />
          Cybersecurity Knowledge Base & Learning Progress
        </h2>
        {knowledge.length === 0 ? (
          <p className="text-xs text-slate-400">
            Run a RAG query or seed knowledge entries via POST /api/v1/memory/knowledge to inspect items.
          </p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {knowledge.map((kb) => (
              <div key={kb.id} className="bg-slate-950/70 border border-slate-800 rounded-lg p-3 text-xs space-y-1">
                <div className="font-semibold text-slate-100">{kb.title}</div>
                <div className="text-cyan-400">
                  {kb.domain} • {kb.mitre_attack_id || kb.owasp_category || kb.technique_type}
                </div>
                <p className="text-slate-300">{kb.summary}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
