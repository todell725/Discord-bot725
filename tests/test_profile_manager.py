import tempfile
import os

import pytest

# Override profiles dir for tests
_tmp = tempfile.mkdtemp()
os.environ["PROFILES_DIR"] = _tmp

from memory.profile_manager import MAX_MEMORY_NOTES, ProfileManager, UserProfile


@pytest.fixture
def manager(tmp_path):
    os.environ["PROFILES_DIR"] = str(tmp_path)
    # Force reload settings
    from config.settings import Settings
    import config.settings
    config.settings.settings = Settings()
    mgr = ProfileManager()
    mgr._cache.clear()
    return mgr


def test_create_default_profile(manager):
    profile = manager.load(12345, display_name="TestUser")
    assert profile.user_id == 12345
    assert profile.display_name == "TestUser"
    assert profile.relationship_score == 0
    assert profile.turn_count == 0


def test_save_and_reload(manager):
    profile = manager.load(99999, display_name="Reloader")
    profile.relationship_score = 42
    manager.save(profile)
    manager._cache.clear()
    reloaded = manager.load(99999)
    assert reloaded.relationship_score == 42


def test_add_memory_note(manager):
    manager.load(11111, display_name="NoteUser")
    manager.add_memory_note(11111, "Likes cats")
    profile = manager.load(11111)
    assert "Likes cats" in profile.memory_notes


def test_memory_notes_capped(manager):
    manager.load(22222, display_name="CapUser")
    for i in range(60):
        manager.add_memory_note(22222, f"Note {i}")
    profile = manager.load(22222)
    assert len(profile.memory_notes) == MAX_MEMORY_NOTES


def test_relationship_score_clamped_high(manager):
    manager.load(33333, display_name="HighScore")
    manager.update_relationship_score(33333, 200)
    profile = manager.load(33333)
    assert profile.relationship_score == 100


def test_relationship_score_clamped_low(manager):
    manager.load(44444, display_name="LowScore")
    manager.update_relationship_score(44444, -50)
    profile = manager.load(44444)
    assert profile.relationship_score == 0


def test_increment_turns(manager):
    manager.load(55555, display_name="TurnUser")
    count = manager.increment_turns(55555)
    assert count == 1
    count = manager.increment_turns(55555)
    assert count == 2


def test_reset_profile(manager):
    manager.load(66666, display_name="ResetUser")
    manager.update_relationship_score(66666, 50)
    manager.add_memory_note(66666, "Important fact")
    manager.reset(66666)
    profile = manager.load(66666)
    assert profile.relationship_score == 0
    assert profile.memory_notes == []
    assert profile.display_name == "ResetUser"


def test_summary_text(manager):
    profile = manager.load(77777, display_name="SummaryUser")
    profile.preferences = ["cats", "gothic art"]
    profile.personality_summary = "Introverted and creative"
    manager.save(profile)
    text = profile.summary_text()
    assert "SummaryUser" in text
    assert "cats" in text
    assert "Introverted" in text
