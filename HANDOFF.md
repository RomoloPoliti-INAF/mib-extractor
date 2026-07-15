# Development Handoff

Last updated: 2026-07-15

## Current architecture

The repository is an uv workspace with one lock file and three independently
buildable distributions:

- `mib-extractor`: MIB archive and SPID/APID map generation CLI;
- `scos-mib-reader`: reusable raw/SQLite MIB reader;
- `scos-packet-decoder`: command-map-driven CCSDS/PUS telecommand decoder.

Install and build the complete workspace with:

```bash
uv sync --all-packages
uv build --all-packages
```

## Completed work

- Migrated the project and CI from Poetry to uv.
- Extracted the MIB reader into the `scos-mib-reader` workspace package.
- Added the `scos-packet-decoder` package and migrated its CLI to rich-click.
- Added pickle and parquet command-map inspection through
  `scos-packet-decode info`.
- Added SCOS envelope removal before CCSDS decoding. The packet decoder handles
  the 60-byte common header followed by either the 16-byte TM header or the
  44-byte TC header.
- Added multi-APID command-map generation. `--apid` can be repeated or contain
  comma-separated values; duplicates are removed and APIDs are sorted.
- Added command-map metadata for APIDs, instrument, MIB version, and map type;
  the inspection CLI also reports command and row counts calculated from the
  table.
- Added [`examples/read_xml_packets.ipynb`](examples/read_xml_packets.ipynb) for
  inspecting EDDS XML packet captures.

## EDDS XML notebook

The notebook currently:

1. opens the path configured in `XML_FILE`;
2. handles XML namespaces and finds every `Packet` node recursively;
3. stores node contents in `packets` as hexadecimal strings, not
   `xml.etree.ElementTree.Element` instances;
4. extracts an APID for every packet into records shaped as
   `{"packet": packet_hex, "apid": apid}`;
5. prints the first 20 APIDs and builds an APID frequency table.

The APID logic intentionally matches SimGen
`src/SimGen/t2r/core/preprocess.py`: for the EDDS telemetry packets, skip the
76-byte SCOS header (`152` hexadecimal characters), read the first CCSDS word,
and calculate `packet_id & 0x07FF`.

The configured validation capture contained 13,284 valid packets:

- APID 236: 148 packets;
- APID 237: 13,074 packets;
- APID 242: 62 packets.

This fixed 76-byte offset is appropriate for the EDDS TM capture used during
development. Use the packet decoder's SCOS parser when TM and TC envelopes may
both occur.

## Command-map examples

Generate one map containing multiple APIDs:

```bash
uv run mib-extractor build-command-map MIB_CODE \
  --apid 172 --apid 188 \
  --output output/commands.pkl \
  --format pickle \
  --instrument SIMBIO
```

The equivalent compact option is `--apid 172,188`. A multi-APID export stores
`apid=None` and `apids=[172, 188]` in DataFrame metadata; a single-APID export
keeps the scalar `apid` for backward compatibility.

## Verification status

The latest implementation checks completed successfully:

```bash
uv lock --check
uv run ruff check .
uv build --all-packages
```

The multi-APID targeted suite passed 33 tests. The last complete test run
reported 53 passed and 19 failed; all 19 failures are legacy `TcParamDef`
expectation mismatches and were already present outside the current workspace
and notebook changes.

The XML notebook was executed against the configured EDDS capture. All 13,284
packet records were parsed, and the first-20-APID loop completed successfully.

## Next considerations

- Resolve or update the 19 legacy `TcParamDef` tests before treating the full
  suite as green.
- Consider moving the EDDS XML/APID helpers from the notebook into a reusable
  library module if they become part of production processing.
- Keep pickle loading restricted to trusted command maps because unpickling can
  execute arbitrary code.
