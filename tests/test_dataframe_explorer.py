from streamlit.testing.v1 import AppTest


def _explore_null_dataframe() -> None:
    import numpy as np
    import pandas as pd
    import streamlit as st

    from streamlit_extras.dataframe_explorer import dataframe_explorer

    df = pd.DataFrame(
        {
            "category": (["north", "south", None] * 8),
            "ordered_cat": pd.Categorical(["low", "high", None] * 8),
            "sparse_num": [1.0, 2.0] + [np.nan] * 22,
            "address": [f"Street {i}" if i % 2 == 0 else None for i in range(24)],
            "all_null": [np.nan] * 24,
        }
    )
    filtered = dataframe_explorer(df, case=False)
    st.caption(f"row_count={len(filtered)}")


def test_dataframe_explorer_handles_nulls_in_categorical_and_numeric_multiselect() -> None:
    at = AppTest.from_function(_explore_null_dataframe).run()
    assert not at.exception

    at.multiselect[0].select("sparse_num").run()
    assert not at.exception
    assert at.caption[0].value == "row_count=24"

    # Narrowing selection excludes NaN rows and deselected values
    at.multiselect[1].set_value([1.0]).run()
    assert not at.exception
    assert at.caption[0].value == "row_count=1"


def test_dataframe_explorer_handles_all_null_column_and_text_with_none() -> None:
    at = AppTest.from_function(_explore_null_dataframe).run()
    assert not at.exception

    at.multiselect[0].select("address").select("all_null").run()
    assert not at.exception
    assert at.caption[0].value == "row_count=24"

    # Searching a text column containing None does not fail or match missing values
    at.text_input[0].set_value("street").run()
    assert not at.exception
    assert at.caption[0].value == "row_count=12"

    at.text_input[0].set_value("none").run()
    assert not at.exception
    assert at.caption[0].value == "row_count=0"


def test_dataframe_explorer_handles_pandas_categorical_with_nulls() -> None:
    at = AppTest.from_function(_explore_null_dataframe).run()
    assert not at.exception

    at.multiselect[0].select("ordered_cat").run()
    assert not at.exception
    assert at.caption[0].value == "row_count=24"

    at.multiselect[1].set_value(["low"]).run()
    assert not at.exception
    assert at.caption[0].value == "row_count=8"
