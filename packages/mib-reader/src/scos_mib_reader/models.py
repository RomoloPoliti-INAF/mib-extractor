from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class ParameterDefinition:
    mnemonic: str
    description: str
    byte_offset: int
    bit_offset: int
    bit_length: int
    ptc: int
    pfc: int
    unit: str = ""
    category: str = "X"
    nature: str = "X"
    calibration_ref: str = ""
    interpolation: str = "F"
    endianness: str = "B"
    occurrences: int = 1
    occurrence_length: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PacketDefinition:
    spid: int
    apid: int
    packet_type: int
    packet_subtype: int
    description: str
    pi1_value: int = 0
    pi2_value: int = 0
    tpsd: int = -1
    data_field_header_size: int = -9999
    parameters: tuple[ParameterDefinition, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["parameters"] = [parameter.to_dict() for parameter in self.parameters]
        return result


@dataclass(frozen=True, slots=True)
class MibMapping:
    packets: tuple[PacketDefinition, ...]
    mib_version: str | None = None

    @property
    def by_spid(self) -> dict[int, PacketDefinition]:
        return {packet.spid: packet for packet in self.packets}

    @property
    def by_apid(self) -> dict[int, tuple[PacketDefinition, ...]]:
        result: dict[int, list[PacketDefinition]] = {}
        for packet in self.packets:
            result.setdefault(packet.apid, []).append(packet)
        return {apid: tuple(packets) for apid, packets in result.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "mib_version": self.mib_version,
            "packets": [packet.to_dict() for packet in self.packets],
        }
