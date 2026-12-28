# MK1212 AD — Singleplayer Bugfix Patch (ATTILA EE + RBO_x64)

Standalone, schema-verified singleplayer bugfix `.pack` (`!mk1212_ee_bugfix_patch.pack`) for **Total War: ATTILA Enhanced Edition** + **Medieval Kingdoms 1212 AD** + **RBO_x64**.

## Included Verified Singleplayer Fixes (11)

1. **Ghurid, Khwarazmian & Mercenary Indian Elephants balance & squad size (`main_units`)**: Rescales all 8 elephant units missed in Earl's RBO rebalancing to match Earl's own Zagwe/Makuria scale (`3464/1377`, `4232/1505`, `4648/1574`, Matchlock `+28%` premium `5048/1670`, squad size `72`). With Ghurids' `-80%` recruit / `-60%` upkeep faction trait, T1 elephants now cost `693 / 551` instead of the `289 / 174` exploit.
2. **MK1212 #1 & #36 — Stonecutter, Architects & Bricklayers construction discounts (`building_effects_junction`)**: Fixes `74` rows from `province_to_province_own` to `province_to_region_own` so construction cost discounts apply in the host settlement as well as adjacent provinces.
3. **MK1212 #2 — Form Persia completion message (`.loc`)**: Restores the 3 missing Russian localisation keys (`title`, `primary`, `secondary`) for `mk_event_persian_empire_formed`.
4. **MK1212 #5 — HRE Reform V missing `+1` Public Order (`effect_bundles_to_effects_junctions`)**: Adds `att_effect_public_order_events (+1)` alongside the existing `+25` Imperial Authority growth on `mk_effect_bundle_reform_5`.
5. **MK1212 #15 & #35 — Ghurid, Arab & African barracks limit (`building_levels`)**: Limits `mk_bld_{easkingdoms,arakingdoms,afrkingdoms}_military_barracks_{1,2,3}` (9 rows) to 1 per settlement (`att_military_infantry`), preventing duplicate barracks while keeping Mamluk/siege/mercenary chains available.
6. **MK1212 #16 — Swapped Foot Zaffones portraits (`unit_variants`)**: Fixes swapped `mk_ven_t2_foot_zaffones` (High) and `mk_ven_t3_foot_zaffones` (Late) unit cards without overwriting Earl RBO's mounted Zaffones cards.
7. **MK1212 #17 — Seasonal effects mapped to all 186 MK1212AD provinces (`season_province_effect_bundles`)**: Vanilla ATTILA only covered `att_prov_*` names, leaving 186 renamed `mk_prov_*` provinces without seasonal effects. Maps all 186 provinces (`2,232` rows: 180 exact 1-to-1 region-derived climates + 6 Mediterranean islands).
8. **MK1212 #18 — Gun Foundry technology tooltip (`effects`, `technology_effects_junction`, `.loc`)**: Adds the missing unlock tooltip (`Открывает найм: Большая бомбарда, Мортира`) to all 5 Gun Foundry techs using valid `artillery_positive.png` and `faction_to_faction_own_unseen = 1.0`.
9. **MK1212 #19 — Ghurid T2 Indian Elephants tech requirement (`unit_required_technology_junctions`)**: Moves `mk_ghu_t2_indian_elephants` from Tier 3 (`mk_east_military_centralized_army_structure`) to Tier 2 (`mk_east_military_furusiyya_manuals`).
10. **MK1212 #21 — Passive Timurid invasion (`timurid_invasion.lua`)**: Restores the accidentally commented-out `cm:add_time_trigger("timurid_war", 0.1)` and adds ATTILA-native `is_null_interface()` + `"rebels"` guards for razed regions.
11. **MK1212 #34 — Leaderless army integrity CTD + Pretender stopgap (`pretender_crash_stopgap.lua`, `effect_bundles`)**: Fixes the `< 0` typo on line 82 of `pretender_crash_stopgap.lua` and applies a temporary `+100` integrity bundle to leaderless field armies/navies (using ATTILA-native liveness checks and a CQI cache for zero end-turn lag) so no revolt CTD can fire before a replacement general is assigned.

## Installation & Load Order

1. Copy `dist/!mk1212_ee_bugfix_patch.pack` into `Total War Attila/data/`.
2. Enable it in your ATTILA EE mod list **above** `earl_ai_enhancement.pack`, `realistic_battle_overhaul_ultimate_1212_integrated.pack`, and `1-1212scripts.pack` (and below `@@@@@@rbo_x64_ee.pack` and `!crowns_gods_cogs_rus.pack`).

## Build & Verify

```bash
python build_mk1212_bugfix_patch.py
python test_bugfix_patch.py
```
