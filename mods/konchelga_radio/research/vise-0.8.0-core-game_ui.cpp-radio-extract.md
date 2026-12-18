# VISE v0.8.0 `core/src/game_ui.cpp` — radio code extract

Source: https://github.com/letilav0/VISE tag v0.8.0 (commit 0674cd5), file `core/src/game_ui.cpp`, MIT.

## Constants (lines 89-112)
```cpp
constexpr uint32_t radio_parser_rva = 0x5B23F90u;
constexpr uint32_t radio_reader_rva = 0x2462970u;
constexpr uint32_t radio_vtable_rva = 0x61DA110u;
constexpr std::size_t radio_entry_size = 0x18u;
constexpr std::size_t radio_max_entries = 64u;
// audRadioAudioEntity registry, the table the game's wheel draws from.
constexpr uint32_t radio_manager_global_rva = 0x0AB5CDF8u;
constexpr uint32_t radio_station_alloc_rva = 0x4F97130u;
constexpr uint32_t radio_station_ctor_rva = 0x1984410u;
constexpr uint32_t radio_station_init_rva = 0x242ECB0u;
constexpr std::size_t radio_manager_table_offset = 0x40u;
constexpr std::size_t radio_manager_count_offset = 0x840u;
constexpr std::size_t radio_manager_unlocked_offset = 0x964u;
constexpr std::size_t radio_manager_table_capacity =
    (radio_manager_count_offset - radio_manager_table_offset) / sizeof(void*);
constexpr uint32_t radio_stock_count = 141u;
constexpr uint32_t radio_stock_unlocked = 22u;
constexpr std::size_t radio_station_size = 0x660u;
constexpr std::size_t radio_station_metadata_offset = 0x360u;
constexpr std::size_t radio_metadata_size = 80u;
constexpr std::size_t radio_metadata_flags_offset = 1u;
constexpr std::size_t radio_metadata_key_offset = 8u;
constexpr uint32_t radio_metadata_category_mask = 0x3Cu;
constexpr uint8_t radio_metadata_class_id = 0x10u;
```

## Symbol specs (lines 348-370)
```cpp
constexpr SymbolSpec radio_symbols[] = {
    {"radio.parser", radio_parser_rva,
     "56 57 53 48 81 EC C0 00 00 00 48 8D 5C 24 28 48 89 CF"},
    {"radio.reader", radio_reader_rva,
     "66 85 D2 74 11 0F B7 C2 44 39 01 74 12 48 83 C1 18 48 FF C8 75 F2"},
};

// The audRadioAudioEntity registry the wheel draws from: its station
// allocator, constructor and initializer, taken from the working radio mod.
constexpr SymbolSpec radio_registry_symbols[] = {
    {"radio.station_alloc", radio_station_alloc_rva,
     "BA 10 00 00 00 E9 36 50 E0 FF"},
    {"radio.station_ctor", radio_station_ctor_rva,
     "41 56 56 57 53 48 83 EC 38 C5 F8 29 74 24 20 48 89 D7 48 89 CE E8"},
    {"radio.station_init", radio_station_init_rva,
     "41 57 41 56 41 54 56 57 55 53 48 81 EC 80 00 00 00 C5 F9 7F 7C 24 70 C5"},
    {"radio.lock", hud_lock_rva, "41 57 41 56 56 57 55 53 48 83 EC 28 8B 69 1C"},
    {"radio.unlock", hud_unlock_rva,
     "48 8B 01 FF 49 10 75 2A 49 B8 00 00 00 00 FF FF"},
};

// Pause list: the layout-source parser path. The first five functions are
// called by us; the last four entries are also detoured (the entry bytes are
```

## Publish attempt against audRadioAudioEntity (lines 3850-3990)
```cpp
bool rebuild_radio_table_locked(GameUiRuntime& runtime) noexcept;

// One publish attempt against audRadioAudioEntity's station table. The title
// lock is held by the caller. The wheel only draws indices below `unlocked`,
// so this thunk replaces a visible stock slot (count and unlocked unchanged)
// exactly like the working radio mod does; appending past `unlocked` never
// draws. Each add walks down one broadcast slot, WKTT (index 20) first.
struct RadioPublishCall {
    enum class Outcome { ok, unavailable, not_supported, out_of_memory };

    GameUiRuntime* runtime = nullptr;
    uint32_t display_hash = 0u;
    bool text_ready = false;
    Outcome outcome = Outcome::not_supported;
    uint32_t slot = 0u;
    uint32_t key = 0u;
};

void radio_publish_thunk(void* user)
{
    auto& call = *static_cast<RadioPublishCall*>(user);
    GameUiRuntime& runtime = *call.runtime;
    GameUiGame& game = runtime.game;
    if (!game.radio_manager_global) {
        call.outcome = RadioPublishCall::Outcome::not_supported;
        return;
    }
    void* const manager = *game.radio_manager_global;
    if (!manager) {
        call.outcome = RadioPublishCall::Outcome::unavailable;
        return;
    }

    auto* const bytes = static_cast<uint8_t*>(manager);
    uint32_t count = 0u;
    uint32_t unlocked = 0u;
    std::memcpy(&count, bytes + radio_manager_count_offset, sizeof(count));
    std::memcpy(&unlocked, bytes + radio_manager_unlocked_offset, sizeof(unlocked));
    constexpr uint32_t first_slot = radio_stock_unlocked - 2u;
    if (count != radio_stock_count || unlocked > radio_manager_table_capacity ||
        runtime.radio_published > first_slot ||
        first_slot - runtime.radio_published >= unlocked) {
        call.outcome = RadioPublishCall::Outcome::not_supported;
        return;
    }

    auto* const table = reinterpret_cast<void**>(bytes + radio_manager_table_offset);
    for (uint32_t i = 0u; i < count; ++i) {
        if (!table[i]) {
            call.outcome = RadioPublishCall::Outcome::not_supported;
            return;
        }
    }

    const uint32_t slot = first_slot - runtime.radio_published;
    void* const original = table[slot];
    void* metadata = nullptr;
    std::memcpy(&metadata, static_cast<uint8_t*>(original) + radio_station_metadata_offset,
                sizeof(metadata));
    if (!metadata) {
        call.outcome = RadioPublishCall::Outcome::not_supported;
        return;
    }
    uint8_t class_id = 0u;
    std::memcpy(&class_id, metadata, sizeof(class_id));
    if (class_id != radio_metadata_class_id) {
        call.outcome = RadioPublishCall::Outcome::not_supported;
        return;
    }

    std::array<uint8_t, radio_metadata_size> descriptor{};
    std::memcpy(descriptor.data(), metadata, descriptor.size());
    uint32_t flags = 0u;
    uint32_t stock_key = 0u;
    std::memcpy(&flags, descriptor.data() + radio_metadata_flags_offset, sizeof(flags));
    std::memcpy(&stock_key, descriptor.data() + radio_metadata_key_offset, sizeof(stock_key));
    // Only a visible broadcast slot (the same check the mod makes) is replaced.
    if (stock_key == 0u || (flags & radio_metadata_category_mask) != 0u) {
        call.outcome = RadioPublishCall::Outcome::not_supported;
        return;
    }
    // The wheel resolves the label through the stock key's text; keep the stock
    // key and relabel it separately. A text-hook-only key can leave the station
    // entry without a resolved label. Use the broadcast category like the mod.
    const uint32_t key = stock_key;
    flags &= ~radio_metadata_category_mask;
    std::memcpy(descriptor.data() + radio_metadata_flags_offset, &flags, sizeof(flags));
    std::memcpy(descriptor.data() + radio_metadata_key_offset, &key, sizeof(key));

    // Keep the descriptor alive for the process: the station stores the pointer.
    // A game-allocator block can be reused and leaves the wheel with garbage.
    // Use a bounded static pool rather than VirtualAlloc so it works identically
    // on Windows and Linux without leaking under LSan.
    alignas(16) static std::array<std::array<uint8_t, radio_metadata_size>, 64u>
        g_radio_descriptors{};
    static std::atomic<std::size_t> g_radio_descriptor_next{0u};
    const std::size_t pool_index =
        g_radio_descriptor_next.fetch_add(1u, std::memory_order_relaxed);
    if (pool_index >= g_radio_descriptors.size()) {
        call.outcome = RadioPublishCall::Outcome::out_of_memory;
        return;
    }
    void* const descriptor_copy = g_radio_descriptors[pool_index].data();
    std::memcpy(descriptor_copy, descriptor.data(), descriptor.size());

    void* const station = game.radio_station_alloc(radio_station_size);
    if (!station) {
        call.outcome = RadioPublishCall::Outcome::out_of_memory;
        return;
    }
    game.radio_station_ctor(station, descriptor_copy);
    game.radio_station_init(station);

    // The lock was held throughout, but re-read rather than trust the snapshot.
    if (*game.radio_manager_global != manager || table[slot] != original) {
        call.outcome = RadioPublishCall::Outcome::not_supported;
        return;
    }
    uint32_t count_now = 0u;
    uint32_t unlocked_now = 0u;
    std::memcpy(&count_now, bytes + radio_manager_count_offset, sizeof(count_now));
    std::memcpy(&unlocked_now, bytes + radio_manager_unlocked_offset, sizeof(unlocked_now));
    if (count_now != count || unlocked_now != unlocked) {
        call.outcome = RadioPublishCall::Outcome::not_supported;
        return;
    }

    table[slot] = station;
    ++runtime.radio_published;

    call.slot = slot;
    call.key = key;
    call.outcome = RadioPublishCall::Outcome::ok;
}

vise_status_t radio_registry_publish(
    GameUiRuntime& runtime,
    uint32_t display_hash) noexcept
{
    if (!runtime.radio_registry_ok || !runtime.game.radio_manager_global ||
        !runtime.game.radio_station_alloc || !runtime.game.radio_station_ctor ||
```
