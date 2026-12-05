import pytest
from novara.inference.memory import LocalMemoryStore, MemoryDisabledError

def test_memory_requires_explicit_opt_in(tmp_path):
    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    with pytest.raises(MemoryDisabledError):
        store.put("u1", "name", "A")

def test_memory_is_user_scoped_and_deletable(tmp_path):
    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    store.put("u1", "pref", "concise", enabled=True)
    store.put("u2", "pref", "detailed", enabled=True)
    assert store.get("u1", "pref", enabled=True)["value"] == "concise"
    assert store.get("u2", "pref", enabled=True)["value"] == "detailed"
    assert store.delete("u1", "pref", enabled=True)["deleted"] is True
    assert store.get("u1", "pref", enabled=True) is None
    assert store.get("u2", "pref", enabled=True)["value"] == "detailed"

def test_clear_only_deletes_current_user(tmp_path):
    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    store.put("u1", "a", "1", enabled=True)
    store.put("u1", "b", "2", enabled=True)
    store.put("u2", "a", "3", enabled=True)
    assert store.clear("u1", enabled=True)["deleted_count"] == 2
    assert store.list_keys("u1", enabled=True) == []
    assert store.list_keys("u2", enabled=True) == ["a"]

def test_memory_bounds_inputs(tmp_path):
    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    with pytest.raises(ValueError):
        store.put("u", "k", "x" * 4001, enabled=True)


def test_memory_update_replaces_value_without_duplicate_rows(tmp_path):
    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    store.put("u", "topic", "first", enabled=True)
    store.put("u", "topic", "second", enabled=True)
    assert store.list_keys("u", enabled=True) == ["topic"]
    assert store.get("u", "topic", enabled=True)["value"] == "second"
