# Follow-up after the session-30 bundle: cache cleared, root cause found and fixed

The owner deleted `C:/unreal_project/VODKA/cache` entirely (no backup) and launched the game once
(21:20-21:36 local). The cache was rebuilt from scratch (`dstorage store: new ... emptied_mb=0`;
data.bin 6.74 GB, index.bin 3.33 MB). Result: the radio wheel still showed an empty slot for our
station (owner screenshot + probe launch 4).

- `logs/` — the cache-cleared run (launcher.log, konchelga-probe.log with launch 4 appended,
  vicerpf_mods.log) and `reinstall-v09-patched.log`.
- `evidence/ui-regression-root-cause.json` — full evidence chain.

Root cause (verified offline): the installed `data.rpf` held the **unpatched**
`radiostationmetadata.zmt` (1808 bytes, 24 rows) instead of the patched 2416-byte table (25 rows).
The v0.10.0 install and the rollback in session 29 were done with the release `vicerpf 0.4.0`,
which does not support `.patch.json`: it added `data/audio/radiostationmetadata.zmt.patch.json`
as a separate file entry and left the table equal to the base game. Session 27's working install
(session 27/28, UI worked) had the patched table (`entry 17c04d5d27d5ae28 is 1808 bytes, the new
contents 2416`). The cache was never the cause; the cache hypothesis is refuted.

Fix applied: reinstalled the same v0.9.0 package with the patched local CLI
`work/vicerpf-src/target/release/vicerpf.exe` at 21:46. Now installed:
`radiostationmetadata.zmt` 2416 bytes, sha256 `bf5482c6…a3dd0`, 25 items incl. row `0xEC536D31`,
patch.json no longer present as a file; music/sounds/packlist/BankSizes/AWC/locales unchanged
(v0.9.0 hashes); pack still at file offset `0x6A556F000`; `verify --deep` 0 problems.
Expected in game: name and icon return (as in session 28); sound still absent (separate gate).
