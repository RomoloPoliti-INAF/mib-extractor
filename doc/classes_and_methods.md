# Involved Classes And Methods

## `MibArchive` (`src/mib_extractor/mib_archive.py`)

Responsibility:
- local MIB archive management (registry + cache)

Main methods:
- `add(mib_path, code=None)`: imports MIB and creates registry entry.
- `remove(code)`: removes entry and cache.
- `rename(code, new_code)`: renames entry and cache.
- `list()`: lists archive records.
- `get(code)`: returns one resolved record.
- `list_spids(code)`: extracts SPID/description from `pid.dat`.
- `resolve_code(code, existing_codes=None)`: resolves full code from partial input.

Helper methods:
- `_generate_code(...)`, `_extract_mission_and_version(...)`, `_slugify(...)`
- `_load_registry()`, `_save_registry()`

## `MibRecord` (`src/mib_extractor/mib_archive.py`)

Dataclass representing one archived MIB:
- `code`, `source_path`, `cache_path`, `added_at`, `dat_files`

## `SpidRecord` (`src/mib_extractor/mib_archive.py`)

Minimal dataclass for SPID listing:
- `spid`, `descr`

## `MibDb_Essential` (`src/mib_extractor/mib_reader.py`)

Responsibility:
- reading MIB tables from filesystem

Main methods:
- `load_table(table_name)`: loads `<table_name>.dat` into a DataFrame.
- `get_table(table_name)`: lazy access with in-memory cache.
- `version` property: MIB version from `VDF`.

Related functions:
- `get_parametrs_by_spid(mib, spid)`: `PLF + PCF` join for SPID parameter definitions.

## `build_spid_map` module (`src/mib_extractor/build_spid_map.py`)

Main functions:
- `build_spid_map_table(mib, spids)`: builds serializable multi-SPID table.
- `save_spid_map_table(spid_table, output_file, output_format)`: writes parquet/pickle.
- `build_and_save_spid_map(mib_folder, spids, output_file, output_format)`: end-to-end orchestration.

## CLI module (`src/mib_extractor/cli.py`)

Responsibility:
- command exposure and output formatting

Utility functions:
- `_complete_codes`, `_normalize_filter_terms`, `_normalize_spid_values`
- `_description_matches_filters`, `_highlight_description`, `_print_spids`

Commands:
- `add`, `remove`, `rename`, `list`, `spids`, `spid`, `build-spid-map`
