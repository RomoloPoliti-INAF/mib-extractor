# General Program Test Report

Execution date:
- 2026-02-26

## Automated tests

Executed command:

```bash
./venv/bin/pytest -q
```

Result:
- `12 passed`

## Covered scope

- MIB archive flow (`add`, `list`, `remove`, `rename`)
- partial-code unique resolution and ambiguity handling
- SPID extraction (`spids`, `spid`) with filters
- SPID map build with `pickle` serialization

## Operational notes

- files outside active flows were renamed with `del_` prefix
- command and class documentation is available in this folder
