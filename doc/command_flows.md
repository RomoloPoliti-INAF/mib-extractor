# CLI Command Flows

## `add`

Input:
- `mib_path`
- optional `--code`

Flow:
1. `cli.add_mib` calls `MibArchive.add`.
2. `MibArchive.add` validates the folder and checks for `.dat` files.
3. If `code` is not provided, it generates one from `vdf.dat` (`NAME` + `RELEASE.ISSUE`).
4. It copies the MIB into `.mib_archive/mibs/<code>`.
5. It stores metadata in `.mib_archive/registry.json`.

Output:
- assigned code
- cache path

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI add
    participant A as MibArchive
    participant FS as Filesystem

    U->>C: add mib_path [--code]
    C->>A: add(mib_path, code)
    A->>FS: validate folder and .dat files
    A->>FS: copytree to .mib_archive/mibs/<code>
    A->>FS: write registry.json entry
    A-->>C: MibRecord
    C-->>U: code + cache path
```

## `remove`

Input:
- `code` (prefix allowed if unique)

Flow:
1. `cli.remove_mib` calls `MibArchive.remove`.
2. `MibArchive.resolve_code` resolves the full code.
3. It deletes the related cache directory.
4. It removes the entry from the JSON registry.

Output:
- removal confirmation

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI remove
    participant A as MibArchive
    participant FS as Filesystem

    U->>C: remove code
    C->>A: remove(code)
    A->>A: resolve_code(code)
    A->>FS: delete cache directory
    A->>FS: update registry.json
    A-->>C: removed record
    C-->>U: removal confirmation
```

## `rename`

Input:
- `code` (prefix allowed if unique)
- `new_code`

Flow:
1. `cli.rename_mib` calls `MibArchive.rename`.
2. It resolves the full code and validates `new_code` uniqueness.
3. It renames the cache directory.
4. It updates the registry JSON entry.

Output:
- rename confirmation

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI rename
    participant A as MibArchive
    participant FS as Filesystem

    U->>C: rename code new_code
    C->>A: rename(code, new_code)
    A->>A: resolve_code(code)
    A->>FS: rename cache folder
    A->>FS: rewrite registry.json key
    A-->>C: updated record
    C-->>U: rename confirmation
```

## `list`

Input:
- none

Flow:
1. `cli.list_mibs` calls `MibArchive.list`.
2. It renders a Rich table with archive fields.

Output:
- table of archived MIBs

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI list
    participant A as MibArchive

    U->>C: list
    C->>A: list()
    A-->>C: [MibRecord]
    C-->>U: Rich table
```

## `spids`

Input:
- `code` (prefix allowed if unique)
- optional repeatable `--filter`

Flow:
1. `cli.list_spids` delegates to `_print_spids`.
2. It resolves the full code.
3. `MibArchive.list_spids` reads `pid.dat` and builds `(SPID, DESCR)` entries.
4. It applies a case-insensitive text filter on description.
5. It highlights matched terms in `bold yellow`.
6. It renders a Rich table with the full resolved code in the title.

Output:
- filtered/unfiltered SPID + description table

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI spids
    participant A as MibArchive
    participant P as pid.dat

    U->>C: spids code [--filter ...]
    C->>A: resolve_code(code)
    C->>A: list_spids(resolved_code)
    A->>P: read rows
    A-->>C: [SpidRecord]
    C->>C: apply filters + highlight terms
    C-->>U: Rich table (title uses full code)
```

## `spid`

Input:
- `code` (prefix allowed if unique)
- numeric `spid`

Flow:
1. `cli.show_spid` resolves the full code.
2. It loads SPIDs from `MibArchive.list_spids`.
3. It filters by the requested SPID.
4. It renders a single-entry table.

Output:
- single-SPID table or not-found message

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI spid
    participant A as MibArchive

    U->>C: spid code spid_number
    C->>A: resolve_code(code)
    C->>A: list_spids(resolved_code)
    A-->>C: [SpidRecord]
    C->>C: select record by SPID
    C-->>U: one-row table or not-found
```

## `build-spid-map`

Input:
- `code` (prefix allowed if unique)
- `--spid` (repeatable or CSV)
- `--output`
- `--format` (`parquet` or `pickle`)

Flow:
1. `cli.build_spid_map_command` resolves code and normalizes SPID list.
2. It gets the cache path from registry via `MibArchive.get`.
3. `build_and_save_spid_map` creates `MibDb_Essential` on cached MIB.
4. `build_spid_map_table` joins `PLF + PCF` per SPID via `get_parametrs_by_spid`.
5. `save_spid_map_table` writes the output in the requested format.

Output:
- serialized SPID parameter map file

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI build-spid-map
    participant A as MibArchive
    participant B as build_spid_map
    participant M as MibDb_Essential
    participant FS as Filesystem

    U->>C: build-spid-map code --spid ... --output ... --format ...
    C->>A: resolve_code(code)
    C->>A: get(resolved_code)
    A-->>C: MibRecord(cache_path)
    C->>B: build_and_save_spid_map(cache_path, spids, output, format)
    B->>M: load MIB tables
    B->>M: get_parametrs_by_spid for each SPID
    B->>FS: write parquet/pickle output
    B-->>C: output path
    C-->>U: save confirmation
```
