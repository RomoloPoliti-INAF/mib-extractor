from __future__ import annotations

from pathlib import Path

import pandas as pd

from mib_extractor.build_command_map import (
    build_command_map_table,
    build_telecommands,
    save_command_map_table,
)
from mib_extractor.tc_parameter_definition import TcParamDef


class _FakeMib:
    def __init__(self, ccf: pd.DataFrame, cdf: pd.DataFrame, cpc: pd.DataFrame) -> None:
        self._tables = {"CCF": ccf, "CDF": cdf, "CPC": cpc}

    def get_table(self, table_name: str) -> pd.DataFrame:
        return self._tables[table_name.upper()]


def test_build_command_map_table_filters_and_merges_by_apid() -> None:
    ccf = pd.DataFrame(
        [
            {"CNAME": "CMD_A", "APID": 42, "TYPE": 1, "STYPE": 1},
            {"CNAME": "CMD_B", "APID": 77, "TYPE": 1, "STYPE": 2},
        ]
    )
    cdf = pd.DataFrame(
        [
            {"CNAME": "CMD_A", "PNAME": "PAR_A", "ELTYPE": "A"},
            {"CNAME": "CMD_A", "PNAME": "PAR_B", "ELTYPE": "A"},
            {"CNAME": "CMD_B", "PNAME": "PAR_C", "ELTYPE": "A"},
        ]
    )
    cpc = pd.DataFrame(
        [
            {
                "PNAME": "PAR_A",
                "DESC": "Param A",
                "PTC": 1,
                "PFC": 8,
                "UNIT": "",
                "CATEG": "A",
                "INTER": "R",
                "DEFVAL": "",
            },
            {
                "PNAME": "PAR_B",
                "DESC": "Param B",
                "PTC": 1,
                "PFC": 8,
                "UNIT": "",
                "CATEG": "A",
                "INTER": "R",
                "DEFVAL": "",
            },
            {
                "PNAME": "PAR_C",
                "DESC": "Param C",
                "PTC": 1,
                "PFC": 8,
                "UNIT": "",
                "CATEG": "A",
                "INTER": "R",
                "DEFVAL": "",
            },
        ]
    )

    table = build_command_map_table(mib=_FakeMib(ccf=ccf, cdf=cdf, cpc=cpc), apid=42)

    assert sorted(table["CNAME"].unique().tolist()) == ["CMD_A"]
    assert sorted(table["PNAME"].dropna().tolist()) == ["PAR_A", "PAR_B"]


def test_build_command_map_table_combines_multiple_apids() -> None:
    ccf = pd.DataFrame(
        [
            {"CNAME": "CMD_A", "APID": 42, "TYPE": 1, "STYPE": 1},
            {"CNAME": "CMD_B", "APID": 77, "TYPE": 1, "STYPE": 2},
        ]
    )
    cdf = pd.DataFrame(
        [
            {"CNAME": "CMD_A", "PNAME": "PAR_A", "ELTYPE": "A"},
            {"CNAME": "CMD_B", "PNAME": "PAR_B", "ELTYPE": "A"},
        ]
    )
    cpc = pd.DataFrame(
        [
            {"PNAME": "PAR_A", "PTC": 1, "PFC": 8},
            {"PNAME": "PAR_B", "PTC": 1, "PFC": 8},
        ]
    )

    table = build_command_map_table(
        mib=_FakeMib(ccf=ccf, cdf=cdf, cpc=cpc), apid=[77, 42, 77]
    )

    assert table["APID"].drop_duplicates().tolist() == [42, 77]
    assert table["CNAME"].tolist() == ["CMD_A", "CMD_B"]


def test_build_command_map_table_raises_on_missing_apid() -> None:
    ccf = pd.DataFrame([{"CNAME": "CMD_A", "APID": 42, "TYPE": 1, "STYPE": 1}])
    cdf = pd.DataFrame([{"CNAME": "CMD_A", "PNAME": "PAR_A", "ELTYPE": "A"}])
    cpc = pd.DataFrame(
        [
            {
                "PNAME": "PAR_A",
                "DESC": "Param A",
                "PTC": 1,
                "PFC": 8,
                "UNIT": "",
                "CATEG": "A",
                "INTER": "R",
                "DEFVAL": "",
            }
        ]
    )

    try:
        build_command_map_table(mib=_FakeMib(ccf=ccf, cdf=cdf, cpc=cpc), apid=999)
        raise AssertionError("Expected ValueError for missing APID")
    except ValueError as exc:
        assert "APID 999 not found in ccf.dat" in str(exc)


def test_save_command_map_table_writes_pickle(tmp_path: Path) -> None:
    table = pd.DataFrame([{"CNAME": "CMD_A", "APID": 42, "PNAME": "PAR_A"}])
    output = tmp_path / "command_map.pkl"

    saved = save_command_map_table(
        command_table=table,
        output_file=output,
        output_format="pickle",
    )

    assert saved.exists()
    loaded = pd.read_pickle(saved)
    assert loaded.to_dict(orient="records") == table.to_dict(orient="records")


def test_build_telecommands_returns_object_graph() -> None:
    ccf = pd.DataFrame(
        [
            {
                "CNAME": "CMD_A",
                "DESCR": "Command A",
                "DESCR2": "",
                "CTYPE": "S",
                "CRITICAL": "N",
                "PKTID": "PKT_A",
                "TYPE": 1,
                "STYPE": 1,
                "APID": 42,
                "NPARS": 2,
                "PLAN": "N",
                "EXEC": "Y",
                "ILSCOPE": "N",
                "ILSTAGE": "C",
                "SUBSYS": 0,
                "HIPRI": "N",
                "MAPID": 0,
                "DEFSET": "",
                "RAPID": 0,
                "ACK": 0,
                "SUBSCHEDID": 0,
            }
        ]
    )
    cdf = pd.DataFrame(
        [
            {
                "CNAME": "CMD_A",
                "ELTYPE": "A",
                "DESCR": "P1",
                "ELLEN": 8,
                "BIT": 8,
                "GRPSIZE": 0,
                "PNAME": "PAR_B",
                "INTER": "R",
                "VALUE": "",
                "TMID": "",
            },
            {
                "CNAME": "CMD_A",
                "ELTYPE": "A",
                "DESCR": "P0",
                "ELLEN": 8,
                "BIT": 0,
                "GRPSIZE": 0,
                "PNAME": "PAR_A",
                "INTER": "R",
                "VALUE": "",
                "TMID": "",
            },
        ]
    )
    cpc = pd.DataFrame(
        [
            {
                "PNAME": "PAR_A",
                "DESC": "P0",
                "PTC": 1,
                "PFC": 8,
                "UNIT": "",
                "CATEG": "A",
                "INTER": "R",
                "DEFVAL": "",
            },
            {
                "PNAME": "PAR_B",
                "DESC": "P1",
                "PTC": 1,
                "PFC": 8,
                "UNIT": "",
                "CATEG": "A",
                "INTER": "R",
                "DEFVAL": "",
            },
        ]
    )

    commands = build_telecommands(mib=_FakeMib(ccf=ccf, cdf=cdf, cpc=cpc), apid=42)

    assert len(commands) == 1
    command = commands[0]
    assert command.command_name == "CMD_A"
    assert command.apid == 42
    assert [item.pname for item in command.parameters] == ["PAR_A", "PAR_B"]
    assert isinstance(command.parameters[0], TcParamDef)
