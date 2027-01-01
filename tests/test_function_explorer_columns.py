import pytest
from streamlit.testing.v1 import AppTest

from streamlit_extras.function_explorer import function_explorer

APP = """
import streamlit as st
from streamlit_extras.function_explorer import function_explorer

def profile(
    name: str = "Ada",
    age: int = 36,
    city: str = "London",
    height: float = 1.7,
    newsletter: bool = True,
    favorite_color: str = "#5D43C3",
):
    st.write(f"{name}/{age}/{city}/{height}/{newsletter}/{favorite_color}")
"""

LABELS = ["name (str)", "age (int)", "city (str)", "height (float)", "newsletter (bool)", "favorite_color (str)"]


@pytest.mark.parametrize(
    ("col", "expected_rows"),
    [
        (None, []),
        (1, []),
        (2, [2, 2, 2]),
        (3, [3, 3]),
        (4, [4, 4]),
        (10, [6]),
    ],
)
def test_function_explorer_columns(col, expected_rows):
    call = "function_explorer(profile)" if col is None else f"function_explorer(profile, col={col})"
    app = AppTest.from_string(APP + call).run()

    assert not app.exception
    assert [element.label for element in app.main if hasattr(element, "label")] == LABELS
    rows = [
        [element for element in row if element.type == "column"]
        for row in app.main.children.values()
        if hasattr(row, "children")
    ]
    assert [len(row) for row in rows if row] == expected_rows
    assert app.markdown[-1].value == "Ada/36/London/1.7/True/#5D43C3"

    app.text_input[0].set_value("Grace")
    app.number_input[0].set_value(42)
    app.text_input[1].set_value("New York")
    app.number_input[1].set_value(1.8)
    app.checkbox[0].set_value(False)
    app.color_picker[0].set_value("#112233")
    app.run()
    assert not app.exception
    assert app.markdown[-1].value == "Grace/42/New York/1.8/False/#112233"


@pytest.mark.parametrize("col", [0, -1, True, 2.5, "2", None])
def test_function_explorer_rejects_invalid_col(col):
    with pytest.raises(ValueError, match="col must be a positive integer"):
        function_explorer(lambda: None, col=col)


def test_function_explorer_no_arguments():
    app = AppTest.from_string(
        """
import streamlit as st
from streamlit_extras.function_explorer import function_explorer
def ping():
    st.write("pong")
function_explorer(ping, col=2)
"""
    ).run()

    assert not app.exception
    assert not app.get("column")
    assert app.markdown[-1].value == "pong"
