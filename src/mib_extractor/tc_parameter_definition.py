from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .calibration_strategy import CalibrationStrategy


from bitstring import BitStream



@dataclass(slots=True)
class TcParamDef:
    """Exact mapping of one row in cpc.dat."""

    pname: str
    desc: str
    ptc: int
    pfc: int
    dispfmt: str
    radix: str
    unit: str
    categ: str
    prfref: str
    ccaref: str
    pafref: str
    inter: str
    defval: str
    corr: str
    obtid: str
    descr2: str
    endian: str

    bit_offset: int = 0
    bit_length: int = 0

    calibrator: Optional[CalibrationStrategy] = None

    value: int | float | str | None = None
    calibrated: int | float | str | None = None

    def reset_runtime(self) -> None:
        self.value = None
        self.calibrated = None

    def calibrate(self) -> None:
        if self.calibrator is None:
            self.calibrated = self.value
        else:
            self.calibrated = self.calibrator(self.value)  # type: ignore[arg-type]

    def extract(self, packet:str, base_byte_offset: int = 0) -> int | str:
        """
        Extract raw value from packet bytes.
        """
        packet_bytes = BitStream(hex=packet)
        coord=self.param_coord()
        if coord is None:
            raise ValueError(f"Unsupported PTC/PFC combination: PTC={self.ptc}, PFC={self.pfc}")
        else:
            build_unpack_format = coord  # self.build_unpack_format()
        # breakpoint()
        # binary = BitStream(bytes=packet_bytes)
        # binary = BitStream(hex=packet_hex)
        bit_offset = self.bit_offset #(base_byte_offset * 8) + (self.byte_location * 8) + self.bit_location

        val = packet_bytes.unpack(f"bits:{bit_offset},{build_unpack_format}")[1:]
        # breakpoint()
  
        if self.ptc == 9 and self.pfc == 17:
            val = f"1/{val[1]:010}:{val[2]}{' unsync' if val[0] == 1 else ''}"
        else:
            val = val[0]
        self.value = val # type: ignore
        return val # type: ignore

    def extract_utc(
        self,
        packet_hex: str,
        *,
        base_bit_offset: int = 0,
        date_zero: str = "1970-01-01T00:00:00Z",
        spacecraft_id: int = -121,
    ) -> str:
        """Backward-compatible wrapper for explicit UTC extraction."""
        if not (self.ptc == 9 and self.pfc == 17):
            raise ValueError("extract_utc is available only for PTC=9/PFC=17 parameters.")
        utc_value = self.extract(
            packet_hex,
            base_bit_offset=base_bit_offset,
            auto_utc=True,
            date_zero=date_zero,
            spacecraft_id=spacecraft_id,
        )
        if not isinstance(utc_value, str):
            raise ValueError("UTC extraction did not produce a string value.")
        return utc_value

    

    def build_unpack_format(self) -> str:
            if self.ptc == 2:
                return f"int:{self.bit_length}"      # signed integer
            if self.ptc == 1:
                return f"uint:{self.bit_length}"     # unsigned integer
            if self.ptc == 5:
                if self.bit_length == 32:
                    return "float:32"
                if self.bit_length == 64:
                    return "float:64"
            return f"uint:{self.bit_length}"
    
    def param_coord(self):
        elem=None
        match self.ptc:
            case 2:
                elem = f"uint:{self.pfc}"
            case 3:
                ar = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 24, 32, 48, 64]
                elem = f"uint:{ar[self.pfc]}"
            case 4:
                ar = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 24, 32, 48, 64]
                elem = f"int:{ar[self.pfc]}"
            case 8:
                elem = f"bytes:{self.pfc}"
            case 9:
                if self.pfc == 17:
                    elem = "uint:1,uint:31,uint:16"
        return elem