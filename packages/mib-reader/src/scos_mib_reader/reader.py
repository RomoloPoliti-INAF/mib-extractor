from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from .errors import MibError, MibValidationError
from .models import MibMapping, PacketDefinition, ParameterDefinition
from .table_io import read_dat


class MibReader:
    """Lazy reader for a raw MIB directory or a precompiled SQLite database."""

    def __init__(self, source: str | Path):
        self.source = Path(source).expanduser().resolve()
        if not self.source.exists():
            raise FileNotFoundError(self.source)
        if not self.source.is_dir() and not self.source.is_file():
            raise MibError(f"Unsupported MIB source: {self.source}")
        self._tables: dict[str, pd.DataFrame] = {}
        self._parameters_by_spid: dict[
            int, tuple[ParameterDefinition, ...]
        ] | None = None

    @property
    def is_compiled(self) -> bool:
        return self.source.is_file()

    @property
    def available_tables(self) -> tuple[str, ...]:
        if self.source.is_dir():
            return tuple(
                sorted(path.stem.upper() for path in self.source.glob("*.dat"))
            )
        with closing(sqlite3.connect(self.source)) as connection:
            rows = connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT GLOB '_*' ORDER BY name"
            ).fetchall()
        return tuple(row[0].upper() for row in rows)

    def get_table(self, table_name: str) -> pd.DataFrame:
        key = table_name.upper()
        if key in self._tables:
            return self._tables[key]
        if not key.replace("_", "").isalnum():
            raise ValueError(f"Invalid table name: {table_name!r}")

        if self.source.is_dir():
            path = self.source / f"{key.lower()}.dat"
            if not path.is_file():
                raise FileNotFoundError(path)
            frame = read_dat(path)
        else:
            try:
                with closing(sqlite3.connect(self.source)) as connection:
                    frame = pd.read_sql_query(f'SELECT * FROM "{key}"', connection)
            except (sqlite3.DatabaseError, pd.errors.DatabaseError) as exc:
                raise MibError(f"Cannot load table {key} from {self.source}") from exc

        self._tables[key] = frame
        return frame

    @property
    def version(self) -> str | None:
        try:
            vdf = self.get_table("VDF")
        except (FileNotFoundError, MibError):
            return None
        if vdf.empty:
            return None
        name = str(vdf.iloc[0]["NAME"]).strip()
        comment = str(vdf.iloc[0]["COMMENT"]).strip()
        return "_".join(part for part in (name, comment) if part) or None

    def parameters_for_spid(self, spid: int) -> tuple[ParameterDefinition, ...]:
        if self._parameters_by_spid is None:
            self._parameters_by_spid = self._build_parameter_index()
        return self._parameters_by_spid.get(spid, ())

    def _build_parameter_index(
        self,
    ) -> dict[int, tuple[ParameterDefinition, ...]]:
        plf = self.get_table("PLF")
        pcf = self.get_table("PCF")
        merged = plf.merge(pcf, on="NAME", how="left", validate="many_to_one")
        merged = merged.sort_values(
            ["SPID", "OFFBY", "OFFBI", "NAME"], kind="stable"
        )

        missing = merged.loc[merged["DESCR"].isna(), ["SPID", "NAME"]]
        if not missing.empty:
            references = ", ".join(
                f"{int(row.SPID)}:{str(row.NAME)}"
                for row in missing.itertuples(index=False)
            )
            raise MibValidationError(
                f"PLF references parameters missing from PCF: {references}"
            )

        return {
            int(spid): tuple(
                ParameterDefinition(
                    mnemonic=str(row.NAME).strip(),
                    description=str(row.DESCR).strip(),
                    byte_offset=int(row.OFFBY),
                    bit_offset=int(row.OFFBI),
                    bit_length=int(row.WIDTH),
                    ptc=int(row.PTC),
                    pfc=int(row.PFC),
                    unit=str(row.UNIT).strip(),
                    category=str(row.CATEG).strip(),
                    nature=str(row.NATUR).strip(),
                    calibration_ref=str(row.CURTX).strip(),
                    interpolation=str(row.INTER).strip(),
                    endianness=str(row.ENDIAN).strip(),
                    occurrences=int(row.NBOCC),
                    occurrence_length=int(row.LGOCC),
                )
                for row in rows.itertuples(index=False)
            )
            for spid, rows in merged.groupby("SPID", sort=False)
        }

    def build_mapping(self) -> MibMapping:
        pid = self.get_table("PID")
        packets: list[PacketDefinition] = []
        seen_spids: set[int] = set()

        for row in pid.sort_values(["APID", "SPID"], kind="stable").itertuples(
            index=False
        ):
            spid = int(row.SPID)
            if spid in seen_spids:
                raise MibValidationError(f"Duplicate SPID {spid} in PID")
            seen_spids.add(spid)
            packets.append(
                PacketDefinition(
                    spid=spid,
                    apid=int(row.APID),
                    packet_type=int(row.TYPE),
                    packet_subtype=int(row.STYPE),
                    description=str(row.DESCR).strip(),
                    pi1_value=int(row.PI1_VAL),
                    pi2_value=int(row.PI2_VAL),
                    tpsd=int(row.TPSD),
                    data_field_header_size=int(row.DFHSIZE),
                    parameters=self.parameters_for_spid(spid),
                )
            )

        return MibMapping(tuple(packets), self.version)

    def packet_for_spid(self, spid: int) -> PacketDefinition | None:
        return self.build_mapping().by_spid.get(spid)

    def packets_for_apid(self, apid: int) -> tuple[PacketDefinition, ...]:
        return self.build_mapping().by_apid.get(apid, ())
