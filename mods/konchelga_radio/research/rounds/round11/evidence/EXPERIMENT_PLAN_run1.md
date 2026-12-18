# План эксперимента — сессия 31, Прогон 1 из 2 (N=1)

Дата: 18.12.2026. Конвенция: проверено запуском / проверено офлайн / гипотеза.

## Прогон 1 из 2 — «проверка сосуществования» (read-only, N=1)

**Что меняем:** только установка VISE v0.8.0 в `C:\unreal_project\VODKA` (бэкап `xinput1_4.dll` делает
установщик: `xinput1_4.dll.pre-vise.bak`), `vise.ini` с включённым трейсером, опциональные плагины
VISE отключены (`plugins\.disabled`), `scripts\` пуст, наш `konchelga_tracer_ctl.asi` v0.1.0.
Мод v0.9.0, сток, расписание — без изменений.

**Критерии (что проверяем):**
1. `vise.log`: `matched target image: build='1.0.2.1'`, `game_hook_active` (script-thread hook
   установлен, native registry 6857), плагин загружен (`loaded=1, failed=0`).
2. Наш мод: имя/иконка POSHLAYA MOLLY на месте; probe: `m_TotalStations=142`, `UI[24] match=true`,
   `GetRadioStationUiData(0xEC536D31)=0xec536d31`.
3. `vicerpf_mods.dll` грузится и читает TOC пака; `konchelga_probe.dll` грузится.
4. Сток играет, наша станция молчит (статус не изменился).

**Откат:** `Install-VISE.cmd /uninstall C:\unreal_project\VODKA`, затем вернуть
`xinput1_4.dll.pre-vise.bak` → `xinput1_4.dll` (sha256 `64098378…0d4b`).

**Результат (проверено запуском):** все критерии выполнены (см. `evidence/install-coexistence.json`).
Побочный эффект: трейсер, включённый в `vise.ini` на всю сессию, дал 4–6 fps (вместо ~37–41);
наш плагин-контроллер не подключился из-за ошибки в проверке кода возврата моста (v0.1.0 → v0.1.1).
