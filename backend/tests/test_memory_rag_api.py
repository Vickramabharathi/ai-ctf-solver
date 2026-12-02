"""
============================================
Memory, RAG Accuracy, LangGraph & API Integration Tests (Phase 9)
============================================
Tests:
- Memory CRUD, Versioning & Deduplication
- Knowledge Base & Cleanup/Expiration
- Semantic Search & RAG Accuracy Benchmark
- 6-Node LangGraph RAG & Memory Workflow
- Post-Challenge Self-Learning Memory Persistence
============================================
"""

import time

import pytest
from fastapi.testclient import TestClient

from app.rag.langgraph_nodes import RAGMemoryState, build_rag_memory_graph
from tests.conftest import get_test_uow


def test_memory_crud_deduplication_versioning_and_rag_accuracy(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    # 1. Seed diverse memories across collections
    samples = [
        {
            "memory_type": "challenge_memory",
            "title": "Weak RSA Exponent e=3 Decryption",
            "content_summary": (
                "Cube root attack on unpadded RSA ciphertext with small public exponent e=3 and PEM key."
            ),
            "category": "Cryptography",
            "difficulty": "medium",
            "tools_used": ["RsaCtfTool", "OpenSSL"],
            "metadata": {"platform": "PicoCTF", "flag": "flag{secret_rsa_cube}"},
            "importance_score": 0.9,
            "confidence_score": 0.95,
        },
        {
            "memory_type": "strategy_memory",
            "title": "Blind SQL Injection Time-Based Extraction",
            "content_summary": "Use sqlmap with --batch and --technique=BEUST against vulnerable PHP query parameters.",
            "category": "Web Security",
            "difficulty": "hard",
            "tools_used": ["sqlmap", "ffuf"],
            "metadata": {"owasp": "A03:2021"},
            "importance_score": 0.85,
            "confidence_score": 0.9,
        },
        {
            "memory_type": "tool_memory",
            "title": "PCAP HTTP Stream Extraction with Tshark",
            "content_summary": "Filter HTTP POST traffic in pcapng packet capture using tshark and binwalk carving.",
            "category": "Forensics",
            "difficulty": "easy",
            "tools_used": ["tshark", "binwalk"],
            "importance_score": 0.8,
            "confidence_score": 0.88,
        },
    ]

    created_ids = []
    for payload in samples:
        res = client.post("/api/v1/memory/store", json=payload, headers=admin_token_headers)
        assert res.status_code == 201
        data = res.json()
        assert data["version"] == 1
        # Verify sensitive 'flag' key was encrypted and stripped from public metadata_json
        assert "flag" not in data["metadata_json"]
        created_ids.append(data["id"])

    # 2. Deduplication test: storing duplicate title+type increments version instead of duplicating
    dup_res = client.post("/api/v1/memory/store", json=samples[0], headers=admin_token_headers)
    assert dup_res.status_code == 201
    assert dup_res.json()["deduplicated"] is True
    assert dup_res.json()["version"] == 2
    assert dup_res.json()["id"] == created_ids[0]

    # 3. Update & Versioning
    upd_res = client.put(
        f"/api/v1/memory/{created_ids[0]}",
        json={"confidence_score": 0.98, "change_reason": "Verified via cube root script"},
        headers=admin_token_headers,
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["version"] == 3
    assert len(upd_res.json()["versions"]) == 3

    # 4. RAG Accuracy & Latency Benchmark
    t0 = time.perf_counter()
    rag_res = client.post(
        "/api/v1/rag/query",
        json={
            "query": "How to decrypt RSA PEM ciphertext with small exponent e=3?",
            "category": "Cryptography",
            "difficulty": "medium",
            "tools": ["RsaCtfTool"],
            "top_k": 3,
        },
        headers=admin_token_headers,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert rag_res.status_code == 200
    rag_data = rag_res.json()
    assert len(rag_data["results"]) >= 1
    # Top-1 result MUST be the Cryptography RSA memory!
    assert rag_data["results"][0]["category"] == "Cryptography"
    assert rag_data["results"][0]["id"] == created_ids[0]
    assert elapsed_ms < 2000

    # 5. GET /api/v1/rag/context & GET /api/v1/memory/search
    ctx_res = client.get(
        "/api/v1/rag/context?q=Blind+SQL+injection+sqlmap&category=Web+Security",
        headers=admin_token_headers,
    )
    assert ctx_res.status_code == 200
    assert "Blind SQL Injection" in ctx_res.json()["context_text"]

    search_res = client.get(
        "/api/v1/memory/search?q=PCAP+packet+capture+tshark",
        headers=admin_token_headers,
    )
    assert search_res.status_code == 200
    assert search_res.json()["results"][0]["category"] == "Forensics"

    # 6. Knowledge Base CRUD
    kb_res = client.post(
        "/api/v1/memory/knowledge",
        json={
            "title": "LSB Steganography Detection",
            "domain": "Steganography",
            "technique_type": "Data Concealment",
            "mitre_attack_id": "T1027",
            "summary": "Extract least-significant bits from PNG/BMP images using zsteg and exiftool.",
            "command_references": ["zsteg", "exiftool"],
            "tags": ["png", "lsb"],
        },
        headers=admin_token_headers,
    )
    assert kb_res.status_code == 201
    assert kb_res.json()["mitre_attack_id"] == "T1027"

    # 7. Statistics & Cleanup & Delete
    stats_res = client.get("/api/v1/memory/statistics", headers=admin_token_headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["active_memories"] >= 4
    assert stats["total_retrievals"] >= 3
    assert stats["knowledge_entries_count"] >= 1

    del_res = client.delete(f"/api/v1/memory/{created_ids[2]}", headers=admin_token_headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"


@pytest.mark.asyncio
async def test_langgraph_6_node_rag_memory_pipeline():
    async with get_test_uow() as uow:
        graph = build_rag_memory_graph(uow)
        state: RAGMemoryState = {
            "challenge_id": 77,
            "query": "LSB Steganography PNG zsteg",
            "category": "Steganography",
            "difficulty": "easy",
            "tools": ["zsteg", "exiftool"],
            "top_k": 3,
            "raw_candidates": [],
            "ranked_memories": [],
            "context_text": "",
            "injected_knowledge": [],
            "context_token_count": 0,
            "solved_summary": "Solved LSB PNG challenge using zsteg -a to extract flag.",
            "reflection_payload": {
                "title": "Stego LSB Reflection",
                "failure_summary": "Initial exiftool scan yielded empty comment.",
                "lessons_learned": "Always follow up metadata check with zsteg bitplane inspection.",
                "incorrect_assumptions": ["Assumed flag was in EXIF metadata"],
                "improved_strategy": "Run zsteg on uncompressed PNG bitplanes.",
            },
            "stored_memory_ids": [],
        }
        result = await graph.ainvoke(state)
        assert len(result["stored_memory_ids"]) == 2
        assert "[Domain Knowledge]" in result["context_text"]


def test_post_challenge_auto_memory_update(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "ELF Memory Persistence Test",
            "description": "Verify solved challenge automatically persists to RAG memory.",
            "difficulty": "easy",
            "expected_category": "reverse",
            "points": 150,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    cid = ch_res.json()["data"]["id"]

    up_res = client.post(
        f"/api/v1/challenges/{cid}/upload",
        files=[("files", ("auto_mem.bin", b"\x7fELF\x00flag{auto_rag_saved}\x00", "application/octet-stream"))],
        headers=admin_token_headers,
    )
    assert up_res.status_code == 200

    sc_res = client.post(
        f"/api/v1/reasoning/{cid}/start",
        json={"initial_tool": "strings", "initial_arguments": ["-a"]},
        headers=admin_token_headers,
    )
    assert sc_res.status_code == 200
    assert sc_res.json()["session"]["status"] == "SUCCEEDED"

    # Confirm the solved challenge is now retrievable via RAG!
    rag_res = client.post(
        "/api/v1/rag/query",
        json={"query": f"Solved Challenge #{cid} strings", "top_k": 5},
        headers=admin_token_headers,
    )
    assert rag_res.status_code == 200
    titles = [r["title"] for r in rag_res.json()["results"]]
    assert any(f"#{cid}" in t for t in titles)
