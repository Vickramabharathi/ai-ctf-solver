"""
============================================
Workspace Service Unit Tests
============================================
Verifies:
- Creation of isolated workspace folder trees:
  /workspaces/challenge_{id}/
    ├── uploads/
    ├── analysis/
    ├── output/
    ├── logs/
    ├── reports/
    └── artifacts/
- File tree categorization and listing
- Resetting volatile directories while preserving uploads
- Complete workspace deletion from disk
============================================
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork
from app.services.workspace_service import WorkspaceService


@pytest.mark.asyncio
async def test_workspace_creation_lifecycle(db_session: AsyncSession, tmp_path):
    """Verifies physical directory creation and ORM record generation."""
    uow = SqlAlchemyUnitOfWork(lambda: db_session)
    ws_service = WorkspaceService(uow)
    # Redirect root to test tmp_path
    ws_service.root = tmp_path

    async with uow:
        challenge = await uow.challenges.create(
            title="Workspace Test Challenge",
            difficulty="easy",
            expected_category="web",
        )
        await uow.commit()

    # Create workspace
    workspace = await ws_service.create_workspace(challenge.id)
    assert workspace.challenge_id == challenge.id

    ws_dir = ws_service.get_workspace_dir(challenge.id)
    assert ws_dir.exists()

    expected_sections = ["uploads", "analysis", "output", "logs", "reports", "artifacts"]
    for sec in expected_sections:
        assert (ws_dir / sec).is_dir()

    # Populate a file into uploads and analysis
    (ws_dir / "uploads" / "target.elf").write_text("binary content")
    (ws_dir / "analysis" / "decompiled.c").write_text("int main(){}")
    (ws_dir / "logs" / "execution.log").write_text("scanner started")

    # List files
    tree = await ws_service.list_workspace_files(challenge.id)
    assert tree.total_files == 3
    assert len(tree.sections["uploads"]) == 1
    assert tree.sections["uploads"][0].name == "target.elf"
    assert len(tree.sections["analysis"]) == 1
    assert len(tree.sections["logs"]) == 1

    # Reset workspace: should clear volatile analysis & logs but PRESERVE uploads!
    await ws_service.reset_workspace(challenge.id)

    assert (ws_dir / "uploads" / "target.elf").exists()
    assert not (ws_dir / "analysis" / "decompiled.c").exists()
    assert not (ws_dir / "logs" / "execution.log").exists()
    assert (ws_dir / "analysis").is_dir()  # Subdirectory is recreated empty

    # Delete workspace
    deleted = await ws_service.delete_workspace(challenge.id)
    assert deleted is True
    assert not ws_dir.exists()
