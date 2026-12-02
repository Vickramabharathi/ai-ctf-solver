"""
============================================
Docker Sandbox Driver & Isolation Tests
============================================
Verifies hardened Docker container flags (--rm, --cpus, --memory,
--network=none, --cap-drop=ALL, no-new-privileges, workspace volume mounts),
timeout handling, and container destruction.
============================================
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.sandbox.docker_config import SandboxConfig
from app.sandbox.docker_driver import DockerDriver


@pytest.mark.asyncio
async def test_docker_driver_enforces_hardened_flags(tmp_path: Path):
    config = SandboxConfig(
        cpu_quota=1.0,
        memory_limit="512m",
        timeout_seconds=30,
        default_image="ctf-tool-sandbox:latest",
    )
    driver = DockerDriver(config)
    driver._is_docker_available = True  # Force docker container codepath

    mock_process = MagicMock()
    mock_process.returncode = 0
    mock_process.communicate = AsyncMock(return_value=(b"ELF 64-bit", b""))

    with patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=mock_process)) as mock_exec:
        result = await driver.run_in_sandbox(
            command=["file", "uploads/chall.bin"],
            workspace_dir=tmp_path,
            timeout=30,
            network_enabled=False,
        )

    assert result.exit_code == 0
    assert result.stdout == "ELF 64-bit"
    assert not result.timed_out

    called_args = mock_exec.call_args[0]
    assert called_args[0] == "docker"
    assert called_args[1] == "run"
    assert "--rm" in called_args
    assert "--cpus=1.0" in called_args
    assert "--memory=512m" in called_args
    assert "--network=none" in called_args
    assert "--cap-drop=ALL" in called_args
    assert "no-new-privileges:true" in called_args
    assert f"{tmp_path.resolve()}:/workspace:rw" in called_args
    assert "ctf-tool-sandbox:latest" in called_args
    assert called_args[-2:] == ("file", "uploads/chall.bin")


@pytest.mark.asyncio
async def test_docker_driver_enables_bridge_when_required(tmp_path: Path):
    driver = DockerDriver()
    driver._is_docker_available = True

    mock_process = MagicMock()
    mock_process.returncode = 0
    mock_process.communicate = AsyncMock(return_value=(b"80/tcp open http", b""))

    with patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=mock_process)) as mock_exec:
        result = await driver.run_in_sandbox(
            command=["nmap", "-sT", "127.0.0.1"],
            workspace_dir=tmp_path,
            network_enabled=True,
        )

    assert result.exit_code == 0
    called_args = mock_exec.call_args[0]
    assert "--network=bridge" in called_args


@pytest.mark.asyncio
async def test_docker_driver_timeout_kills_and_cleans_container(tmp_path: Path):
    driver = DockerDriver()
    driver._is_docker_available = True

    mock_process = MagicMock()
    mock_process.kill = MagicMock()
    mock_process.communicate = AsyncMock(side_effect=TimeoutError())

    cleanup_process = MagicMock()
    cleanup_process.wait = AsyncMock(return_value=0)

    with patch(
        "asyncio.create_subprocess_exec",
        new=AsyncMock(side_effect=[mock_process, cleanup_process]),
    ) as mock_exec:
        result = await driver.run_in_sandbox(
            command=["strings", "huge.bin"],
            workspace_dir=tmp_path,
            timeout=1,
        )

    assert result.timed_out is True
    assert result.exit_code == -1
    assert "timed out" in result.stderr.lower()
    mock_process.kill.assert_called_once()
    assert mock_exec.call_count == 2
    cleanup_args = mock_exec.call_args_list[1][0]
    assert cleanup_args[:3] == ("docker", "rm", "-f")
