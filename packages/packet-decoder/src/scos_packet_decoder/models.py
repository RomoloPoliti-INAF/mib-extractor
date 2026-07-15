from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class PacketHeader:
    version: int
    packet_type: int
    secondary_header: bool
    apid: int
    sequence_flags: int
    sequence_count: int
    packet_length: int
    pus_version: int
    acknowledgement: int
    service_type: int
    service_subtype: int
    source_id: int


@dataclass(frozen=True, slots=True)
class DecodedParameter:
    name: str
    description: str
    bit_offset: int
    bit_length: int
    ptc: int
    pfc: int
    unit: str
    element_type: str
    value: int | float | str


@dataclass(frozen=True, slots=True)
class DecodedPacket:
    header: PacketHeader
    command_name: str
    description: str
    parameters: tuple[DecodedParameter, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class CommandMapInfo:
    file: str | None
    format: str
    map_type: str
    apids: tuple[int, ...]
    instrument: str | None
    mib_version: str | None
    commands: int
    rows: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
