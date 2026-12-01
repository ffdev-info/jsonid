"""Identify native screenplay projects independently of layout or cast size."""

import pytest

from src.jsonid import registry, registry_data


def test_story_loom_schema_one():
    """Require the writer's structural markers, including on an empty project."""
    entry = next(
        item for item in registry_data.registry() if item.identifier == "jrid:0086"
    )
    shape = {
        "characters": [],
        "narration": {"narrator_voice": "test"},
        "scene_meta": {},
        "blocks": [],
        "schema_version": 1,
        "pronunciation_overrides": [],
    }
    assert registry.process_markers(entry, shape)
    for key in shape:
        partial = shape.copy()
        del partial[key]
        assert not registry.process_markers(entry, partial)
    for changed in [
        {"schema_version": "1"},
        {"schema_version": 2},
        {"blocks": {}},
        {"scene_meta": []},
        {"narration": {}},
        {"narration": [], "narrator_voice": "test"},
    ]:
        assert not registry.process_markers(entry, {**shape, **changed})


@pytest.mark.parametrize(
    "fields",
    [
        {"schema_version": 1, "blocks": []},
        {"schema_version": 1, "characters": [], "scene_meta": {}},
    ],
)
def test_other_json_is_not_a_screenplay(fields):
    """Generic names alone cannot establish a match."""
    entry = next(
        item for item in registry_data.registry() if item.identifier == "jrid:0086"
    )
    assert not registry.process_markers(entry, fields)
