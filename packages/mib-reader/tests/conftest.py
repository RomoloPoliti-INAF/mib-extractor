from pathlib import Path

import pytest


def _row(*values: object) -> str:
    return "\t".join(str(value) for value in values) + "\n"


@pytest.fixture
def mib_folder(tmp_path: Path) -> Path:
    mib = tmp_path / "mib"
    mib.mkdir()
    (mib / "vdf.dat").write_text(
        _row("TEST", "Unit MIB", 1, 2, 3), encoding="latin-1"
    )
    (mib / "pid.dat").write_text(
        _row(3, 25, 804, 1, 0, 40000, "ME HK", "", -1, 16, "Y", 0, "Y", 0, "N", "")
        + _row(
            3,
            25,
            804,
            2,
            0,
            40001,
            "HRIC HK",
            "",
            -1,
            16,
            "Y",
            0,
            "Y",
            0,
            "N",
            "",
        ),
        encoding="latin-1",
    )
    (mib / "plf.dat").write_text(
        _row("TEMP", 40000, 2, 0, 1, 0, 0, 1)
        + _row("STATUS", 40000, 1, 4, 1, 0, 0, 1)
        + _row("VOLT", 40001, 3, 0, 1, 0, 0, 1),
        encoding="latin-1",
    )
    (mib / "pcf.dat").write_text(
        _row(
            "TEMP", "Temperature", 0, "K", 1, 8, 16, "", "", "N", "R", "CAL1",
            "F", "N", -9999, "", "SYS", 1, "R", "Y", -9999, "0", "B", "",
        )
        + _row(
            "STATUS", "Status", 0, "", 1, 4, 4, "", "", "S", "R", "TXT1",
            "F", "N", -9999, "", "SYS", 1, "R", "Y", -9999, "0", "B", "",
        )
        + _row(
            "VOLT", "Voltage", 0, "V", 1, 8, 16, "", "", "N", "R", "CAL2",
            "F", "N", -9999, "", "SYS", 1, "R", "Y", -9999, "0", "B", "",
        ),
        encoding="latin-1",
    )
    (mib / "custom.dat").write_text(_row("alpha", 42), encoding="latin-1")
    (mib / "empty.dat").touch()
    return mib
