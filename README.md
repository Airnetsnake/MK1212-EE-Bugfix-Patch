# MK1212 AD — Singleplayer Bugfix Patch (ATTILA EE + RBO_x64)

Standalone, schema-verified singleplayer bugfix `.pack` (`!mk1212_ee_bugfix_patch.pack`) for **Total War: ATTILA Enhanced Edition** + **Medieval Kingdoms 1212 AD** + **RBO_x64**.

## Included Verified Singleplayer Fixes (13)

1. **All 9 missed/unscaled Elephants (`main_units`)**: Rescales all 8 Indian/Matchlock/Mercenary elephants to Earl's Zagwe/Makuria scale (`3464/1377`, `4232/1505`, `4648/1574`, Matchlock `5048/1670`, squad size `72`) AND rescales `mk_ghu_t3_hathnal_cannon_elephants` (`2774/832` → `4774/2832` using Earl's exact `+2000/+2000` war-elephant formula, fixing the `555/166` Sistan exploit).
2. **8 MK1212 units missing from Earl `main_units` (`main_units`)**: Restores RBO squad sizes on 7 Jerusalem T1 units (`mk_jer_t1_*`: `120/90/60/150/210/180` instead of old `130/70/140/160`) and fixes `mk_khw_t3_tirkash_band` (`80m 1111/333` → `60m 1007/302` matching Ilkhanate T3).
3. **5 missed Elephants & 10 missed Camels in `unit_set_to_unit_junctions`**: Adds `mk_ghu_t2_indian_elephants`, `mk_khw_t1..t3_indian_elephants`, and `mk_merc_ind_t1_indian_elephants` to `earl_unit_set_elephant` + `earl_unit_set_elephant_cheap` (and `missile_units_bows` where missing) so `earl_elephant_habitat` (`-80%` cost / `-40%` upkeep) and caps apply consistently; adds 10 missed camel units (`earl_haf_t1..t3_armored_camel_cavalry`, `mk_aor_mag_t1_tuareg_camel_riders`, `mk_ghu_t1..t3_camelry`, `mk_khw_t1..t3_camelry`) to `earl_unit_set_camel` (`-30%` `earl_camel_habitat`).
4. **MK1212 #1 & #36 — Stonecutter, Architects & Bricklayers construction discounts (`building_effects_junction`)**: Fixes `74` rows from `province_to_province_own` to `province_to_region_own` so construction cost discounts apply in the host settlement as well as adjacent provinces.
5. **MK1212 #2 — Form Persia completion message (`.loc`)**: Restores the 3 missing Russian localisation keys (`title`, `primary`, `secondary`) for `mk_event_persian_empire_formed`.
6. **MK1212 #5 — HRE Reform V missing `+1` Public Order (`effect_bundles_to_effects_junctions`)**: Adds `att_effect_public_order_events (+1)` alongside the existing `+25` Imperial Authority growth on `mk_effect_bundle_reform_5`.
7. **MK1212 #15 & #35 — Ghurid, Arab & African barracks limit (`building_levels`)**: Limits `mk_bld_{easkingdoms,arakingdoms,afrkingdoms}_military_barracks_{1,2,3}` (9 rows) to 1 per settlement (`att_military_infantry`), preventing duplicate barracks while keeping Mamluk/siege/mercenary chains available.
8. **MK1212 #16 — Swapped Foot Zaffones portraits (`unit_variants`)**: Fixes swapped `mk_ven_t2_foot_zaffones` (High) and `mk_ven_t3_foot_zaffones` (Late) unit cards without overwriting Earl RBO's mounted Zaffones cards.
9. **MK1212 #17 — Seasonal effects mapped to all 186 MK1212AD provinces (`season_province_effect_bundles`)**: Vanilla ATTILA only covered `att_prov_*` names, leaving 186 renamed `mk_prov_*` provinces without seasonal effects. Maps all 186 provinces (`2,232` rows: 180 exact 1-to-1 region-derived climates + 6 Mediterranean islands).
10. **MK1212 #18 — Gun Foundry technology tooltip (`effects`, `technology_effects_junction`, `.loc`)**: Adds the missing unlock tooltip (`Открывает найм: Большая бомбарда, Мортира`) to all 5 Gun Foundry techs using valid `artillery_positive.png` and `faction_to_faction_own_unseen = 1.0`.
11. **MK1212 #19 — Ghurid T2 Indian Elephants tech requirement (`unit_required_technology_junctions`)**: Moves `mk_ghu_t2_indian_elephants` from Tier 3 (`mk_east_military_centralized_army_structure`) to Tier 2 (`mk_east_military_furusiyya_manuals`).
12. **MK1212 #21 — Passive Timurid invasion (`timurid_invasion.lua`)**: Restores the accidentally commented-out `cm:add_time_trigger("timurid_war", 0.1)` and adds ATTILA-native `is_null_interface()` + `"rebels"` guards for razed regions.
13. **MK1212 #34 — Leaderless army integrity CTD + Pretender stopgap (`pretender_crash_stopgap.lua`, `effect_bundles`)**: Fixes the `< 0` typo on line 82 of `pretender_crash_stopgap.lua` and applies a temporary `+100` integrity bundle to leaderless field armies/navies (using ATTILA-native liveness checks and a CQI cache for zero end-turn lag) so no revolt CTD can fire before a replacement general is assigned.

## Installation & Load Order

1. Copy `dist/!mk1212_ee_bugfix_patch.pack` into `Total War Attila/data/`.
2. Enable it in your ATTILA EE mod list **above** `earl_ai_enhancement.pack`, `realistic_battle_overhaul_ultimate_1212_integrated.pack`, and `1-1212scripts.pack` (and below `@@@@@@rbo_x64_ee.pack` and `!crowns_gods_cogs_rus.pack`).

## Build & Verify

```bash
python build_mk1212_bugfix_patch.py
python test_bugfix_patch.py
```
