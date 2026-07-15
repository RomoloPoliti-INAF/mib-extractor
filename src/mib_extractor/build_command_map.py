from __future__ import annotations

import logging
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from .mib_reader import MibDb_Essential
from .telecommand_definition import Telecommand


def normalize_apids(apid: int | Iterable[int]) -> list[int]:
    """Return a sorted, unique and non-empty APID list."""
    values = [apid] if isinstance(apid, int) else list(apid)
    normalized = sorted(set(int(value) for value in values))
    if not normalized:
        raise ValueError("At least one APID is required.")
    if any(value < 0 for value in normalized):
        raise ValueError("APID values must be non-negative integers.")
    return normalized


def build_command_map_table(
    mib: MibDb_Essential, apid: int | Iterable[int]
) -> pd.DataFrame:
    """Build a serializable command table for one or more APIDs."""
    from .mib_reader import get_commands_by_apid

    frames = [
        get_commands_by_apid(mib=mib, apid=value) for value in normalize_apids(apid)
    ]
    return pd.concat(frames, ignore_index=True)


def build_telecommands(
    mib: MibDb_Essential, apid: int | Iterable[int]
) -> list[Telecommand]:
    from .telecommand_loader import dataframe_to_telecommands

    command_table = build_command_map_table(mib=mib, apid=apid)
    return dataframe_to_telecommands(command_table)


def save_command_map_table(
    command_table: pd.DataFrame,
    output_file: Path,
    output_format: str,
) -> Path:
    """Persist command definition table in parquet or pickle format."""
    fmt = output_format.lower()
    if fmt not in {"parquet", "pickle"}:
        raise ValueError("Unsupported format. Use 'parquet' or 'pickle'.")

    target = Path(output_file).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "parquet":
        command_table.to_parquet(target, index=False)
    else:
        command_table.to_pickle(target)
    return target


def build_and_save_command_map(
    mib_folder: Path,
    apid: int | Iterable[int],
    output_file: Path,
    output_format: str,
    instrument: str | None = None,
) -> Path:
    # from .mib_reader import MibDb_Essential

    logger = logging.getLogger(__name__)
    mib = MibDb_Essential(mib_folder=mib_folder, log=logger)
    apids = normalize_apids(apid)
    table = build_command_map_table(mib=mib, apid=apids)
    mib_version: str | None = None
    try:
        vdf = mib.get_table("VDF")
    except FileNotFoundError:
        vdf = None
    if vdf is not None and not vdf.empty:
        name = str(vdf.iloc[0]["NAME"]).strip()
        comment = str(vdf.iloc[0]["COMMENT"]).strip()
        mib_version = "_".join(part for part in (name, comment) if part) or None
    table.attrs.update(
        {
            "map_type": "command_map",
            "apid": apids[0] if len(apids) == 1 else None,
            "apids": apids,
            "instrument": instrument,
            "mib_version": mib_version,
        }
    )
    return save_command_map_table(
        command_table=table,
        output_file=output_file,
        output_format=output_format,
    )


def build_telecommands_from_mib(
    mib_folder: Path,
    apid: int | Iterable[int],
) -> list[Telecommand]:
    # from .mib_reader import MibDb_Essential

    logger = logging.getLogger(__name__)
    mib = MibDb_Essential(mib_folder=mib_folder, log=logger)
    return build_telecommands(mib=mib, apid=apid)
