from __future__ import annotations

import hashlib
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from .errors import MibError
from .table_io import read_dat


def _source_digest(files: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.name.encode("utf-8"))
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def precompile_mib(
    mib_folder: str | Path,
    output_file: str | Path,
    *,
    force: bool = False,
) -> Path:
    """Compile every ``*.dat`` MIB table into one portable SQLite file."""
    source = Path(mib_folder).expanduser().resolve()
    output = Path(output_file).expanduser().resolve()
    if not source.is_dir():
        raise NotADirectoryError(source)

    dat_files = sorted(source.glob("*.dat"), key=lambda path: path.name.lower())
    if not dat_files:
        raise MibError(f"No .dat tables found in {source}")
    if output.exists() and not force:
        raise FileExistsError(f"Output already exists: {output}")

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.name}.tmp")
    temporary.unlink(missing_ok=True)

    try:
        with closing(sqlite3.connect(temporary)) as connection:
            for path in dat_files:
                frame = read_dat(path)
                frame.columns = [str(column) for column in frame.columns]
                frame.to_sql(
                    path.stem.upper(), connection, if_exists="replace", index=False
                )

            connection.execute(
                "CREATE TABLE _mib_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            metadata = {
                "format_version": "1",
                "source": str(source),
                "source_sha256": _source_digest(dat_files),
                "compiled_at": datetime.now(UTC).isoformat(),
                "table_count": str(len(dat_files)),
            }
            connection.executemany(
                "INSERT INTO _mib_meta(key, value) VALUES (?, ?)", metadata.items()
            )
            connection.commit()
        temporary.replace(output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return output
