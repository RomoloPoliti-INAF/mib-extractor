# Changelog

All notable changes to this project are documented in this file.

## [Unreleased]

### Changed
- Replaced Poetry with uv for dependency locking, project environments, builds, and CI.
- Command-map exports now include APID, instrument and MIB-version metadata.
- `build-command-map --apid` now accepts repeated and comma-separated APIDs in one export.
- Migrated the complete `scos-packet-decoder` CLI from argparse to rich-click.
- SCOS-2000 CPH and TM/TC headers are now removed before CCSDS command decoding.

### Added
- Added the independently buildable `scos-mib-reader` workspace package for raw/SQLite MIB access and SPID/APID mappings.
- Added the `scos-packet-decoder` workspace package for decoding hexadecimal CCSDS/PUS telecommands from generated command-map pickle files.
- Added `scos-packet-decode info` for inspecting pickle and parquet command maps.
- Added an EDDS XML inspection notebook that reads namespaced `Packet` nodes as hexadecimal strings.
- Added SimGen-compatible APID extraction to the XML notebook, including per-packet records, APID frequency counts, and a preview of the first 20 APIDs.

## [0.3.0] - 2026-03-03

### Added
- Added telecommand parameter extraction/runtime support aligned with `ParamDef` behavior.

### Changed
- Updated project metadata and documentation to release version `0.3.0`.
