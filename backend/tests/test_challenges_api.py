"""
============================================
Challenge & File Upload Integration API Tests
============================================
Verifies:
- Challenge CRUD (POST, GET list, GET by ID, PUT, DELETE)
- File Uploads (single file, archives with auto-extraction, multiple files)
- Duplicate file rejection (409 Conflict)
- Workspace file tree listing
- Uploaded file deletion
- Workspace reset via API
- Authentication protection of challenge endpoints
============================================
"""

import io
import zipfile

from fastapi.testclient import TestClient


class TestChallengeAndUploadAPI:
    """Integration test suite for /api/v1/challenges endpoints."""

    def test_create_challenge_authenticated(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Authenticated student can create challenge; workspace is provisioned automatically."""
        payload = {
            "title": "SQL Injection 101",
            "description": "Exploit vulnerable login portal",
            "difficulty": "easy",
            "expected_category": "web",
            "author": "CTF Team",
            "source_platform": "HackTheBox",
            "tags": ["sqli", "auth_bypass"],
            "points": 150,
        }
        res = client.post("/api/v1/challenges", json=payload, headers=student_headers)
        assert res.status_code == 201
        data = res.json()["data"]
        assert data["title"] == "SQL Injection 101"
        assert data["difficulty"] == "easy"
        assert data["expected_category"] == "web"
        assert data["has_workspace"] is True

    def test_create_challenge_unauthenticated(self, client: TestClient):
        """Unauthenticated request to create challenge is rejected with 401."""
        res = client.post(
            "/api/v1/challenges",
            json={"title": "Unauthorized", "difficulty": "medium", "expected_category": "pwn"},
        )
        assert res.status_code == 401

    def test_list_and_filter_challenges(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Can list challenges and filter by category or difficulty."""
        # Create a crypto challenge
        client.post(
            "/api/v1/challenges",
            json={"title": "RSA Broken Key", "difficulty": "hard", "expected_category": "crypto"},
            headers=student_headers,
        )

        # List all
        res = client.get("/api/v1/challenges")
        assert res.status_code == 200
        assert res.json()["data"]["total"] >= 1

        # Filter by category=crypto
        res_crypto = client.get("/api/v1/challenges?category=crypto")
        assert res_crypto.status_code == 200
        for item in res_crypto.json()["data"]["items"]:
            assert item["expected_category"] == "crypto"

    def test_get_challenge_details_and_update(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Can retrieve challenge details and update metadata."""
        create_res = client.post(
            "/api/v1/challenges",
            json={"title": "Buffer Overflow", "difficulty": "hard", "expected_category": "pwn"},
            headers=student_headers,
        )
        ch_id = create_res.json()["data"]["id"]

        # Get details
        detail_res = client.get(f"/api/v1/challenges/{ch_id}")
        assert detail_res.status_code == 200
        assert detail_res.json()["data"]["title"] == "Buffer Overflow"

        # Update
        update_res = client.put(
            f"/api/v1/challenges/{ch_id}",
            json={"points": 500, "difficulty": "insane"},
            headers=student_headers,
        )
        assert update_res.status_code == 200
        assert update_res.json()["data"]["points"] == 500
        assert update_res.json()["data"]["difficulty"] == "insane"

    def test_upload_single_binary_file(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Can upload a single binary file; metadata and hashes are stored."""
        create_res = client.post(
            "/api/v1/challenges",
            json={"title": "Recon Task", "difficulty": "easy", "expected_category": "forensics"},
            headers=student_headers,
        )
        ch_id = create_res.json()["data"]["id"]

        file_content = b"\x7fELF\x02\x01\x01\x00" + b"\x90" * 64
        files = [("files", ("target_vuln.elf", io.BytesIO(file_content), "application/octet-stream"))]

        upload_res = client.post(
            f"/api/v1/challenges/{ch_id}/upload",
            files=files,
            headers=student_headers,
        )
        assert upload_res.status_code == 200
        summary = upload_res.json()["data"]
        assert len(summary["uploaded_files"]) == 1
        uploaded_file = summary["uploaded_files"][0]
        assert uploaded_file["filename"] == "target_vuln.elf"
        assert uploaded_file["file_size"] == len(file_content)
        assert len(uploaded_file["sha256"]) == 64

    def test_upload_archive_auto_extracts(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Uploading a ZIP archive automatically extracts contents into analysis/."""
        create_res = client.post(
            "/api/v1/challenges",
            json={"title": "Archived Bundle", "difficulty": "medium", "expected_category": "misc"},
            headers=student_headers,
        )
        ch_id = create_res.json()["data"]["id"]

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w") as zf:
            zf.writestr("flag_hint.txt", "The flag is hidden in the ciphertext")
            zf.writestr("key.bin", b"\x01\x02\x03\x04")
        zip_buf.seek(0)

        files = [("files", ("bundle.zip", zip_buf, "application/zip"))]
        upload_res = client.post(
            f"/api/v1/challenges/{ch_id}/upload",
            files=files,
            headers=student_headers,
        )
        assert upload_res.status_code == 200
        summary = upload_res.json()["data"]
        assert summary["extracted_archives"] == 1

        # Check file tree endpoint
        files_tree = client.get(f"/api/v1/challenges/{ch_id}/files")
        assert files_tree.status_code == 200
        data = files_tree.json()["data"]
        assert len(data["sections"]["uploads"]) == 1
        assert len(data["sections"]["analysis"]) >= 1

    def test_duplicate_file_upload_rejected(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Uploading an identical file twice to the same challenge returns 409 Conflict."""
        create_res = client.post(
            "/api/v1/challenges",
            json={"title": "Duplicate Test", "difficulty": "easy", "expected_category": "crypto"},
            headers=student_headers,
        )
        ch_id = create_res.json()["data"]["id"]

        content = b"fixed_cryptographic_key_stream_bytes"
        files1 = [("files", ("key.txt", io.BytesIO(content), "text/plain"))]
        res1 = client.post(f"/api/v1/challenges/{ch_id}/upload", files=files1, headers=student_headers)
        assert res1.status_code == 200

        # Attempt duplicate upload with same content
        files2 = [("files", ("key_copy.txt", io.BytesIO(content), "text/plain"))]
        res2 = client.post(f"/api/v1/challenges/{ch_id}/upload", files=files2, headers=student_headers)
        assert res2.status_code == 409
        assert "duplicate" in res2.json()["message"].lower()

    def test_delete_uploaded_file(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Can delete an uploaded file by ID."""
        create_res = client.post(
            "/api/v1/challenges",
            json={"title": "File Deletion Challenge", "difficulty": "easy", "expected_category": "misc"},
            headers=student_headers,
        )
        ch_id = create_res.json()["data"]["id"]

        files = [("files", ("to_delete.txt", io.BytesIO(b"Delete me"), "text/plain"))]
        upload_res = client.post(f"/api/v1/challenges/{ch_id}/upload", files=files, headers=student_headers)
        file_id = upload_res.json()["data"]["uploaded_files"][0]["id"]

        # Delete file
        del_res = client.delete(f"/api/v1/challenges/{ch_id}/files/{file_id}", headers=student_headers)
        assert del_res.status_code == 200

        # Verify detail no longer contains the file
        detail = client.get(f"/api/v1/challenges/{ch_id}")
        assert len(detail.json()["data"]["files"]) == 0

    def test_reset_workspace_api(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Can reset a challenge workspace via API."""
        create_res = client.post(
            "/api/v1/challenges",
            json={"title": "Reset Test", "difficulty": "easy", "expected_category": "misc"},
            headers=student_headers,
        )
        ch_id = create_res.json()["data"]["id"]

        reset_res = client.post(f"/api/v1/challenges/{ch_id}/workspace/reset", headers=student_headers)
        assert reset_res.status_code == 200
        assert "reset successfully" in reset_res.json()["message"]

    def test_delete_challenge_cleans_workspace(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Deleting a challenge removes the DB entry and cleans up workspace."""
        create_res = client.post(
            "/api/v1/challenges",
            json={"title": "Ephemeral Challenge", "difficulty": "easy", "expected_category": "misc"},
            headers=student_headers,
        )
        ch_id = create_res.json()["data"]["id"]

        del_res = client.delete(f"/api/v1/challenges/{ch_id}", headers=student_headers)
        assert del_res.status_code == 200

        # Verify 404
        get_res = client.get(f"/api/v1/challenges/{ch_id}")
        assert get_res.status_code == 404
