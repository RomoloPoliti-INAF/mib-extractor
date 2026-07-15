# scos-packet-decoder

Decode SCOS-2000 hexadecimal telecommands using a command-map pickle generated
by `mib-extractor build-command-map`.

The command-line interface is implemented with `rich-click` and supports
`-h`/`--help` on the root command and every subcommand.

By default, the decoder removes the SCOS-2000 envelope before parsing CCSDS:

- 60-byte Common Packet Header;
- 16-byte telemetry header or 44-byte telecommand header, selected by `PType`.

It validates the APID, service type and subtype copied into the SCOS header
against the enclosed CCSDS/PUS packet. CDF parameter offsets are interpreted
from byte 10 of that CCSDS packet.

```python
from scos_packet_decoder import PacketDecoder

decoder = PacketDecoder.from_pickle("output/SIMBIO_172.pkl")
decoded = decoder.decode(packet_hex, command_name="ZAH002R0")

print(decoded.header.apid)
for parameter in decoded.parameters:
    print(parameter.name, parameter.value, parameter.unit)
```

When numeric fixed CDF fields identify a single command, `command_name` can be
omitted. If several APID/type/subtype definitions remain possible, the decoder
raises `AmbiguousCommandError` and lists the command names.

Inspect a pickle or parquet command map:

```bash
uv run scos-packet-decode info output/SIMBIO_172.pkl
```

The result includes file format, map type, APIDs, instrument, MIB version,
number of commands and number of rows. Older exports do not contain MIB
metadata: in that case `mib_version` is `null`, while the instrument is inferred
from a filename such as `SIMBIO_172.pkl`.

Decode a packet and print JSON:

```bash
uv run scos-packet-decode decode \
  --map output/SIMBIO_172.pkl \
  --packet "$PACKET_HEX" \
  --command ZAH002R0
```

Use `--data-offset` only for packet layouts whose application data does not
start at byte 10. Use `--no-strict-length` to inspect captures containing bytes
outside the CCSDS packet length.

For an input that is already a bare CCSDS packet, bypass SCOS removal explicitly:

```bash
uv run scos-packet-decode decode \
  --input-format ccsds \
  --map output/SIMBIO_172.pkl \
  --packet "$CCSDS_PACKET_HEX"
```

## Security

Python pickle files can execute code while loading. Only use command maps that
you generated yourself or received from a trusted source.

## Current scope

The decoder supports static CDF offsets and fixed-size parameters. Dynamic
groups (`GRPSIZE`) and engineering calibration tables are intentionally left
for a later step; values are currently returned in raw form, except signed
integers, IEEE floats, character/octet strings, and SCET fields.
