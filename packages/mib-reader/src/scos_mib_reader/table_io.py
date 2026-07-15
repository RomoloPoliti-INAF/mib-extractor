from pathlib import Path

import pandas as pd

from .errors import MibSchemaError
from .schemas import SCHEMAS


def read_dat(path: str | Path) -> pd.DataFrame:
    """Read one tab-separated SCOS MIB table."""
    source = Path(path)
    table_name = source.stem.upper()
    schema = SCHEMAS.get(table_name)

    if source.stat().st_size == 0:
        columns = [column.name for column in schema] if schema else ["_EMPTY"]
        return pd.DataFrame(columns=columns)

    if schema is None:
        return pd.read_csv(
            source,
            header=None,
            sep="\t",
            encoding="ISO-8859-1",
            na_filter=False,
        )

    names = [column.name for column in schema]
    try:
        frame = pd.read_csv(
            source,
            header=None,
            names=names,
            dtype={column.name: column.dtype for column in schema},
            sep="\t",
            encoding="ISO-8859-1",
            na_filter=True,
        )
    except (TypeError, ValueError, pd.errors.ParserError) as exc:
        raise MibSchemaError(f"Cannot read {source.name}: {exc}") from exc

    for column in schema:
        frame[column.name] = frame[column.name].fillna(column.default)
    return frame
