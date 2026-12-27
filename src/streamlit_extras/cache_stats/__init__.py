from __future__ import annotations

import operator
import time
from datetime import date
from typing import TypedDict

import streamlit as st
from streamlit.errors import StreamlitAPIException

from .. import extra


class CacheStats(TypedDict):
    function_name: str
    cache_type: str
    hit_count: int
    miss_count: int
    hit_ratio: float
    total_compute_seconds: float
    average_compute_seconds: float


@extra
def get_cache_stats() -> list[CacheStats]:
    """Get hit, miss, and compute-time statistics for each cached function.

    Covers every function decorated with ``st.cache_data`` or
    ``st.cache_resource`` that has been called since the server started. The
    numbers are totals across all sessions, and clearing a cache doesn't reset
    them. Compute time covers cache misses, but not background refreshes.

    Requires Streamlit 1.67 or later. Streamlit has no public API for these
    numbers, so this reads the internal counters behind its
    ``/_stcore/metrics`` endpoint.

    Returns:
        list[CacheStats]: One dictionary per cached function, with the most
            total compute time first.

    Raises:
        StreamlitAPIException: If the installed Streamlit version doesn't
            provide cache metrics.
    """
    # Imported here so that the module still loads on older Streamlit versions.
    try:
        from streamlit.runtime.caching.cache_metrics import (
            CACHE_COMPUTE_DURATION_FAMILY,
            CACHE_LOOKUPS_FAMILY,
            get_cache_metrics,
        )
        from streamlit.runtime.stats import CounterStat, HistogramStat
    except ImportError as e:
        raise StreamlitAPIException(
            f"`get_cache_stats` needs the cache metrics added in Streamlit 1.67, "
            f"which Streamlit {st.__version__} doesn't provide."
        ) from e

    families = get_cache_metrics().get_stats([CACHE_LOOKUPS_FAMILY, CACHE_COMPUTE_DURATION_FAMILY])
    stats_by_function: dict[tuple[str, str], CacheStats] = {}

    for lookup in families.get(CACHE_LOOKUPS_FAMILY, []):
        if not isinstance(lookup, CounterStat) or not lookup.labels:
            continue
        key = (lookup.labels["cache_type"], lookup.labels["cache"])
        stats = stats_by_function.setdefault(
            key,
            CacheStats(
                function_name=key[1],
                cache_type=key[0].replace("st_", "st.", 1),
                hit_count=0,
                miss_count=0,
                hit_ratio=0.0,
                total_compute_seconds=0.0,
                average_compute_seconds=0.0,
            ),
        )
        if lookup.labels["result"] == "hit":
            stats["hit_count"] = int(lookup.value)
        else:
            stats["miss_count"] = int(lookup.value)

    for duration in families.get(CACHE_COMPUTE_DURATION_FAMILY, []):
        if not isinstance(duration, HistogramStat) or not duration.labels or duration.labels["trigger"] != "miss":
            continue
        stats = stats_by_function[duration.labels["cache_type"], duration.labels["cache"]]
        stats["total_compute_seconds"] = duration.observation_sum
        if duration.observation_count:
            stats["average_compute_seconds"] = duration.observation_sum / duration.observation_count

    # Streamlit also reports functions that are decorated but were never called.
    called = [stats for stats in stats_by_function.values() if stats["hit_count"] or stats["miss_count"]]
    for stats in called:
        stats["hit_ratio"] = stats["hit_count"] / (stats["hit_count"] + stats["miss_count"])

    return sorted(called, key=operator.itemgetter("total_compute_seconds"), reverse=True)


def example() -> None:
    @st.cache_data
    def load_data(rows: int) -> list[int]:
        time.sleep(0.5)
        return list(range(rows))

    rows = st.select_slider("Rows to load", options=[10, 100, 1000])
    load_data(rows)
    st.button("Rerun")

    st.dataframe(
        get_cache_stats(),
        column_order=["function_name", "hit_ratio", "hit_count", "miss_count", "average_compute_seconds"],
        column_config={
            "hit_ratio": st.column_config.ProgressColumn(format="percent"),
            "average_compute_seconds": st.column_config.NumberColumn(format="%.2f s"),
        },
    )


__title__ = "Cache stats"
__desc__ = "See how often each cached function hits or misses its cache, and how long it takes to compute."
__icon__ = "⏱️"
__examples__ = [example]
__author__ = "Tomo1912"
__created_at__ = date(2026, 12, 26)
__streamlit_min_version__ = "1.67.0"
__playground__ = False
