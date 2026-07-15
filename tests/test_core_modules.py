from __future__ import annotations

import runpy

from mib_extractor.calibration_strategy import (
    CalibrationStrategy,
    LinearCalibration,
    PolynomialCalibration,
    SymbolicCalibration,
)
from mib_extractor.parameter_definition import ParamDef


class _FakeBitStream:
    def __init__(self, response: tuple[object, ...]) -> None:
        self.response = response
        self.last_expr: str | None = None

    def unpack(self, expr: str) -> tuple[object, ...]:
        self.last_expr = expr
        return self.response


def test_main_module_invokes_cli(monkeypatch) -> None:
    called = {"value": False}

    def _fake_cli() -> None:
        called["value"] = True

    import mib_extractor.cli as cli_mod

    monkeypatch.setattr(cli_mod, "cli", _fake_cli)
    runpy.run_module("mib_extractor.__main__", run_name="__main__")
    assert called["value"] is True


def test_calibration_strategy_is_abstract() -> None:
    class _Dummy(CalibrationStrategy):
        pass

    try:
        _Dummy()
        raise AssertionError("Expected TypeError for abstract class without __call__")
    except TypeError:
        assert True


def test_linear_calibration() -> None:
    calibration = LinearCalibration(dn1=0, dn2=10, eng1=100, eng2=200)
    assert calibration(5) == 150.0


def test_polynomial_calibration() -> None:
    calibration = PolynomialCalibration(coeffs=(1.0, 2.0, 3.0))
    # 1 + 2*x + 3*x^2 with x=2 -> 17
    assert calibration(2) == 17.0


def test_symbolic_calibration() -> None:
    calibration = SymbolicCalibration(mapping={1: "ONE"})
    assert calibration(1) == "ONE"
    assert calibration(99) == "UNKNOWN"


def _make_paramdef(*, ptc: int = 1, pfc: int = 1, bit_length: int = 16) -> ParamDef:
    return ParamDef(
        identifier="Identifier",
        mnemonic="MNEM",
        byte_location=1,
        bit_location=2,
        bit_length=bit_length,
        unit="V",
        category="N",
        curtx="",
        natur="R",
        ptc=ptc,
        pfc=pfc,
    )


def test_paramdef_properties_and_formats() -> None:
    signed = _make_paramdef(ptc=2, bit_length=12)
    assert signed.bit_offset == 10
    assert signed.is_signed is True
    assert signed.is_float is False
    assert signed.build_unpack_format() == "int:12"

    unsigned = _make_paramdef(ptc=1, bit_length=8)
    assert unsigned.build_unpack_format() == "uint:8"

    float32 = _make_paramdef(ptc=5, bit_length=32)
    assert float32.is_float is True
    assert float32.build_unpack_format() == "float:32"

    float64 = _make_paramdef(ptc=5, bit_length=64)
    assert float64.build_unpack_format() == "float:64"

    default_format = _make_paramdef(ptc=9, bit_length=48)
    assert default_format.build_unpack_format() == "uint:48"


def test_paramdef_calibrate_and_reset_runtime() -> None:
    param = _make_paramdef()
    param.value = 42
    param.calibrate()
    assert param.calibrated == 42

    param.calibrator = LinearCalibration(dn1=0, dn2=10, eng1=0, eng2=100)
    param.value = 5
    param.calibrate()
    assert param.calibrated == 50.0

    param.reset_runtime()
    assert param.value is None
    assert param.calibrated is None


def test_paramdef_extract_single_value() -> None:
    param = _make_paramdef(ptc=1, pfc=1, bit_length=8)
    fake = _FakeBitStream(response=("skip", 7))
    value = param.extract(fake, "uint:8")
    assert value == 7
    assert param.value == 7
    assert fake.last_expr == "bits:10,uint:8"


def test_paramdef_extract_scet_pair() -> None:
    param = _make_paramdef(ptc=9, pfc=17, bit_length=48)
    fake = _FakeBitStream(response=("skip", 123, 45))
    value = param.extract(fake, "uint:48")
    assert value == "1/0000000123:45"
    assert param.value == "1/0000000123:45"
