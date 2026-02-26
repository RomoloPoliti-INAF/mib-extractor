from __future__ import annotations

import pandas as pd

from mib_extractor.paramdef_loader import dataframe_to_paramdefs


def test_dataframe_to_paramdefs_builds_objects_and_sorts() -> None:
    frame = pd.DataFrame(
        [
            {
                "DESCR": "B",
                "NAME": "PARAM_B",
                "OFFBY": 2,
                "OFFBI": 0,
                "WIDTH": 8,
                "UNIT": "V",
                "CATEG": "N",
                "CURTX": "",
                "NATUR": "R",
                "PTC": 1,
                "PFC": 1,
            },
            {
                "DESCR": "A",
                "NAME": "PARAM_A",
                "OFFBY": 0,
                "OFFBI": 0,
                "WIDTH": 16,
                "UNIT": "C",
                "CATEG": "N",
                "CURTX": "",
                "NATUR": "R",
                "PTC": 1,
                "PFC": 1,
            },
        ]
    )

    result = dataframe_to_paramdefs(frame)

    assert len(result) == 2
    assert [item.mnemonic for item in result] == ["PARAM_A", "PARAM_B"]
    assert result[0].bit_length == 16
    assert result[1].unit == "V"


def test_dataframe_to_paramdefs_supports_runtime_column_names() -> None:
    frame = pd.DataFrame(
        [
            {
                "identifier": "Field",
                "mnemonic": "FIELD_X",
                "byte_location": 1,
                "bit_location": 2,
                "bit_length": 10,
                "unit": "",
                "category": "S",
                "curtx": "01",
                "natur": "R",
                "ptc": 2,
                "pfc": 3,
            }
        ]
    )

    result = dataframe_to_paramdefs(frame, sort_by_offset=False)

    assert len(result) == 1
    assert result[0].mnemonic == "FIELD_X"
    assert result[0].unit == "-"
    assert result[0].ptc == 2
