"""Schemas required to build packet and parameter mappings from a SCOS MIB."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Column:
    name: str
    dtype: str
    default: Any


def _columns(*items: tuple[str, str, Any]) -> tuple[Column, ...]:
    return tuple(Column(*item) for item in items)


SCHEMAS: dict[str, tuple[Column, ...]] = {
    "VDF": _columns(
        ("NAME", "string", ""),
        ("COMMENT", "string", ""),
        ("DOMAINID", "Int64", -9999),
        ("RELEASE", "Int64", 0),
        ("ISSUE", "Int64", 0),
    ),
    "PID": _columns(
        ("TYPE", "Int64", -9999),
        ("STYPE", "Int64", -9999),
        ("APID", "Int64", -9999),
        ("PI1_VAL", "Int64", 0),
        ("PI2_VAL", "Int64", 0),
        ("SPID", "Int64", -9999),
        ("DESCR", "string", ""),
        ("UNIT", "string", ""),
        ("TPSD", "Int64", -1),
        ("DFHSIZE", "Int64", -9999),
        ("TIME", "string", "N"),
        ("INTER", "Int64", -9999),
        ("VALID", "string", "Y"),
        ("CHECK", "Int64", 0),
        ("EVENT", "string", "N"),
        ("EVID", "string", ""),
    ),
    "PIC": _columns(
        ("TYPE", "Int64", -9999),
        ("STYPE", "Int64", -9999),
        ("PI1_OFF", "Int64", -9999),
        ("PI1_WID", "Int64", -9999),
        ("PI2_OFF", "Int64", -9999),
        ("PI2_WID", "Int64", -9999),
        ("APID", "Int64", 99999),
    ),
    "PLF": _columns(
        ("NAME", "string", ""),
        ("SPID", "Int64", -9999),
        ("OFFBY", "Int64", -9999),
        ("OFFBI", "Int64", -9999),
        ("NBOCC", "Int64", 1),
        ("LGOCC", "Int64", 0),
        ("TIME", "Int64", 0),
        ("TDOCC", "Int64", 1),
    ),
    "PCF": _columns(
        ("NAME", "string", ""),
        ("DESCR", "string", ""),
        ("PID", "Int64", 0),
        ("UNIT", "string", ""),
        ("PTC", "Int64", 0),
        ("PFC", "Int64", 0),
        ("WIDTH", "Int64", 0),
        ("VALID", "string", ""),
        ("RELATED", "string", ""),
        ("CATEG", "string", "X"),
        ("NATUR", "string", "X"),
        ("CURTX", "string", ""),
        ("INTER", "string", "F"),
        ("USCON", "string", "N"),
        ("DECIM", "Int64", -9999),
        ("PARVAL", "string", ""),
        ("SUBSYS", "string", ""),
        ("VALPAR", "Int64", 1),
        ("SPTYPE", "string", "R"),
        ("CORR", "string", "Y"),
        ("OBTID", "Int64", -9999),
        ("DARC", "string", "0"),
        ("ENDIAN", "string", "B"),
        ("DESCR2", "string", ""),
    ),
    "TXP": _columns(
        ("NUMBR", "string", ""),
        ("FROM", "string", "0"),
        ("TO", "string", "0"),
        ("ALTXT", "string", ""),
    ),
    "MCF": _columns(
        ("IDENT", "string", ""),
        ("DESCR", "string", ""),
        ("POL1", "Float64", 0.0),
        ("POL2", "Float64", 0.0),
        ("POL3", "Float64", 0.0),
        ("POL4", "Float64", 0.0),
        ("POL5", "Float64", 0.0),
    ),
    "CAP": _columns(
        ("NUMBR", "string", ""),
        ("XVALS", "string", "0"),
        ("YVALS", "string", "0"),
    ),
}
