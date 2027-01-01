import inspect
from collections.abc import Callable
from contextlib import nullcontext
from datetime import date
from typing import Any, get_args

import pandas as pd
import streamlit as st

from .. import extra


def get_arg_details(func: Callable[..., Any]) -> list[dict[str, Any]]:
    signature = inspect.signature(func)
    return [{"argument": k, "type_hint": v.annotation, "default": v.default} for k, v in signature.parameters.items()]


def is_empty(argument_attribute: Any) -> bool:
    return argument_attribute is inspect.Parameter.empty


def get_arg_from_session_state(func_name: str, argument: str) -> Any:
    if func_name in st.session_state and "inputs" in st.session_state[func_name]:
        return st.session_state[func_name]["inputs"][argument]
    return None


@extra
def function_explorer(func: Callable[..., Any], *, col: int = 1) -> None:
    """Gives a Streamlit UI to any function.

    Args:
        func (callable): Python function
        col (int): Maximum number of input columns per row. Defaults to one.

    Raises:
        ValueError: If col is not a positive integer.
        Exception: If a type hint is encountered that is not supported.
    """

    if isinstance(col, bool) or not isinstance(col, int) or col < 1:
        raise ValueError("col must be a positive integer")

    args = get_arg_details(func)
    col = min(col, len(args))
    inputs: dict[str, Any] = {}

    st.write("##### Inputs")
    st.write(f"Go ahead and play with `{func.__name__}` parameters, see how they change the output!")

    columns = []
    for index, argument_info in enumerate(args):
        if col > 1 and index % col == 0:
            # One horizontal block per row keeps visual and keyboard order aligned.
            columns = st.columns(col)
        with columns[index % col] if col > 1 else nullcontext():
            argument, type_hint, default = argument_info.values()
            label = argument if not is_empty(default) else f"{argument}*"

            if is_empty(type_hint):
                default = (
                    get_arg_from_session_state(func.__name__, argument) or default
                    if not is_empty(default)
                    else "Sample string"
                )
                inputs[argument] = st.text_input(label, value=default)
            else:
                if hasattr(type_hint, "__name__"):
                    label += f" ({type_hint.__name__})"
                elif str(type_hint).startswith("typing.Literal"):
                    label += " (typing.Literal)"
                else:
                    raise Exception(f"Not sure how to handle {type_hint}")
                if type_hint is int:
                    default = get_arg_from_session_state(func.__name__, argument) or (
                        default if not is_empty(default) else 12
                    )
                    inputs[argument] = st.number_input(label, step=1, value=default)
                elif type_hint is float:
                    default = (
                        get_arg_from_session_state(func.__name__, argument) or default
                        if not is_empty(default)
                        else 12.0
                    )
                    inputs[argument] = st.number_input(label, value=default)
                elif type_hint is str:
                    if argument.endswith("_color"):
                        default = (
                            get_arg_from_session_state(func.__name__, argument) or default
                            if not is_empty(default)
                            else "#000000"
                        )
                        inputs[argument] = st.color_picker(label, value=default)
                    else:
                        default = (
                            get_arg_from_session_state(func.__name__, argument) or default
                            if not is_empty(default)
                            else "Sample string"
                        )
                        inputs[argument] = st.text_input(label, value=default)
                elif type_hint is bool:
                    default = (
                        get_arg_from_session_state(func.__name__, argument) or default
                        if not is_empty(default)
                        else True
                    )
                    inputs[argument] = st.checkbox(label, value=default)
                elif type_hint is pd.DataFrame:
                    inputs[argument] = get_arg_from_session_state(func.__name__, argument) or pd.DataFrame(["abcde"])
                elif str(type_hint).startswith("typing.Literal"):
                    options = get_args(type_hint)
                    default = (
                        get_arg_from_session_state(func.__name__, argument) or default
                        if not is_empty(default)
                        else options[0]
                    )
                    idx = options.index(default)
                    inputs[argument] = st.selectbox(label, options, index=idx)
                else:
                    st.warning(f"`function_explorer` does not support type {type_hint}")

    st.write("##### Output")
    func(**inputs)
    if func.__name__ not in st.session_state:
        st.session_state[func.__name__] = {}
    st.session_state[func.__name__]["inputs"] = inputs


def example() -> None:
    def foo(age: int, name: str, image_url: str = "http://placekitten.com/120/120") -> None:
        st.write(f"Hey! My name is {name} and I'm {age} years old")
        st.write("Here's a picture")
        st.image(image_url)

    function_explorer(foo)


def example_multi_columns() -> None:
    def profile(
        name: str = "Ada",
        age: int = 36,
        city: str = "London",
        height: float = 1.7,
        newsletter: bool = True,
        favorite_color: str = "#5D43C3",
    ) -> None:
        st.write(
            {
                "name": name,
                "age": age,
                "city": city,
                "height": height,
                "newsletter": newsletter,
                "favorite_color": favorite_color,
            }
        )

    function_explorer(profile, col=2)


__title__ = "Function explorer"
__desc__ = "Give a UI to any Python function! Very alpha though"
__icon__ = "👩‍🚀"
__examples__ = [example, example_multi_columns]
__author__ = "Arnaud Miribel"
__created_at__ = date(2022, 8, 24)
