# VISE v0.8.0 `core/src/core_dll.cpp` — tracer wiring extract

## tracer setup after image match (lines 5576-5600)
```cpp
            TraceSession trace_session{trace_config};
            g_tracer.set_enabled(false);
            g_tracer.clear_records();
            g_tracer.clear_filters();
            g_tracer.set_flags(trace_config.unnamed_only, true, true, 0);
            vise::core::NativeTracer::HookControl control = nullptr;
#if VISE_NEAR_HOOK_WIN64
            if (matched_profile->build == "1.0.2.1" && !hashes->empty() &&
                match->identity.image_size >= ScriptTraceHook::site_rva + ScriptTraceHook::expected.size()) {
                auto* site = reinterpret_cast<uint8_t*>(matched_base + ScriptTraceHook::site_rva);
                if (!g_script_trace.installed && g_script_trace.site != site) {
                    g_script_trace.site = site;
                    g_script_trace.ready = false;
                }
                if (g_script_trace.site == site)
                    control = [](bool on) noexcept { return g_script_trace.toggle(on); };
            }
#endif
            g_handler_hashes.store(std::move(hashes), std::memory_order_release);
            g_tracer.configure(std::move(known_native_names),
                               root_path / utf8_to_path(trace_config.file), control);
            g_tracer.set_enabled(trace_config.enabled);
            if (trace_config.enabled && !g_tracer.stats().game_hook_active)
                log(VISE_LOG_WARN, "native tracer: game dispatch hook unavailable");

```

## tracer bridge export (lines 8083-8091)
```cpp
VISE_CORE_API int VISE_CALL vise_core_get_native_tracer_bridge(void* out, uint32_t size)
{
    if (!out || size < sizeof(vise_native_tracer_api_v1))
        return 0;
    const auto api = g_tracer.bridge();
    std::memcpy(out, &api, sizeof(api));
    return 1;
}

```
