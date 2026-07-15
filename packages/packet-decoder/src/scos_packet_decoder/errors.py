class PacketDecoderError(Exception):
    """Base error raised by the packet decoder."""


class InvalidPacketError(PacketDecoderError):
    """The hexadecimal packet or its header is invalid."""


class CommandNotFoundError(PacketDecoderError):
    """No command definition matches the packet."""


class AmbiguousCommandError(PacketDecoderError):
    """More than one command definition matches the packet."""

    def __init__(self, candidates: tuple[str, ...]):
        self.candidates = candidates
        names = ", ".join(candidates[:10])
        suffix = " ..." if len(candidates) > 10 else ""
        super().__init__(
            f"Packet matches {len(candidates)} commands: {names}{suffix}. "
            "Pass command_name explicitly."
        )
