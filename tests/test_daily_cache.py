import os
import time
import pytest
from financial_data_query.base import (
    daily_cache_path,
    is_fresh_today,
    ensure_daily_file,
)


def test_daily_cache_path_under_cache_dir(monkeypatch, tmp_path):
    import financial_data_query.base as base
    monkeypatch.setattr(base, "XLS_CACHE_DIR", str(tmp_path))
    assert daily_cache_path("foo.csv") == os.path.join(str(tmp_path), "foo.csv")


def test_is_fresh_today(tmp_path):
    missing = tmp_path / "nope"
    assert is_fresh_today(str(missing)) is False

    fresh = tmp_path / "fresh"
    fresh.write_bytes(b"x")
    assert is_fresh_today(str(fresh)) is True

    stale = tmp_path / "stale"
    stale.write_bytes(b"x")
    old = time.time() - 86400 * 3
    os.utime(str(stale), (old, old))
    assert is_fresh_today(str(stale)) is False


def test_ensure_daily_file_downloads_once_then_reuses(tmp_path):
    dest = tmp_path / "data.csv"
    calls = {"n": 0}

    def fetch():
        calls["n"] += 1
        return b"hello"

    ensure_daily_file(str(dest), fetch)
    assert dest.read_bytes() == b"hello"
    assert calls["n"] == 1

    # Same day: cached, no second download.
    ensure_daily_file(str(dest), fetch)
    assert calls["n"] == 1

    # Make it stale: re-download.
    old = time.time() - 86400 * 2
    os.utime(str(dest), (old, old))
    ensure_daily_file(str(dest), fetch)
    assert calls["n"] == 2


def test_ensure_daily_file_atomic_no_leftover_part(tmp_path):
    dest = tmp_path / "data.csv"
    ensure_daily_file(str(dest), lambda: b"data")
    leftovers = [f for f in os.listdir(tmp_path) if f.endswith(".part")]
    assert leftovers == []
