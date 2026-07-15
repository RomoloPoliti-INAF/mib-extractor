from dataclasses import dataclass

from .errors import InvalidPacketError

COMMON_HEADER_SIZE = 60
TM_HEADER_SIZE = 16
TC_HEADER_SIZE = 44


@dataclass(frozen=True, slots=True)
class ScosEnvelopeHeader:
    packet_type: int
    version: int
    packet_size: int
    header_size: int
    apid: int
    sequence_count: int
    service_type: int
    service_subtype: int


def strip_scos_header(
    packet: bytes, *, strict_length: bool = True
) -> tuple[bytes, ScosEnvelopeHeader]:
    """Remove the SCOS-2000 CPH and TM/TC packet header."""
    if len(packet) < COMMON_HEADER_SIZE:
        raise InvalidPacketError(
            f"SCOS packet is shorter than the {COMMON_HEADER_SIZE}-byte common header"
        )

    packet_size = int.from_bytes(packet[28:32], "big")
    packet_type = (packet[32] >> 4) & 0xF
    version = packet[32] & 0xF

    if packet_type == 1:
        specific_size = TM_HEADER_SIZE
        apid_offset = 70
        sequence_offset = 72
        service_offset = 74
        subtype_offset = 75
    elif packet_type == 2:
        specific_size = TC_HEADER_SIZE
        apid_offset = 92
        sequence_offset = 94
        service_offset = 96
        subtype_offset = 97
    else:
        raise InvalidPacketError(
            f"Unsupported SCOS packet type {packet_type}; expected TM=1 or TC=2"
        )

    header_size = COMMON_HEADER_SIZE + specific_size
    if len(packet) < header_size + 6:
        raise InvalidPacketError(
            f"SCOS packet does not contain a complete {header_size}-byte header "
            "followed by a CCSDS primary header"
        )
    if strict_length and packet_size not in {0, len(packet)}:
        raise InvalidPacketError(
            f"SCOS packet-size field declares {packet_size} bytes, got {len(packet)}"
        )

    header = ScosEnvelopeHeader(
        packet_type=packet_type,
        version=version,
        packet_size=packet_size,
        header_size=header_size,
        apid=int.from_bytes(packet[apid_offset : apid_offset + 2], "big"),
        sequence_count=int.from_bytes(
            packet[sequence_offset : sequence_offset + 2], "big"
        ),
        service_type=packet[service_offset],
        service_subtype=packet[subtype_offset],
    )
    return packet[header_size:], header
