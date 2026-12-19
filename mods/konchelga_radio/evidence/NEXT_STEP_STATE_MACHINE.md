# NEXT STEP - class-32 state machine: why our handle goes 0xffff (session 56)


Endorse the agent plan: offline RE of the class-32 state machine, NO run until the cause of
state 0/1 is understood. Sharpening from run18 telemetry:

## The decisive symptom
Our type-1 stream IS valid briefly: state 1->4->5 with handle 0x00b0/0x00a9 at probe t=14-28 s.
Then from t~120-134 s: handle=0xffff, state 0<->1, +0x60=0 for the rest; tick re-selects the track
3x/s and re-calls stream_setup (2636x). Control Flash FM holds state 5 with a valid handle throughout.
So the stream SETUP/OPEN succeeds; the gate is what INVALIDATES/RELEASES the handle afterwards
(transition 5->0), not what creates it. Focus RE on the rejection path, not the setup path.

## Where to look (the rejection condition)
- predicate 0x51cc9a0 (decides 'stream active') and handle-check 0x51cca70: find the exact branch
  that fails for our stream but passes for stock. Log/compare the fields it reads.
- gate 0x1168950 / 0x11688a0 and setup 0x11b0bd0 / 0x11b13e0: what writes handle=0xffff and state=0,
  and under what condition. Find the write of 0xffff to the handle field and its caller.
- +0x60=0 on our stream vs stock: likely the voice/provider binding is absent. Our MUSIC type-1
  stream never binds a class-208 voice (class-208 only arises from branch 4 / type=3 non-music).
  Hypothesis: the validity predicate requires a bound voice/provider; our music stream has none,
  so it is rejected and re-setup in a loop. Verify what stock music binds that we do not.

## Caveat - do NOT over-weight '0 AWC reads'
vicerpf_mods.log shows 0 AWC reads for BOTH our pack and stock (stock AWC also invisible there).
That log does not capture AWC data reads (different IO path). So '0 AWC reads' is NOT proof of data
starvation. The state machine (handle 0xffff, +0x60=0) is the real evidence. Keep the AWC block-table
self-consistency check (0xA3 entries sum to 0x55 data size; stream-word tag counts) as a parallel
sanity check, not the main lead.

## Decisive offline RE deliverable
A written causal chain: 'handle set to 0xffff at <RVA> because <condition> fails; condition reads
<field>; our stream has <value> vs stock <value>'. Only after this is understood, design ONE data
fix and run 19. If a hook is needed, it must pass prerun_verify.py and register ok(0) first.

## Discipline (roadmap)
- One data variable per run; hooks are diagnostics. Pre-run gate mandatory (prerun_verify.py + 7x ok(0)).
- D14: in run19 do NOT open the radio wheel until the non-music window + class-208 have lived >=60 s
  with the station selected; the window opens at arbitrary clock times (D13), not at track end.
- Do not repeat D1-D14. Stock Flash FM stays the control. Rollback: staging-v0.18.0 + probe v0.18.

## Report
evidence/STATE_MACHINE_RE.md (causal chain) + run19-result.json/logs when run. Update PROJECT_STATE/
CHANGELOG/ROADMAP wall 11.
