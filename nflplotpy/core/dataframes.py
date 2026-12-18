"""DataFrame-agnostic interoperability helpers powered by narwhals.

Allows nflplotpy functions to accept pandas, Polars, PyArrow, DuckDB, and other
narwhals-compatible DataFrames without forcing manual conversions on callers.
"""

from __future__ import annotations

from typing import Any, TypeVar

import narwhals as nw
import pandas as pd

DataFrameT = TypeVar("DataFrameT")


def is_dataframe_like(obj: Any) -> bool:
    """Return True if *obj* is a narwhals-compatible DataFrame or LazyFrame."""
    try:
        nw.from_native(obj, eager_only=False)
    except TypeError:
        return False
    return True


def to_narwhals_eager(data: Any) -> nw.DataFrame[Any]:
    """Convert any narwhals-compatible DataFrame/LazyFrame to an eager frame."""
    frame = nw.from_native(data, eager_only=False)
    if isinstance(frame, nw.LazyFrame):
        return frame.collect()
    return frame


def to_pandas(data: Any) -> pd.DataFrame:
    """Convert any narwhals-compatible DataFrame/LazyFrame to a pandas DataFrame.

    If *data* is already a pandas DataFrame, it is returned directly without copying.
    Falls back to a dictionary-of-lists conversion when ``pyarrow`` is not installed
    (e.g. Polars-only environments).
    """
    if isinstance(data, pd.DataFrame):
        return data
    frame = to_narwhals_eager(data)
    try:
        return frame.to_pandas()
    except ImportError:
        return pd.DataFrame(frame.to_dict(as_series=False))


def get_columns(data: Any) -> list[str]:
    """Return column names for a narwhals-compatible DataFrame/LazyFrame."""
    if isinstance(data, pd.DataFrame):
        return list(data.columns)
    return list(nw.from_native(data, eager_only=False).collect_schema().names())


def validate_required_columns(data: Any, required: list[str] | tuple[str, ...]) -> None:
    """Raise ValueError if any column in *required* is absent from *data*."""
    present = set(get_columns(data))
    missing = [col for col in required if col not in present]
    if missing:
        msg = f"Missing columns: {missing}"
        raise ValueError(msg)


def column_to_list(data: Any, column: str) -> list[Any]:
    """Extract a single column as a plain Python list."""
    if isinstance(data, pd.DataFrame):
        return data[column].tolist()
    return to_narwhals_eager(data).get_column(column).to_list()


def replace_column_values(
    data: DataFrameT, column: str, values: list[Any]
) -> DataFrameT:
    """Return a copy of *data* with *column* replaced by *values*, preserving type."""
    if isinstance(data, pd.DataFrame):
        df = data.copy()
        df[column] = values
        return df  # type: ignore[return-value]

    frame = to_narwhals_eager(data)
    new_series = nw.new_series(
        name=column,
        values=values,
        backend=nw.get_native_namespace(frame),
    )
    updated = frame.with_columns(new_series)
    return updated.to_native()  # type: ignore[return-value]
