# NEXT STEP (session 57) - corrections from re-parsing run18 + required kill hook

Independent re-parse of evidence/run18/run/konchelga-probe.log (ours +0x020 class-32):

## Corrections to the run18 summary
1. Our stream DOES reach state 5 with valid handle + flags 0x0101 MULTIPLE times: seg3 t=16-28
   (handle 0x00b0->0x00a9) AND t=426-480 (handle 0x009d, sustained). 'state 5 only t=14-28 then never'
   is inaccurate - it recovers late. The fall is t=120-424 (state 0<->1, handle 0xffff, flags 0).
2. reason +0x58 = 0 in EVERY sample. The 2 s probe tick never catches the brief state-6 kill; it sees
   the post-reset state 0/1 (stream_setup zeroes +0x60..+0x63, state=1). Existing dumps CANNOT tell
   which 0x126f60 branch fired.
3. +0x340/+0x348 (provider, candidate 3) and +0x61c are BEYOND the probe dump range (+0x0000..+0x0140).
   Existing dumps cannot compare them.
4. SILENCE PERSISTS AT STATE 5 with a valid handle. 'Accepted (state 5)' is NOT sufficient for audio.
   The real silence gate is audio-data-to-voice (AWC provider -> voice), plus the kill loop.

## Therefore: offline RE + existing dumps is INSUFFICIENT. Add LOW-FREQUENCY read-only hooks
- 0x127320 (kill): log obj, reason(edx), caller RVA. Fires only on kill -> perf-safe. Gives the exact
  kill reason (7=0x126f60 ret1, 5=ret2, 2/3=earlier transitions) and call site -> narrows the branch.
- 0x126f60 (state-5 evaluator): log return + fields [obj+0x94],[obj+0x340],[obj+0x348],[obj+0x61c],
  [obj+0x78]->station->[+0x650]; ours vs control. Throttled.
- 0x4fc4550 / 0x51d3b90 (duration vs position, candidate 1): returned values ours vs control; if
  duration==0 or position>=duration immediately -> AWC/class-8 duration data fix.

## Priority
Candidate 3 (provider +0x340/+0x348 empty) and candidate 1 (duration) are most data-actionable; the
kill+evaluator hooks show which branch fires and why. ALSO investigate why a state-5 valid-handle
stream is silent (AWC data supply to the voice) - that is the actual silence, not just the loop.

## Discipline
Hooks pass prerun_verify.py + ok(0) before any run; low-frequency only (D6: no per-tick hot hooks).
One data variable per run. D14: no radio wheel until window+class-208 live >=60 s. Stock Flash FM control.
Run 19 only after the kill reason + branch are captured. Report: evidence/run19-result.json + logs.

## Offline parallel (no run)
RE 0x4fc4550 (duration source: AWC 0x48 music-header sample-count / class-8 +0x0F duration) and verify
our AWC duration encoding matches stock; verify 0xA3 block table sums to 0x55 data size. These are
sanity checks, not a substitute for the kill hook.
