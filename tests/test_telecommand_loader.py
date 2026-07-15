from __future__ import annotations

import pandas as pd
import pytest

from mib_extractor.calibration_strategy import LinearCalibration
from mib_extractor.tc_parameter_definition import TcParamDef
from mib_extractor.telecommand_loader import dataframe_to_telecommands


def test_dataframe_to_telecommands_builds_commands_with_parameter_objects() -> None:
    frame = pd.DataFrame(
        [
            {
                "CNAME": "CMD_A",
                "DESCR_CCF": "Command A",
                "DESCR2": "Secondary",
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
                "ELTYPE": "A",
                "DESCR_CDF": "Second parameter",
                "DESC": "Second identifier",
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
                "DESCR_CCF": "Command A",
                "DESCR2": "Secondary",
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
                "ELTYPE": "A",
                "DESCR_CDF": "First parameter",
                "DESC": "First identifier",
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

    commands = dataframe_to_telecommands(frame)

    assert len(commands) == 1
    command = commands[0]
    assert command.command_name == "CMD_A"
    assert command.apid == 42
    assert len(command.parameters) == 2
    assert [item.pname for item in command.parameters] == ["PAR_A", "PAR_B"]
    assert command.parameters[0].desc == "First identifier"


def test_telecommand_and_parameter_runtime_fields_behave_like_paramdef() -> None:
    frame = pd.DataFrame(
        [
            {
                "CNAME": "CMD_A",
                "DESCR_CCF": "Command A",
                "DESCR2": "",
                "CTYPE": "S",
                "CRITICAL": "N",
                "PKTID": "PKT_A",
                "TYPE": 1,
                "STYPE": 1,
                "APID": 42,
                "NPARS": 1,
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
                "ELTYPE": "A",
                "DESCR_CDF": "Parameter",
                "ELLEN": 8,
                "BIT": 0,
                "GRPSIZE": 0,
                "PNAME": "PAR_A",
                "INTER": "R",
                "VALUE": "",
                "TMID": "",
            }
        ]
    )

    command = dataframe_to_telecommands(frame)[0]
    parameter = command.parameters[0]
    assert isinstance(parameter, TcParamDef)
    assert parameter.pname == "PAR_A"

    command.value = 5
    command.calibrate()
    assert command.calibrated == 5

    parameter.value = 3
    parameter.calibrate()
    assert parameter.calibrated == 3

    command.calibrator = LinearCalibration(dn1=0, dn2=10, eng1=0, eng2=100)
    command.value = 2
    command.calibrate()
    assert command.calibrated == 20.0

    parameter.calibrator = LinearCalibration(dn1=0, dn2=10, eng1=0, eng2=100)
    parameter.value = 4
    parameter.calibrate()
    assert parameter.calibrated == 40.0

    command.reset_runtime()
    parameter.reset_runtime()
    assert command.value is None and command.calibrated is None
    assert parameter.value is None and parameter.calibrated is None


def test_tc_paramdef_extract_unsigned_from_hex_payload() -> None:
    param = TcParamDef(
        pname="PAR_A",
        desc="Unsigned parameter",
        ptc=1,
        pfc=1,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=8,
        bit_length=8,
    )

    value = param.extract("12AB34")
    assert value == 0xAB
    assert param.value == 0xAB


def test_tc_paramdef_extract_ptc2_is_unsigned_per_icd_mapping() -> None:
    param = TcParamDef(
        pname="PAR_U",
        desc="Unsigned parameter",
        ptc=2,
        pfc=1,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=0,
        bit_length=8,
    )

    value = param.extract("FE")
    assert value == 254


def test_tc_paramdef_extract_scet_pair_from_hex_payload() -> None:
    param = TcParamDef(
        pname="PAR_SCET",
        desc="SCET parameter",
        ptc=9,
        pfc=17,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=0,
        bit_length=48,
    )

    value = param.extract("0000007B002D", auto_utc=False)
    assert value == "1/0000000123:45"


@pytest.mark.parametrize("pfc", [1, 2, 3, 4, 5, 6, 7, 8, 16, 32])
def test_tc_paramdef_extract_supported_icd_ptc2_pfcs(pfc: int) -> None:
    param = TcParamDef(
        pname="PAR_PTC2",
        desc="PTC2 parameter",
        ptc=2,
        pfc=pfc,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=0,
        bit_length=8,
    )
    assert param.extract("2A") == 42


@pytest.mark.parametrize("pfc", [1, 4, 7, 11, 12, 14])
def test_tc_paramdef_extract_supported_icd_ptc3_pfcs(pfc: int) -> None:
    param = TcParamDef(
        pname="PAR_PTC3",
        desc="PTC3 parameter",
        ptc=3,
        pfc=pfc,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=0,
        bit_length=8,
    )
    assert param.extract("2A") == 42


def test_tc_paramdef_extract_fallback_for_unmapped_combo() -> None:
    param = TcParamDef(
        pname="PAR_UNMAPPED",
        desc="Unmapped parameter",
        ptc=7,
        pfc=99,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=0,
        bit_length=8,
    )
    assert param.extract("2A") == 42


def test_tc_paramdef_extract_auto_utc_for_scet_parameter() -> None:
    param = TcParamDef(
        pname="PAR_SCET",
        desc="SCET parameter",
        ptc=9,
        pfc=17,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=0,
        bit_length=48,
    )

    utc_value = param.extract(
        "0000007B002D",
        date_zero="2025-01-01T00:00:00Z",
    )
    assert isinstance(utc_value, str)
    assert param.value == "1/0000000123:45"
    assert param.calibrated == utc_value


def test_tc_paramdef_extract_utc_rejects_non_scet_parameter() -> None:
    param = TcParamDef(
        pname="PAR_A",
        desc="Non-SCET parameter",
        ptc=3,
        pfc=12,
        dispfmt="R",
        radix="D",
        unit="",
        categ="N",
        prfref="",
        ccaref="",
        pafref="",
        inter="R",
        defval="",
        corr="Y",
        obtid="N",
        descr2="",
        endian="B",
        bit_offset=0,
        bit_length=16,
    )

    with pytest.raises(ValueError, match="PTC=9/PFC=17"):
        param.extract_utc("0001")
