# Konchelga Radio (Native Mod)

This is the native radio station mod for GTA VI. It adds a new station to the radio wheel without replacing any stock stations.

## Current Status
- **Registration**: Station is successfully registered in the radio wheel (hash 0xEC536D31).
- **UI**: Icon, name, and category are correctly displayed.
- **Sound**: The native audio-config graph (schema 86/166) has been built. To solve the playback issue without reverse-engineering the entire 14.5 MB radioschedule.zmt, we use a **VISE plugin** (konchelga_stream.asi) that hooks into the game's radio manager and programmatically triggers the audio engine to stream our AWC files when our station is selected.

## Directory Structure
- tools/: Python scripts for building the audio-config graph and AWC banks.
- vise/: C source code for the VISE stream plugin.
- probe/: Rust source code for read-only diagnostics.
- templates/: JSON templates for radiostationmetadata.zmt and global.zldbmt.
