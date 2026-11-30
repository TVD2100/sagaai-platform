"""
Scenario: a skill installed before the catalog must not be installed twice.

A skill can reach an installation before the marketplace knows about it: the
bundled seeding pass puts the folder on disk, and the catalog later offers the
same skill under its own id. The user then presses Install on the catalog card.
The bundled folder and the catalog package carry the same files, so the catalog
must recognise the existing copy - never create a ``_2`` folder next to it and
never leave two rows describing one installation.

Given  a skill folder on disk whose content matches the catalog package, with
       the synthetic ``local/<folder>`` registry row the orphan seeding writes
       for a folder it did not install itself,
when   the user presses Install on the catalog card,
then   the existing folder is adopted, the registry holds one row for it and no
       suffixed folder appears.

The button handler is walked exactly as the page dispatches it: the plan decides
between ``conflicts.adopt()`` and the installer, and this scenario asserts that
the plan picks the adopt branch and that following it keeps one folder.
"""
import os
import sys
from pathlib import Path

import pytest  # noqa: F401 - pytest autouse fixtures

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tests.marketplace_fixtures import (  # noqa: E402
    make_catalog,
    make_entity,
    marketplace_data_dir,  # noqa: F401 - fixture
    serve_catalog,
)

SKILL_ID = "apple_vision_ocr"
CHANNEL = "main"

#: The files the bundled folder and the catalog package share. One skill, one
#: content: this is what makes the catalog copy adoptable instead of a stranger.
SKILL_FILES = {
    "SKILL.md": "# Apple Vision OCR\n\nOn-device OCR through the Vision framework.\n",
    "scripts/ocr.py": "print('ocr')\n",
    "scripts/ocr.swift": "// helper\n",
}


def _seed_pre_catalog_folder(skill_id: str = SKILL_ID) -> str:
    """Create a skill folder on disk plus the synthetic orphan row for it.

    This reproduces the state of an installation that seeded the bundled copy
    before the catalog offered the same skill: the folder exists with the
    bundled content, the skills library knows it, and the marketplace holds the
    ``local/<folder>`` row that ``seed_local_orphans`` writes for a folder it
    did not install itself.
    """
    from core import skills_library
    from core.marketplace import registry

    registry.ensure_tables()

    root = skills_library.ensure_skills_root()
    for rel_path, content in SKILL_FILES.items():
        full = os.path.join(root, skill_id, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(content)

    skills_library.register_skill(skill_id.replace("_", " ").title(), "", skill_id)

    # The orphan seeding pass derives the row from the folder on disk.
    seeded = registry.seed_local_orphans()
    assert [row["id"] for row in seeded] == [f"local/{skill_id}"]
    return skill_id


def _catalog_for(skill_id: str, tmp_path, base_url_factory):
    """Publish one catalog entry whose package repeats the bundled files."""
    entity, package = make_entity(
        entity_id=skill_id,
        version="1.0.0",
        runtime_slug=skill_id,
        files=dict(SKILL_FILES),
    )
    catalog_root = make_catalog(tmp_path / "catalog", [(entity, package)])
    return entity, base_url_factory(catalog_root)


def _press_install(entity: dict, base_url: str) -> dict:
    """Run the Install button handler exactly as the page dispatches it.

    The page resolves the plan first and routes the press: an ``adopt`` plan
    calls ``conflicts.adopt()``, anything else goes to the installer. Keeping
    that dispatch here means the scenario fails if the two ever disagree.
    """
    from core.marketplace import conflicts
    from core.marketplace.installer import install_skill
    from core.marketplace.source import MarketplaceSource

    plan = conflicts.resolve_plan(entity)
    if plan["action"] == "adopt":
        return conflicts.adopt(entity, channel=CHANNEL)
    return install_skill(
        entity, channel=CHANNEL, source=MarketplaceSource(base_url)
    )


class TestPreCatalogFolderIsAdoptedNotDuplicated:
    def test_the_card_promises_an_adoption(
        self, marketplace_data_dir, serve_catalog, tmp_path
    ):
        """The state the card renders must lead to the adopt branch."""
        from core.marketplace import conflicts

        skill_id = _seed_pre_catalog_folder()
        entity, _base_url = _catalog_for(skill_id, tmp_path, serve_catalog)

        plan = conflicts.resolve_plan(entity)

        assert plan["action"] == "adopt"
        state = plan["state"]
        # The orphan row describes this very folder, so it is not a stranger.
        assert state["slug_taken_by_other"] is False
        assert state["folder_exists"] is True
        assert state["installed"] is False

    def test_pressing_install_keeps_a_single_folder(
        self, marketplace_data_dir, serve_catalog, tmp_path
    ):
        """The press adopts the folder instead of creating a suffixed twin."""
        from core import skills_library
        from core.marketplace import registry

        skill_id = _seed_pre_catalog_folder()
        entity, base_url = _catalog_for(skill_id, tmp_path, serve_catalog)

        result = _press_install(entity, base_url)
        assert result.get("adopted") is True

        # One folder, and no suffixed sibling next to it.
        skills_root = skills_library.get_skills_root()
        folders = sorted(
            name for name in os.listdir(skills_root)
            if os.path.isdir(os.path.join(skills_root, name))
        )
        assert folders == [skill_id]

        # One registry row for the folder, carrying the catalog id.
        rows = [
            row for row in registry.list_installed("skill")
            if str(row.get("runtime_slug") or "") == skill_id
        ]
        assert len(rows) == 1
        assert rows[0]["id"] == skill_id
        assert registry.get_installed("skill", f"local/{skill_id}") is None

        # The showcase lists the skill once.
        listed = [
            skill for skill in skills_library.list_skills()
            if skill.get("folder") == skill_id
        ]
        assert len(listed) == 1

    def test_the_bundled_content_is_preserved(
        self, marketplace_data_dir, serve_catalog, tmp_path
    ):
        """Adoption rewrites the row, not the bytes the user already has."""
        from core import skills_library

        skill_id = _seed_pre_catalog_folder()
        entity, base_url = _catalog_for(skill_id, tmp_path, serve_catalog)

        _press_install(entity, base_url)

        skill_root = os.path.join(skills_library.get_skills_root(), skill_id)
        for rel_path, content in SKILL_FILES.items():
            with open(os.path.join(skill_root, rel_path), encoding="utf-8") as handle:
                assert handle.read() == content
