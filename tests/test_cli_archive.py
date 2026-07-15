from __future__ import annotations

from pathlib import Path

import pandas as pd
from click.testing import CliRunner

from mib_extractor.cli import _complete_codes, cli


def _make_fake_mib(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "pcf.dat").write_text("a\tb\n", encoding="utf-8")
    (path / "plf.dat").write_text("c\td\n", encoding="utf-8")
    (path / "cpc.dat").write_text(
        "PAR_A\tParam A\t1\t8\tR\tD\t\tA\t\t\t\tR\t\tY\tN\t\tB\n"
        "PAR_B\tParam B\t1\t16\tR\tD\t\tA\t\t\t\tR\t\tY\tN\t\tB\n"
        "PAR_C\tParam C\t1\t8\tR\tD\t\tA\t\t\t\tR\t\tY\tN\t\tB\n",
        encoding="utf-8",
    )
    (path / "vdf.dat").write_text("SOLOMON\tbaseline\t1\t2\t5\n", encoding="utf-8")
    (path / "pid.dat").write_text(
        "3\t25\t100\t0\t0\t1001\tHousekeeping packet\t-\t1\t0\tN\t0\tY\t0\tN\t\n"
        "3\t25\t100\t0\t0\t1002\tScience packet\t-\t1\t0\tN\t0\tY\t0\tN\t\n",
        encoding="utf-8",
    )
    (path / "ccf.dat").write_text(
        "CMD_A\tCommand A\t-\tS\tN\tPKT_A\t1\t1\t42\t2\tN\tY\tN\tC\t0\tN\t0\t\t0\t0\t0\n"
        "CMD_B\tCommand B\t-\tS\tN\tPKT_B\t1\t2\t77\t1\tN\tY\tN\tC\t0\tN\t0\t\t0\t0\t0\n",
        encoding="utf-8",
    )
    (path / "cdf.dat").write_text(
        "CMD_A\tA\tFirst field\t8\t0\t0\tPAR_A\tR\t\t\n"
        "CMD_A\tA\tSecond field\t16\t8\t0\tPAR_B\tR\t\t\n"
        "CMD_B\tA\tOnly field\t8\t0\t0\tPAR_C\tR\t\t\n",
        encoding="utf-8",
    )
    return path


def _make_spid_map_mib(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "vdf.dat").write_text("SOLOMON\tbaseline\t1\t2\t5\n", encoding="utf-8")
    (path / "pid.dat").write_text(
        "3\t25\t100\t0\t0\t1001\tHousekeeping packet\t-\t1\t0\tN\t0\tY\t0\tN\t\n"
        "3\t25\t100\t0\t0\t1002\tScience packet\t-\t1\t0\tN\t0\tY\t0\tN\t\n",
        encoding="utf-8",
    )
    (path / "pcf.dat").write_text(
        "\n".join(
            [
                "TEMP_A\tTemperature A\t1\tC\t1\t1\t16\tY\t\tN\tR\t\tF\tN\t0\t\t\t1\tR\tY\t0\t0\tB\t",
                "VOLT_B\tVoltage B\t2\tV\t1\t1\t16\tY\t\tN\tR\t\tF\tN\t0\t\t\t1\tR\tY\t0\t0\tB\t",
                "SCET_C\tSCET C\t3\t-\t9\t17\t48\tY\t\tN\tR\t\tF\tN\t0\t\t\t1\tR\tY\t0\t0\tB\t",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (path / "plf.dat").write_text(
        "\n".join(
            [
                "TEMP_A\t1001\t0\t0\t1\t0\t0\t1",
                "VOLT_B\t1002\t2\t0\t1\t0\t0\t1",
                "SCET_C\t1002\t4\t0\t1\t0\t0\t1",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def test_add_list_remove_cycle(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        add_result = runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"])
        assert add_result.exit_code == 0
        assert "Added MIB code=mib001" in add_result.output

        list_result = runner.invoke(cli, ["list"])
        assert list_result.exit_code == 0
        assert "mib001" in list_result.output

        remove_result = runner.invoke(cli, ["remove", "mib001"])
        assert remove_result.exit_code == 0
        assert "Removed MIB code=mib001" in remove_result.output

        list_empty_result = runner.invoke(cli, ["list"])
        assert list_empty_result.exit_code == 0
        assert "No MIBs in archive." in list_empty_result.output


def test_default_code_uses_mission_and_version(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        add_result = runner.invoke(cli, ["add", str(mib_dir)])
        assert add_result.exit_code == 0
        assert "Added MIB code=solomon-2-5" in add_result.output


def test_rename_changes_code_and_list_output(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        add_result = runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"])
        assert add_result.exit_code == 0

        rename_result = runner.invoke(cli, ["rename", "mib001", "mib-prod-001"])
        assert rename_result.exit_code == 0
        assert "Renamed MIB mib001 -> mib-prod-001" in rename_result.output

        list_result = runner.invoke(cli, ["list"])
        assert list_result.exit_code == 0
        assert "mib001" not in list_result.output
        assert "mib-prod-001" in list_result.output


def test_code_autocomplete_lists_registered_codes(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib002"]).exit_code == 0
        )

        completions = _complete_codes(None, None, "mib0")
        values = set(completions)
        assert values == {"mib001", "mib002"}


def test_spids_command_prints_spid_and_description(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        result = runner.invoke(cli, ["spids", "mib001"])
        assert result.exit_code == 0
        assert "1001" in result.output
        assert "Housekeeping packet" in result.output
        assert "1002" in result.output
        assert "Science packet" in result.output


def test_spids_filter_keeps_only_matching_description(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        result = runner.invoke(cli, ["spids", "mib001", "--filter", "science"])
        assert result.exit_code == 0
        assert "Science packet" in result.output
        assert "Housekeeping packet" not in result.output


def test_spids_filter_accepts_multiple_words(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        result = runner.invoke(
            cli,
            ["spids", "mib001", "--filter", "science", "--filter", "housekeeping"],
        )
        assert result.exit_code == 0
        assert "Science packet" in result.output
        assert "Housekeeping packet" in result.output


def test_spid_command_shows_single_spid(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        result = runner.invoke(cli, ["spid", "mib001", "1002"])
        assert result.exit_code == 0
        assert "1002" in result.output
        assert "Science packet" in result.output
        assert "1001" not in result.output


def test_spid_command_returns_message_when_spid_missing(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        result = runner.invoke(cli, ["spid", "mib001", "9999"])
        assert result.exit_code == 0
        assert "SPID 9999 not found for code=mib001" in result.output


def test_unique_prefix_is_resolved_automatically(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(
                cli, ["add", str(mib_dir), "--code", "mission-alpha"]
            ).exit_code
            == 0
        )
        result = runner.invoke(cli, ["remove", "mission-a"])
        assert result.exit_code == 0
        assert "Removed MIB code=mission-alpha" in result.output


def test_ambiguous_prefix_returns_possible_matches(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(
                cli, ["add", str(mib_dir), "--code", "mission-alpha"]
            ).exit_code
            == 0
        )
        assert (
            runner.invoke(
                cli, ["add", str(mib_dir), "--code", "mission-beta"]
            ).exit_code
            == 0
        )
        result = runner.invoke(cli, ["spids", "mission-"])
        assert result.exit_code != 0
        assert "Ambiguous code 'mission-'" in result.output
        assert "mission-alpha" in result.output
        assert "mission-beta" in result.output


def test_build_spid_map_command_writes_pickle(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_spid_map_mib(tmp_path / "map_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "map001"]).exit_code == 0
        )
        output_path = Path("spid_map.pkl")
        result = runner.invoke(
            cli,
            [
                "build-spid-map",
                "map001",
                "--spid",
                "1001",
                "--spid",
                "1002",
                "--output",
                str(output_path),
                "--format",
                "pickle",
                "--date-zero",
                "2025-01-01T00:00:00Z",
            ],
        )
        assert result.exit_code == 0
        assert output_path.exists()

        exported = pd.read_pickle(output_path)
        assert sorted(exported["SPID"].unique().tolist()) == [1001, 1002]
        assert set(exported["NAME"].tolist()) == {"TEMP_A", "VOLT_B", "SCET_C"}


def test_build_spid_map_adds_scet_fallback_metadata(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_spid_map_mib(tmp_path / "map_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "map001"]).exit_code == 0
        )
        output_path = Path("spid_map.pkl")
        result = runner.invoke(
            cli,
            [
                "build-spid-map",
                "map001",
                "--spid",
                "1002",
                "--output",
                str(output_path),
                "--format",
                "pickle",
                "--date-zero",
                "2025-01-01T00:00:00Z",
            ],
        )
        assert result.exit_code == 0
        exported = pd.read_pickle(output_path)
        scet_rows = exported.query("PTC == 9 and PFC == 17")
        assert not scet_rows.empty
        assert set(scet_rows["SCET_MODE"].unique().tolist()).issubset(
            {"spicepy", "date_zero_fallback"}
        )
        assert all(value for value in scet_rows["SCET_ZERO_UTC"].tolist())


def test_build_command_map_accepts_tc_apid(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        output_path = Path("command_map.pkl")
        result = runner.invoke(
            cli,
            [
                "build-command-map",
                "mib001",
                "--apid",
                "42",
                "--output",
                str(output_path),
                "--format",
                "pickle",
                "--instrument",
                "SIMBIO",
            ],
        )
        assert result.exit_code == 0
        assert output_path.exists()
        exported = pd.read_pickle(output_path)
        assert sorted(exported["CNAME"].unique().tolist()) == ["CMD_A"]
        assert sorted(exported["PNAME"].dropna().tolist()) == ["PAR_A", "PAR_B"]
        assert exported.attrs == {
            "map_type": "command_map",
            "apid": 42,
            "apids": [42],
            "instrument": "SIMBIO",
            "mib_version": "SOLOMON_baseline",
        }


def test_build_command_map_accepts_multiple_tc_apids(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        output_path = Path("multi_command_map.parquet")
        result = runner.invoke(
            cli,
            [
                "build-command-map",
                "mib001",
                "--apid",
                "77,42",
                "--apid",
                "42",
                "--output",
                str(output_path),
                "--format",
                "parquet",
                "--instrument",
                "SIMBIO",
            ],
        )

        assert result.exit_code == 0
        assert "APID: 42, 77" in result.output
        exported = pd.read_parquet(output_path)
        assert exported["APID"].drop_duplicates().tolist() == [42, 77]
        assert sorted(exported["CNAME"].unique().tolist()) == ["CMD_A", "CMD_B"]
        assert exported.attrs["apid"] is None
        assert exported.attrs["apids"] == [42, 77]


def test_build_command_map_rejects_non_tc_apid(tmp_path: Path) -> None:
    runner = CliRunner()
    mib_dir = _make_fake_mib(tmp_path / "mib_input")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        assert (
            runner.invoke(cli, ["add", str(mib_dir), "--code", "mib001"]).exit_code == 0
        )
        result = runner.invoke(
            cli,
            [
                "build-command-map",
                "mib001",
                "--apid",
                "999",
                "--output",
                "command_map.pkl",
                "--format",
                "pickle",
            ],
        )
        assert result.exit_code != 0
        assert "APID 999 is not a TC APID" in result.output
