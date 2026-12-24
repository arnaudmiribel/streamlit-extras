from datetime import date

from streamlit.testing.v1 import AppTest


def _explore_hourly_dataframe() -> None:
    import pandas as pd
    import streamlit as st

    from streamlit_extras.dataframe_explorer import dataframe_explorer

    df = pd.DataFrame({"time": pd.date_range("2026-01-01", "2026-01-10 23:00", freq="h")})
    filtered = dataframe_explorer(df)
    st.caption(f"{len(filtered)} rows from {filtered['time'].min()} to {filtered['time'].max()}")


def test_date_filter_includes_the_whole_last_day() -> None:
    at = AppTest.from_function(_explore_hourly_dataframe, default_timeout=30).run()
    at.multiselect[0].select("time").run()
    assert not at.exception
    assert at.caption[0].value == "240 rows from 2026-01-01 00:00:00 to 2026-01-10 23:00:00"

    at.date_input[0].set_value((date(2026, 1, 3), date(2026, 1, 4))).run()
    assert at.caption[0].value == "48 rows from 2026-01-03 00:00:00 to 2026-01-04 23:00:00"

    at.date_input[0].set_value((date(2026, 1, 5), date(2026, 1, 5))).run()
    assert at.caption[0].value == "24 rows from 2026-01-05 00:00:00 to 2026-01-05 23:00:00"
