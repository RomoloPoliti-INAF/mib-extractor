from pathlib import Path

import pytest
from scos_mib_reader import MibReader, precompile_mib


def test_build_mapping_from_raw_mib(mib_folder: Path) -> None:
    reader = MibReader(mib_folder)

    assert reader.version == "TEST_Unit MIB"
    assert reader.available_tables == ("CUSTOM", "EMPTY", "PCF", "PID", "PLF", "VDF")

    mapping = reader.build_mapping()
    assert set(mapping.by_spid) == {40000, 40001}
    assert [packet.spid for packet in mapping.by_apid[804]] == [40000, 40001]

    packet = mapping.by_spid[40000]
    assert packet.description == "ME HK"
    assert [parameter.mnemonic for parameter in packet.parameters] == ["STATUS", "TEMP"]
    assert packet.parameters[1].calibration_ref == "CAL1"


def test_precompiled_database_matches_raw_mapping(
    mib_folder: Path, tmp_path: Path
) -> None:
    output = tmp_path / "compiled" / "mib.sqlite"
    assert precompile_mib(mib_folder, output) == output.resolve()

    raw_mapping = MibReader(mib_folder).build_mapping().to_dict()
    compiled = MibReader(output)

    assert compiled.is_compiled
    assert compiled.available_tables == (
        "CUSTOM",
        "EMPTY",
        "PCF",
        "PID",
        "PLF",
        "VDF",
    )
    assert compiled.get_table("EMPTY").empty
    assert compiled.build_mapping().to_dict() == raw_mapping


def test_select_by_spid_and_apid(mib_folder: Path) -> None:
    reader = MibReader(mib_folder)

    packet = reader.packet_for_spid(40001)
    assert packet is not None
    assert packet.apid == 804
    assert reader.packet_for_spid(99999) is None
    assert len(reader.packets_for_apid(804)) == 2
    assert reader.packets_for_apid(999) == ()


def test_precompiler_requires_force_to_replace(
    mib_folder: Path, tmp_path: Path
) -> None:
    output = tmp_path / "mib.sqlite"
    precompile_mib(mib_folder, output)

    with pytest.raises(FileExistsError):
        precompile_mib(mib_folder, output)

    assert precompile_mib(mib_folder, output, force=True) == output.resolve()
