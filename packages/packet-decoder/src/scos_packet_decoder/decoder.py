from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

import pandas as pd

from .command_map import CommandMap
from .errors import (
    AmbiguousCommandError,
    CommandNotFoundError,
    InvalidPacketError,
)
from .models import DecodedPacket, DecodedParameter, PacketHeader
from .scos_envelope import ScosEnvelopeHeader, strip_scos_header


def _normalise_hex(packet_hex: str) -> bytes:
    cleaned = "".join(packet_hex.split()).removeprefix("0x").removeprefix("0X")
    if not cleaned:
        raise InvalidPacketError("Packet is empty")
    if len(cleaned) % 2:
        raise InvalidPacketError("Hexadecimal packets must contain complete bytes")
    try:
        return bytes.fromhex(cleaned)
    except ValueError as exc:
        raise InvalidPacketError("Packet contains non-hexadecimal characters") from exc


def _prepare_packet(
    packet_hex: str,
    *,
    input_format: str,
    strict_length: bool,
) -> tuple[bytes, ScosEnvelopeHeader | None]:
    packet = _normalise_hex(packet_hex)
    if input_format == "scos":
        return strip_scos_header(packet, strict_length=strict_length)
    if input_format == "ccsds":
        return packet, None
    raise ValueError("input_format must be 'scos' or 'ccsds'")


def _validate_scos_identity(
    scos: ScosEnvelopeHeader | None, ccsds: PacketHeader
) -> None:
    if scos is None:
        return
    scos_identity = (scos.apid & 0x7FF, scos.service_type, scos.service_subtype)
    ccsds_identity = (ccsds.apid, ccsds.service_type, ccsds.service_subtype)
    if scos_identity != ccsds_identity:
        raise InvalidPacketError(
            f"SCOS header identity {scos_identity} does not match CCSDS {ccsds_identity}"
        )


def _extract_unsigned(packet: bytes, bit_offset: int, bit_length: int) -> int:
    if bit_offset < 0 or bit_length <= 0:
        raise InvalidPacketError(
            f"Invalid bit range: offset={bit_offset}, length={bit_length}"
        )
    end = bit_offset + bit_length
    if end > len(packet) * 8:
        raise InvalidPacketError(
            f"Parameter ending at bit {end} exceeds packet size {len(packet) * 8}"
        )
    shift = len(packet) * 8 - end
    return (int.from_bytes(packet, "big") >> shift) & ((1 << bit_length) - 1)


def _as_int(value: Any, *, default: int = 0) -> int:
    if pd.isna(value):
        return default
    return int(value)


def _as_text(value: Any, *, default: str = "") -> str:
    if pd.isna(value):
        return default
    text = str(value).strip()
    return text or default


def _decode_value(
    packet: bytes,
    *,
    bit_offset: int,
    bit_length: int,
    ptc: int,
    pfc: int,
    endian: str,
) -> int | float | str:
    raw = _extract_unsigned(packet, bit_offset, bit_length)

    if ptc == 4:
        sign = 1 << (bit_length - 1)
        return raw - (1 << bit_length) if raw & sign else raw

    if ptc == 5 and bit_length in {32, 64} and bit_offset % 8 == 0:
        raw_bytes = raw.to_bytes(bit_length // 8, "big")
        prefix = "<" if endian.upper() == "L" else ">"
        return struct.unpack(f"{prefix}{'f' if bit_length == 32 else 'd'}", raw_bytes)[
            0
        ]

    if ptc in {7, 8} and bit_length % 8 == 0:
        raw_bytes = raw.to_bytes(bit_length // 8, "big")
        if ptc == 8:
            return raw_bytes.rstrip(b"\x00").decode("ascii", errors="replace")
        return raw_bytes.hex().upper()

    if ptc == 9 and pfc == 17 and bit_length == 48:
        synchronisation = (raw >> 47) & 1
        coarse = (raw >> 16) & 0x7FFFFFFF
        fine = raw & 0xFFFF
        suffix = " unsync" if synchronisation else ""
        return f"1/{coarse:010}:{fine}{suffix}"

    return raw


def _expected_raw(row: pd.Series) -> int | None:
    if _as_text(row.get("ELTYPE")) != "F":
        return None
    if _as_text(row.get("INTER"), default="R") != "R":
        return None
    text = _as_text(row.get("VALUE"))
    if not text:
        return None
    radix = _as_text(row.get("RADIX"), default="D").upper()
    base = {"B": 2, "O": 8, "D": 10, "H": 16}.get(radix, 10)
    try:
        return int(text, base)
    except ValueError:
        return None


class PacketDecoder:
    """Decode complete CCSDS/PUS telecommands using a generated command map."""

    def __init__(self, command_map: CommandMap):
        self.command_map = command_map

    @classmethod
    def from_pickle(cls, path: str | Path) -> PacketDecoder:
        return cls(CommandMap.from_file(path))

    @classmethod
    def from_file(cls, path: str | Path) -> PacketDecoder:
        return cls(CommandMap.from_file(path))

    @staticmethod
    def parse_header(packet: bytes, *, strict_length: bool = True) -> PacketHeader:
        if len(packet) < 10:
            raise InvalidPacketError(
                "A CCSDS/PUS telecommand must be at least 10 bytes"
            )

        packet_id = int.from_bytes(packet[0:2], "big")
        sequence = int.from_bytes(packet[2:4], "big")
        length_field = int.from_bytes(packet[4:6], "big")
        expected_length = length_field + 7
        if strict_length and len(packet) != expected_length:
            raise InvalidPacketError(
                f"CCSDS length field declares {expected_length} bytes, got {len(packet)}"
            )

        return PacketHeader(
            version=(packet_id >> 13) & 0x7,
            packet_type=(packet_id >> 12) & 0x1,
            secondary_header=bool((packet_id >> 11) & 0x1),
            apid=packet_id & 0x7FF,
            sequence_flags=(sequence >> 14) & 0x3,
            sequence_count=sequence & 0x3FFF,
            packet_length=length_field,
            pus_version=(packet[6] >> 4) & 0x7,
            acknowledgement=packet[6] & 0xF,
            service_type=packet[7],
            service_subtype=packet[8],
            source_id=packet[9],
        )

    def candidate_commands(
        self,
        packet_hex: str,
        *,
        data_offset_bytes: int = 10,
        input_format: str = "scos",
        strict_length: bool = True,
    ) -> tuple[str, ...]:
        packet, scos = _prepare_packet(
            packet_hex, input_format=input_format, strict_length=strict_length
        )
        header = self.parse_header(packet, strict_length=strict_length)
        _validate_scos_identity(scos, header)
        names = self.command_map.commands_for_identity(
            header.apid, header.service_type, header.service_subtype
        )
        scored: list[tuple[int, str]] = []

        for name in names:
            rows = self.command_map.rows_for_command(name)
            score = 0
            rejected = False
            for _, row in rows.iterrows():
                expected = _expected_raw(row)
                if expected is None or pd.isna(row.get("BIT")):
                    continue
                try:
                    actual = _extract_unsigned(
                        packet,
                        data_offset_bytes * 8 + _as_int(row["BIT"]),
                        _as_int(row["ELLEN"]),
                    )
                except InvalidPacketError:
                    rejected = True
                    break
                if actual != expected:
                    rejected = True
                    break
                score += 1
            if not rejected:
                scored.append((score, name))

        if not scored:
            return ()
        best_score = max(score for score, _ in scored)
        return tuple(sorted(name for score, name in scored if score == best_score))

    def decode(
        self,
        packet_hex: str,
        *,
        command_name: str | None = None,
        data_offset_bytes: int = 10,
        input_format: str = "scos",
        strict_length: bool = True,
    ) -> DecodedPacket:
        packet, scos = _prepare_packet(
            packet_hex, input_format=input_format, strict_length=strict_length
        )
        header = self.parse_header(packet, strict_length=strict_length)
        _validate_scos_identity(scos, header)

        if command_name is None:
            candidates = self.candidate_commands(
                packet_hex,
                data_offset_bytes=data_offset_bytes,
                input_format=input_format,
                strict_length=strict_length,
            )
            if not candidates:
                raise CommandNotFoundError(
                    f"No command matches APID={header.apid}, "
                    f"type={header.service_type}, subtype={header.service_subtype}"
                )
            if len(candidates) > 1:
                raise AmbiguousCommandError(candidates)
            command_name = candidates[0]

        rows = self.command_map.rows_for_command(command_name)
        base = rows.iloc[0]
        identity = (
            _as_int(base["APID"]),
            _as_int(base["TYPE"]),
            _as_int(base["STYPE"]),
        )
        packet_identity = (header.apid, header.service_type, header.service_subtype)
        if identity != packet_identity:
            raise CommandNotFoundError(
                f"Command {command_name!r} has identity {identity}, "
                f"packet has {packet_identity}"
            )

        parameters: list[DecodedParameter] = []
        for _, row in rows.iterrows():
            if pd.isna(row.get("PNAME")) or pd.isna(row.get("BIT")):
                continue
            bit_length = _as_int(row["ELLEN"])
            if bit_length <= 0:
                continue
            relative_offset = _as_int(row["BIT"])
            value = _decode_value(
                packet,
                bit_offset=data_offset_bytes * 8 + relative_offset,
                bit_length=bit_length,
                ptc=_as_int(row["PTC"], default=-1),
                pfc=_as_int(row["PFC"], default=-1),
                endian=_as_text(row.get("ENDIAN"), default="B"),
            )
            parameters.append(
                DecodedParameter(
                    name=_as_text(row["PNAME"]),
                    description=_as_text(row.get("DESC")),
                    bit_offset=relative_offset,
                    bit_length=bit_length,
                    ptc=_as_int(row["PTC"], default=-1),
                    pfc=_as_int(row["PFC"], default=-1),
                    unit=_as_text(row.get("UNIT")),
                    element_type=_as_text(row.get("ELTYPE")),
                    value=value,
                )
            )

        return DecodedPacket(
            header=header,
            command_name=command_name,
            description=_as_text(base.get("DESCR_CCF")),
            parameters=tuple(parameters),
        )
