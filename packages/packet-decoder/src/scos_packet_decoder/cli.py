import json
import sys
from collections.abc import Sequence
from pathlib import Path

import rich_click as click

from .command_map import CommandMap
from .decoder import PacketDecoder
from .errors import PacketDecoderError

click.rich_click.USE_RICH_MARKDOWN = True
click.rich_click.USE_RICH_TRACEBACK = True
click.rich_click.USE_RICH_ARGUMENTS = True

CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}


@click.group(context_settings=CONTEXT_SETTINGS)
def cli() -> None:
    """Inspect command maps and decode CCSDS/PUS telecommands."""


@cli.command()
@click.argument(
    "map_file",
    type=click.Path(path_type=Path, exists=True, dir_okay=False, readable=True),
)
def info(map_file: Path) -> None:
    """Show APID, instrument, MIB version and map statistics."""
    try:
        map_info = CommandMap.from_file(map_file).info
    except (OSError, TypeError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(json.dumps(map_info.to_dict(), indent=2))


@cli.command()
@click.option(
    "--map",
    "map_file",
    required=True,
    type=click.Path(path_type=Path, exists=True, dir_okay=False, readable=True),
    help="Command map in pickle or parquet format.",
)
@click.option("--packet", required=True, help="Complete packet as hexadecimal text.")
@click.option(
    "--command",
    "command_name",
    help="Command name when automatic detection is ambiguous.",
)
@click.option(
    "--data-offset",
    type=click.IntRange(min=0),
    default=10,
    show_default=True,
    metavar="BYTES",
    help="Offset of application data from the start of the packet.",
)
@click.option(
    "--input-format",
    type=click.Choice(["scos", "ccsds"], case_sensitive=False),
    default="scos",
    show_default=True,
    help="Framing of the hexadecimal input; SCOS headers are removed first.",
)
@click.option(
    "--no-strict-length",
    is_flag=True,
    help="Allow captured bytes outside the declared CCSDS packet length.",
)
def decode(
    map_file: Path,
    packet: str,
    command_name: str | None,
    data_offset: int,
    input_format: str,
    no_strict_length: bool,
) -> None:
    """Decode one complete hexadecimal packet and print JSON."""
    try:
        decoded = PacketDecoder.from_file(map_file).decode(
            packet,
            command_name=command_name,
            data_offset_bytes=data_offset,
            input_format=input_format.lower(),
            strict_length=not no_strict_length,
        )
    except (OSError, TypeError, ValueError, PacketDecoderError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(json.dumps(decoded.to_dict(), indent=2))


def _normalise_arguments(argv: Sequence[str] | None) -> list[str]:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] not in {"decode", "info", "-h", "--help"}:
        arguments.insert(0, "decode")
    return arguments


def main(argv: Sequence[str] | None = None) -> int:
    """Console entry point with compatibility for the original direct options."""
    arguments = _normalise_arguments(argv)
    if argv is None:
        cli.main(args=arguments, prog_name="scos-packet-decode")
    else:
        cli.main(
            args=arguments,
            prog_name="scos-packet-decode",
            standalone_mode=False,
        )
    return 0
