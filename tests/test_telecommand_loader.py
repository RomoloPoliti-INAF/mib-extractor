from __future__ import annotations

import pandas as pd

from mib_extractor.calibration_strategy import LinearCalibration
from mib_extractor.parameter_definition import ParamDef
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
    assert [item.mnemonic for item in command.parameters] == ["PAR_A", "PAR_B"]
    assert command.parameters[0].identifier == "CMD_A.PAR_A"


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
    assert isinstance(parameter, ParamDef)
    assert parameter.mnemonic == "PAR_A"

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
