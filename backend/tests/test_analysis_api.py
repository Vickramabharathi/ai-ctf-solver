"""
============================================
Analysis API Integration Tests
============================================
End-to-end integration tests for the Challenge Intelligence Engine:
Triggers analysis, verifies result normalization, queries plugins,
evidence items, IOC flags, and AI summaries.
============================================
"""

from fastapi.testclient import TestClient


class TestAnalysisAPI:
    """Tests Analysis API routes under /api/v1/analysis."""

    def test_analysis_pipeline_full_lifecycle(
        self,
        client: TestClient,
        admin_token_headers: dict[str, str],
    ):
        """
        Full lifecycle test:
        1. Create challenge
        2. Upload a challenge file with flag and suspicious payload
        3. Trigger static analysis
        4. Query job status
        5. Verify normalized plugin results
        6. Verify discovered flag in IOCs
        7. Verify evidence items and severity scoring
        8. Verify AI-ready intelligence summary
        """
        # 1. Create Challenge
        create_res = client.post(
            "/api/v1/challenges",
            json={
                "title": "Reverse Engineering Puzzle 01",
                "description": "Crack the binary and extract the hidden flag.",
                "difficulty": "medium",
                "expected_category": "reverse",
                "points": 250,
            },
            headers=admin_token_headers,
        )
        assert create_res.status_code == 201
        challenge_id = create_res.json()["data"]["id"]

        # 2. Upload Challenge File containing a flag and shellcode signature
        file_payload = (
            b"Hello CTF Analyst!\n"
            b"Here is the target key: flag{s3cur3_st4t1c_4n4lys1s_fl4g_2026}\n"
            b"Connecting to: http://c2.evil-corp.com/beacon\n"
            b"Hash: 5d41402abc4b2a76b9719d911017c592\n"
        )
        upload_res = client.post(
            f"/api/v1/challenges/{challenge_id}/upload",
            files=[("files", ("chall.txt", file_payload, "text/plain"))],
            headers=admin_token_headers,
        )
        assert upload_res.status_code == 200

        # 3. Start Static Analysis
        start_res = client.post(
            f"/api/v1/analysis/{challenge_id}/start",
            json={"enabled_plugins": ["file", "strings", "entropy", "ioc", "hashid", "binwalk"]},
            headers=admin_token_headers,
        )
        assert start_res.status_code == 202
        job_data = start_res.json()
        job_id = job_data["id"]
        assert job_data["status"] == "COMPLETED"
        assert job_data["total_files_analyzed"] >= 1

        # 4. GET /api/v1/analysis/{id}
        job_res = client.get(
            f"/api/v1/analysis/{job_id}",
            headers=admin_token_headers,
        )
        assert job_res.status_code == 200
        assert job_res.json()["status"] == "COMPLETED"

        # 5. GET /api/v1/analysis/{id}/results
        results_res = client.get(
            f"/api/v1/analysis/{job_id}/results",
            headers=admin_token_headers,
        )
        assert results_res.status_code == 200
        results = results_res.json()
        assert len(results) >= 3
        # Check normalization structure
        for r in results:
            assert "plugin_name" in r
            assert "status" in r
            assert "confidence" in r
            assert "execution_time" in r
            assert "findings" in r
            assert "recommendations" in r

        # 6. GET /api/v1/analysis/{id}/iocs
        iocs_res = client.get(
            f"/api/v1/analysis/{job_id}/iocs",
            headers=admin_token_headers,
        )
        assert iocs_res.status_code == 200
        iocs = iocs_res.json()
        flag_iocs = [i for i in iocs if i["indicator_type"] == "FLAG"]
        assert len(flag_iocs) >= 1
        assert "flag{s3cur3_st4t1c_4n4lys1s_fl4g_2026}" in [f["value"] for f in flag_iocs]

        # 7. GET /api/v1/analysis/{id}/evidence
        evidence_res = client.get(
            f"/api/v1/analysis/{job_id}/evidence",
            headers=admin_token_headers,
        )
        assert evidence_res.status_code == 200
        evidence_list = evidence_res.json()
        assert len(evidence_list) >= 1
        assert any(e["severity"] == "CRITICAL" for e in evidence_list)

        # 8. GET /api/v1/analysis/{id}/plugins
        plugins_res = client.get(
            f"/api/v1/analysis/{job_id}/plugins",
            headers=admin_token_headers,
        )
        assert plugins_res.status_code == 200
        plugins_list = plugins_res.json()
        assert len(plugins_list) >= 5

        # 9. GET /api/v1/analysis/{id}/summary
        summary_res = client.get(
            f"/api/v1/analysis/{job_id}/summary",
            headers=admin_token_headers,
        )
        assert summary_res.status_code == 200
        summary = summary_res.json()
        assert summary["job_id"] == job_id
        assert summary["status"] == "COMPLETED"
        assert "flag{s3cur3_st4t1c_4n4lys1s_fl4g_2026}" in summary["flags_found"]
        assert len(summary["key_findings"]) >= 1

    def test_start_analysis_nonexistent_challenge_returns_404(
        self,
        client: TestClient,
        admin_token_headers: dict[str, str],
    ):
        """Attempting to analyze a non-existent challenge should return 404."""
        res = client.post(
            "/api/v1/analysis/99999/start",
            headers=admin_token_headers,
        )
        assert res.status_code == 404

    def test_get_nonexistent_job_returns_404(
        self,
        client: TestClient,
        admin_token_headers: dict[str, str],
    ):
        """Querying a non-existent job ID should return 404."""
        res = client.get(
            "/api/v1/analysis/99999",
            headers=admin_token_headers,
        )
        assert res.status_code == 404

    def test_unauthenticated_access_rejected(self, client: TestClient):
        """Unauthenticated requests must be rejected with 401."""
        res = client.get("/api/v1/analysis/1")
        assert res.status_code == 401
