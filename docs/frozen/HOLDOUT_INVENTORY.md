# Held-out defect inventory (D62, pre-registered)

Recorded 29 Nov 2026, before the freeze, from Defects4REST at `265db1165e54b01a0698af0fd28d345169a5449f`
(`bug_replication/<project>/<defect>/README.md` folder names only; computed like `review.py inventory`). The IDs
themselves are not listed here, to keep the firewall; after the freeze, `review.py endpoints --expect-count N
--expect-sha256 H` must reproduce these values exactly, so the validator's endpoint file covers every defect.

| Project | Defects | SHA-256 of the sorted defect IDs (newline-joined) |
|---|---|---|
| Podman (held-out) | 23 | `f851ff54e6284cbacfced97a6e9f40cf8e0bb65a7b5e60394e20448380f50ff9` |
| nocodb (held-out) | 6 | `278cb6237f8abedf3a0b668c02f83649fbe8725bdaadfe3f3ce835cfc0f57d44` |
| RESTCountries (development) | 16 | `36bc9c9a061079e63b02f4ab628014d8e0f0d34d357aaa3ec37734a3b422fb33` |
| Dolibarr (development) | 24 | `82956606e5f4288e1c177c10fa706a0870832ececb420cdc5c3e42614ab34110` |

Endpoint-section coverage (E81, counts only): all 23 Podman and all 6 nocodb READMEs have a triggering-endpoint
heading with at least one path.

Re-check 29 Nov 2026 (E86): `bug_replication/nocodb/` has exactly 6 defect folders, matching the benchmark README's table (6); all 6 appear in `nocodb_info.csv` (its other 57 rows are mined issues without a replication package). Inventory unchanged.
