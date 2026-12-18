# larp / VODKA audio layer — what the public source shows (session 31)

`ViceRadio`'s reference files are named `src/larp/radio.rs` and `src/larp/sound.rs`
(VISE `docs/ui/radio.md`). The public runner repository `skuza-oss/vodka` (VODKA v0.7.7 is our
layer) has no such files; its audio code is `crates/larp-hle/src/modules/audio.rs` (1929 lines,
fetched 2026-12-18 from `main`). Header of that file:

> The console's audio hardware (`AcpHal.dll`):
> * the APU heap: host memory with 32-bit device addresses;
> * SHAPE context arrays allocated from it;
> * the audio coprocessor's command and message queues, where every command completes at once
>   and is acknowledged as the hardware would;
> * the XMA decoder: enabled XMA contexts are decoded on a thread of ours into their output
>   rings, like the hardware does.
>
> SHAPE's other units (rate conversion, EQ, filters, mixing through flowgraphs) are not
> emulated, so voices that need them stay silent. Mixed audio leaves through the host's WASAPI,
> which titles and middleware reach through COM like on PC. fmod's console build sets up the
> coprocessor inside `System_Create` and waits there for its first command to be acknowledged;
> the title uses only XMA contexts.

Facts relevant to a ViceRadio-style path (Path B):

- On this runner the game's audio is the emulated console APU: voices are XMA contexts decoded
  by the runner into PCM rings; the runner mixes and plays through host WASAPI.
- `src/larp/radio.rs` / `sound.rs` are not part of the public VODKA tree. Whether they are
  ViceRadio's own bindings to the larp layer (e.g. a ViceHook/larp sound API that accepts PCM
  for a voice) is **unknown** from public sources.
- Therefore Path B (ViceRadio-style feeding from our own decoder) would start with an unknown
  interface: the public runner exposes the APU emulation, not a documented "play PCM as radio"
  call. This is recorded as an open question, not as a plan.
