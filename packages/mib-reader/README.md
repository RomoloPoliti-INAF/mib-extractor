# scos-mib-reader

Reusable SCOS MIB reader distributed in the `mib-extractor` uv workspace.

It reads either a raw directory of tab-separated `.dat` tables or a complete
MIB precompiled into one SQLite database. Packet mappings combine:

- `PID` for SPID, APID and packet metadata;
- `PLF` for parameter placement;
- `PCF` for parameter definitions.

```python
from scos_mib_reader import MibReader, precompile_mib

precompile_mib("path/to/mib", "mib.sqlite")

mib = MibReader("mib.sqlite")
packet = mib.packet_for_spid(40001)
packets = mib.packets_for_apid(804)
mapping = mib.build_mapping()
```
