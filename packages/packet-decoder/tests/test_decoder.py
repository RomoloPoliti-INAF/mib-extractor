import json
from pathlib import Path

import pandas as pd
import pytest
from click.testing import CliRunner
from scos_packet_decoder import (
    AmbiguousCommandError,
    CommandMap,
    InvalidPacketError,
    PacketDecoder,
)
from scos_packet_decoder.cli import cli, main


def _row(
    command: str,
    *,
    bit: int,
    length: int,
    name: str,
    element_type: str,
    value: str,
    ptc: int,
    pfc: int,
    service_type: int = 2,
    service_subtype: int = 128,
    interaction: str = "R",
) -> dict[str, object]:
    return {
        "CNAME": command,
        "DESCR_CCF": f"Description of {command}",
        "APID": 172,
        "TYPE": service_type,
        "STYPE": service_subtype,
        "ELTYPE": element_type,
        "ELLEN": length,
        "BIT": bit,
        "PNAME": name,
        "DESC": name,
        "PTC": ptc,
        "PFC": pfc,
        "UNIT": "",
        "ENDIAN": "B",
        "INTER": interaction,
        "VALUE": value,
        "RADIX": "D",
    }


def _ccsds_packet(data: bytes, *, service_type: int = 2, subtype: int = 128) -> str:
    packet_id = (1 << 12) | (1 << 11) | 172
    sequence = (3 << 14) | 1
    total_length = 10 + len(data)
    header = (
        packet_id.to_bytes(2, "big")
        + sequence.to_bytes(2, "big")
        + (total_length - 7).to_bytes(2, "big")
        + bytes((0x10, service_type, subtype, 78))
    )
    return (header + data).hex()


def _scos_packet(ccsds_hex: str, *, apid: int = 172) -> str:
    ccsds = bytes.fromhex(ccsds_hex)
    packet = bytearray(104 + len(ccsds))
    packet[28:32] = len(packet).to_bytes(4, "big")
    packet[32] = 0x21  # SCOS telecommand, header version 1
    packet[92:94] = apid.to_bytes(2, "big")
    packet[94:96] = (1).to_bytes(2, "big")
    packet[96] = ccsds[7]
    packet[97] = ccsds[8]
    packet[98] = ccsds[6] & 0xF
    packet[104:] = ccsds
    return packet.hex()


def _packet(data: bytes, *, service_type: int = 2, subtype: int = 128) -> str:
    return _scos_packet(_ccsds_packet(data, service_type=service_type, subtype=subtype))


@pytest.fixture
def command_map() -> CommandMap:
    rows = [
        _row(
            "CMD_A",
            bit=0,
            length=8,
            name="FIXED",
            element_type="F",
            value="18",
            ptc=3,
            pfc=4,
        ),
        _row(
            "CMD_A",
            bit=8,
            length=16,
            name="VALUE",
            element_type="E",
            value="",
            ptc=3,
            pfc=12,
        ),
        _row(
            "CMD_B",
            bit=0,
            length=8,
            name="FIXED",
            element_type="F",
            value="19",
            ptc=3,
            pfc=4,
        ),
    ]
    return CommandMap(pd.DataFrame(rows))


def test_auto_detects_command_and_decodes_parameters(command_map: CommandMap) -> None:
    packet = _packet(bytes.fromhex("12ABCD"))
    decoder = PacketDecoder(command_map)

    decoded = decoder.decode(packet)

    assert decoded.command_name == "CMD_A"
    assert decoded.header.apid == 172
    assert decoded.header.service_type == 2
    assert decoded.header.service_subtype == 128
    assert [parameter.value for parameter in decoded.parameters] == [18, 0xABCD]
    assert decoded.to_dict()["parameters"][1]["name"] == "VALUE"


def test_accepts_explicit_ccsds_input(command_map: CommandMap) -> None:
    packet = _ccsds_packet(bytes.fromhex("12ABCD"))

    decoded = PacketDecoder(command_map).decode(packet, input_format="ccsds")

    assert decoded.command_name == "CMD_A"


def test_rejects_mismatching_scos_and_ccsds_headers(command_map: CommandMap) -> None:
    packet = _scos_packet(_ccsds_packet(bytes.fromhex("12ABCD")), apid=999)

    with pytest.raises(InvalidPacketError, match="does not match CCSDS"):
        PacketDecoder(command_map).decode(packet)


def test_loads_generated_pickle(command_map: CommandMap, tmp_path: Path) -> None:
    output = tmp_path / "commands.pkl"
    command_map.dataframe.to_pickle(output)

    loaded = PacketDecoder.from_pickle(output)

    assert loaded.command_map.apids == (172,)
    assert loaded.decode(_packet(bytes.fromhex("12ABCD"))).command_name == "CMD_A"


def test_map_info_uses_metadata_and_filename_fallback(
    command_map: CommandMap, tmp_path: Path
) -> None:
    output = tmp_path / "SIMBIO_172.pkl"
    command_map.dataframe.attrs["mib_version"] = "PFM_0076_20240514-v18_2-v1"
    command_map.dataframe.to_pickle(output)

    info = CommandMap.from_file(output).info

    assert info.apids == (172,)
    assert info.instrument == "SIMBIO"
    assert info.mib_version == "PFM_0076_20240514-v18_2-v1"
    assert info.commands == 2
    assert info.rows == 3
    assert info.format == "pickle"


def test_map_info_reads_parquet_metadata(
    command_map: CommandMap, tmp_path: Path
) -> None:
    output = tmp_path / "commands.parquet"
    command_map.dataframe.attrs.update(
        {"instrument": "SIMBIO", "mib_version": "MIB-18.2", "map_type": "command_map"}
    )
    command_map.dataframe.to_parquet(output, index=False)

    info = CommandMap.from_file(output).info

    assert info.format == "parquet"
    assert info.instrument == "SIMBIO"
    assert info.mib_version == "MIB-18.2"


def test_info_cli_returns_json(command_map: CommandMap, tmp_path: Path) -> None:
    output = tmp_path / "SIMBIO_172.pkl"
    command_map.dataframe.to_pickle(output)

    result = CliRunner().invoke(cli, ["info", str(output)])

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["apids"] == [172]
    assert payload["instrument"] == "SIMBIO"
    assert payload["mib_version"] is None


def test_rich_click_help_lists_commands() -> None:
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert "info" in result.output
    assert "decode" in result.output


def test_legacy_direct_decode_options_are_preserved(
    command_map: CommandMap,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "SIMBIO_172.pkl"
    command_map.dataframe.to_pickle(output)

    assert (
        main(["--map", str(output), "--packet", _packet(bytes.fromhex("12ABCD"))]) == 0
    )

    payload = json.loads(capsys.readouterr().out)
    assert payload["command_name"] == "CMD_A"


def test_reports_ambiguous_enum_only_commands() -> None:
    rows = [
        _row(
            name,
            bit=0,
            length=8,
            name="MODE",
            element_type="F",
            value=label,
            ptc=2,
            pfc=8,
            interaction="E",
        )
        for name, label in (("CMD_A", "ON"), ("CMD_B", "OFF"))
    ]
    decoder = PacketDecoder(CommandMap(pd.DataFrame(rows)))

    with pytest.raises(AmbiguousCommandError) as error:
        decoder.decode(_packet(b"\x01"))

    assert error.value.candidates == ("CMD_A", "CMD_B")


def test_decodes_signed_integer_and_float() -> None:
    rows = [
        _row(
            "CMD_NUM",
            bit=0,
            length=8,
            name="SIGNED",
            element_type="E",
            value="",
            ptc=4,
            pfc=4,
            service_type=3,
            service_subtype=1,
        ),
        _row(
            "CMD_NUM",
            bit=8,
            length=32,
            name="FLOAT",
            element_type="E",
            value="",
            ptc=5,
            pfc=1,
            service_type=3,
            service_subtype=1,
        ),
    ]
    decoder = PacketDecoder(CommandMap(pd.DataFrame(rows)))

    decoded = decoder.decode(
        _packet(bytes.fromhex("FE3FC00000"), service_type=3, subtype=1)
    )

    assert decoded.parameters[0].value == -2
    assert decoded.parameters[1].value == pytest.approx(1.5)


def test_rejects_incorrect_ccsds_length(command_map: CommandMap) -> None:
    packet = _scos_packet(_ccsds_packet(bytes.fromhex("12ABCD")) + "00")

    with pytest.raises(InvalidPacketError, match="length field"):
        PacketDecoder(command_map).decode(packet)
