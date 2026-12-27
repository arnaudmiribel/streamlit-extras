import sys
import time

import pytest
import streamlit as st
from streamlit.errors import StreamlitAPIException
from streamlit.testing.v1 import AppTest

from streamlit_extras.cache_stats import CacheStats, get_cache_stats

METRICS_MODULE = "streamlit.runtime.caching.cache_metrics"


@pytest.fixture
def cache_metrics(monkeypatch):
    # Start each test with an empty metrics registry.
    module = pytest.importorskip(METRICS_MODULE, reason="Cache metrics need Streamlit 1.67+")
    monkeypatch.setattr(module, "_cache_metrics", module.CacheMetrics())
    return module


def stats_for(name: str) -> CacheStats:
    matches = [stats for stats in get_cache_stats() if stats["function_name"].endswith(name)]
    assert len(matches) == 1
    return matches[0]


@pytest.mark.usefixtures("cache_metrics")
def test_no_cached_functions():
    assert get_cache_stats() == []


@pytest.mark.usefixtures("cache_metrics")
def test_uncalled_functions_are_left_out():
    @st.cache_data
    def never_called():
        return 1

    assert callable(never_called)
    assert get_cache_stats() == []


@pytest.mark.usefixtures("cache_metrics")
@pytest.mark.parametrize("cache_type", ["cache_data", "cache_resource"])
def test_counts_hits_and_misses(cache_type):
    @getattr(st, cache_type)
    def double(value):
        return value * 2

    double(1)
    double(1)
    double(1)
    double(2)

    stats = stats_for("double")
    assert stats["cache_type"] == f"st.{cache_type}"
    assert stats["hit_count"] == 2
    assert stats["miss_count"] == 2
    assert stats["hit_ratio"] == pytest.approx(0.5)


@pytest.mark.usefixtures("cache_metrics")
def test_compute_time_covers_misses_only():
    @st.cache_data
    def slow(value):
        time.sleep(0.05)
        return value

    slow(1)
    slow(2)
    computed = stats_for("slow")
    assert computed["total_compute_seconds"] >= 0.1
    assert computed["average_compute_seconds"] == pytest.approx(computed["total_compute_seconds"] / 2)

    slow(1)
    assert stats_for("slow")["total_compute_seconds"] == computed["total_compute_seconds"]


def test_background_refreshes_are_excluded(cache_metrics):
    from streamlit.runtime.caching.cache_type import CacheType

    metrics = cache_metrics.get_cache_metrics().get_function_metrics(CacheType.DATA, "app.refreshed")
    metrics.record_miss()
    metrics.record_compute_duration(1.0, "miss")
    metrics.record_compute_duration(5.0, "refresh")

    assert stats_for("refreshed")["total_compute_seconds"] == pytest.approx(1.0)


def test_sorted_by_total_compute_time(cache_metrics):
    from streamlit.runtime.caching.cache_type import CacheType

    for name, seconds in [("app.fast", 1.0), ("app.slow", 3.0), ("app.medium", 2.0)]:
        metrics = cache_metrics.get_cache_metrics().get_function_metrics(CacheType.DATA, name)
        metrics.record_miss()
        metrics.record_compute_duration(seconds)

    assert [stats["function_name"] for stats in get_cache_stats()] == ["app.slow", "app.medium", "app.fast"]


@pytest.mark.usefixtures("cache_metrics")
def test_clearing_a_cache_keeps_its_stats():
    @st.cache_data
    def double(value):
        return value * 2

    double(1)
    double.clear()
    double(1)

    assert stats_for("double")["miss_count"] == 2


def test_unsupported_streamlit_version(monkeypatch):
    monkeypatch.setitem(sys.modules, METRICS_MODULE, None)

    with pytest.raises(StreamlitAPIException, match=r"Streamlit 1\.67"):
        get_cache_stats()


@pytest.mark.usefixtures("cache_metrics")
def test_example_runs():
    def app():
        from streamlit_extras.cache_stats import example

        example()

    at = AppTest.from_function(app).run()
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception

    stats = at.dataframe[0].value.set_index("function_name")
    load_data = stats.loc[stats.index.str.endswith("load_data")].iloc[0]
    assert (load_data["hit_count"], load_data["miss_count"]) == (1, 1)
