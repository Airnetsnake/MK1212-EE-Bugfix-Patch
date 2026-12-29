# MK1212 AD & RBO — Modular Singleplayer Bugfix Suite (ATTILA EE)

Two clean, zero-overlap `.pack` mods built from a single verified pipeline so you can update or disable **MK 1212 AD base fixes** and **Earl RBO balance fixes** independently whenever either mod updates!

---

## Pack 1: `!mk1212_base_bugfix_patch.pack` (Pure MK 1212 AD Fixes — works with or without RBO)

1. **MK1212 #1 & #36 — Stonecutter, Architects & Bricklayers construction discounts (`building_effects_junction`)**: Fixes `74` rows (`province_to_province_own` → `province_to_region_own`) so discounts apply in host settlements as well as adjacent provinces.
2. **MK1212 #2 — Form Persia completion message (`.loc`)**: Restores the 3 missing Russian `.loc` keys for `mk_event_persian_empire_formed`.
3. **MK1212 #5 — HRE Reform V missing `+1` Public Order (`effect_bundles_to_effects_junctions`)**.
4. **MK1212 #15 & #35 — Ghurid, Arab & African barracks limit (`building_levels`)**: Limits `mk_bld_{easkingdoms,arakingdoms,afrkingdoms}_military_barracks_{1,2,3}` (9 rows) to 1 per settlement (`att_military_infantry`).
5. **MK1212 #16 — Swapped Foot Zaffones (High & Late) portraits (`unit_variants`)**.
6. **MK1212 #17 — Seasonal effects for all 186 MK1212AD `mk_prov_*` provinces (`season_province_effect_bundles`)**: `2,232` rows (180 exact 1-to-1 region-derived climates + 6 Mediterranean islands).
7. **MK1212 #18 — Gun Foundry technology tooltip (`effects`, `technology_effects_junction`, `.loc`)**: Valid `artillery_positive.png` icon and `faction_to_faction_own_unseen = 1.0`.
8. **Unit Technology Requirement Fixes (`unit_required_technology_junctions`)**:
   - Lithuania `mk_lit_t3_handgunners` (`mk_orth_military_provincial_military_administration` → `mk_barb_military_matchlock_design`).
   - Ghurid T2 elephants (#19) & T2 `mk_ghu_t2_khasa_khali` (T3 → T2 `mk_east_military_furusiyya_manuals`).
   - Removed erroneous T2 tech gate on 3 basic T1 Scandinavian `castle_1/city_walled_1` units (`mk_dan_t1_polearms`, `mk_nor_t1_bondir_crossbows`, `mk_nor_t1_polearms`).
9. **MK1212 #21 — Passive Timurid invasion (`timurid_invasion.lua`)**: Restores `timurid_war` trigger + ATTILA-native `is_null_interface()` and `"rebels"` guards.
10. **MK1212 #34 — Leaderless army integrity CTD + Pretender stopgap (`pretender_crash_stopgap.lua`, `effect_bundles`)**: Fixes L82 `< 0` bug and shields leaderless field armies/navies with `+100` temporary integrity (ATTILA-native checks + CQI cache).

---

## Pack 2: `!rbo_balance_bugfix_patch.pack` (Earl RBO & Submods Balance Fixes)

1. **All 9 missed/unscaled Elephants (`main_units` + `land_units`)**: Rescales all 8 Indian/Matchlock/Mercenary elephants to Earl's Zagwe/Makuria scale (`3464/1377`, `4232/1505`, `4648/1574`, Matchlock `5048/1670`, squad size `72`, `cap=110` on Ghurid T2), rescales `mk_ghu_t3_hathnal_cannon_elephants` (`2774/832` → `4774/2832`), AND aligns `mk_ghu_t2_indian_elephants` & `mk_merc_ind_t1_indian_elephants` in `land_units` to Earl's RBO elephant baseline (`morale=36, hp=+33, medium armour, spacing=3.0, mk_t2_tusk`, preserving RBO_x64 open-field spotting `2000`).
2. **11 MK1212 units (8 regular + 3 garrison) missing from Earl `main_units`**: Restores RBO squad sizes on 7 Jerusalem T1 units (`mk_jer_t1_*`), 3 garrison units (`mk_gran_t2_heavy_andalusian_crossbowmen_garrison` `130→120`, `mk_abb/ayy_t3_bedouin_lancers_garrison` `80→60`), and `mk_khw_t3_tirkash_band` (`80m 1111/333` → `60m 1007/302`).
3. **8 Tier-Progression Cost & Crossbow Size Ladder Fixes (`main_units`)**: `mk_khw_t2_ghulaman` (`1224/367 → 1770/531`), `earl_nor/swd/swi_t3_scouts` (`706 → 890`), `mk_lor_t3_horsemen` (`406/206 → 686/206`), and `120`-man uniform crossbows (`mk_nap_t2_crossbowmen`, `mk_gen_t3_militia_crossbowmen`, `mk_por_t3_besteiro_do_conto`).
4. **23 Missing Elephant & Camel `unit_set_to_unit_junctions` Links**: Restores 5 Indian elephants (`earl_unit_set_elephant`, `earl_unit_set_elephant_cheap`, `earl_unit_set_for_ai_recruitment_cap`, `missile_units_bows`) and 10 camels (`earl_unit_set_camel`).
5. **True `2.0×` Fast Research Tuning (`cheat_effect_bundles_to_effects_junctions`)**: Tunes `2x-fast-research_1212AD.pack` from `+175%` (`2.75×`) down to true `+100%` (`2.0×`) across all 62 factions.

---

## Pack 3 (Optional UI Mini-Mod): `!mk1212_visible_unit_caps_ui.pack`

- **Restores native ATTILA recruitment warnings** (`mechanics_population_ui.lua`): fixes MK1212's `splitstr[1]` bug that wiped out native cap-reached / tech-lock / building-lock lines on recruitable unit hover tooltips.
- **Adds Warhammer-3-style live faction unit cap counters** (`Лимит отряда во фракции: X / Y` or `X (+Q в очереди) / Y`, colour-coded green/yellow/red) computed live across all `415` capped units from base caps (accounting for Earl's `-100` AI trick), owned buildings, researched technologies, region wonders/habitats (Constantinople, Frankfurt, elephant/camel habitats, Jerusalem), faction traits (France bannerets, Crusader/Teutonic unlimited orders), active armies, and recruitment queues — without touching any building tooltips.

---

## Pack 4 (Optional Quality-Over-Spam Balance Mod): `!mk1212_rbo_quality_balance.pack`

- **Human-only elite upkeep scaling (`campaign_difficulty_handicap_effects`, `human = 1`, zero AI penalty)**:
  - Nobles (`+20%`), Imperial & Royal Guard (`+30%`), Military Orders (`+20%`), Elephants (`+15%`), Bannerets (`+10%`), Artillery (`+10%`) — proportional to Earl RBO base upkeep ratios.
- **Human-only foreign campaign upkeep (`+20%` land upkeep on foreign territory)**.
- **Elephant habitat rebalance (`earl_elephant_habitat`)**: cap `+20 → +5` (auto-synced with `!mk1212_visible_unit_caps_ui.pack`), recruitment cost `-80% → -60%`, upkeep `-40% → -15%`.
- **Human-only mid/late-game Imperium tax brake (`4..7`: `-5% / -10% / -15% / -20%`)** — offsets `Cogs & Caravans` gold inflow without touching AI.
- **Population class rebalance (human-only)**: `manpower_pct` tuned to `nobles 0.20 / burghers 0.20 / peasants 0.30 / tribesmen 0.35` (live on existing saves), plus 75+ over-urbanized non-European regions rebalanced (`Burgher/Peasant` `2.4×–3.6× → ~1.1×`, Europe untouched, total population conserved).
- **100% Russian localization** (including fixing Earl's elephant `.loc` typo & missing `%`).

---

## Installation & Load Order

1. Copy the desired `.pack` files from `dist/` into `Total War Attila/data/`.
2. Place `!mk1212_visible_unit_caps_ui.pack` and `!mk1212_rbo_quality_balance.pack` **above** `mk1212_rus_earl_submod.pack` (right below `@@@@@@rbo_x64_ee.pack`).
3. Place `!rbo_balance_bugfix_patch.pack` and `!mk1212_base_bugfix_patch.pack` **above** `earl_ai_enhancement.pack`, `realistic_battle_overhaul_ultimate_1212_integrated.pack`, `2x-fast-research_1212AD.pack`, and `1-1212scripts.pack`:
   ```
   mod "@@@@@@rbo_x64_ee.pack";
   mod "!mk1212_visible_unit_caps_ui.pack";
   mod "!mk1212_rbo_quality_balance.pack";
   mod "mk1212_rus_earl_submod.pack";
   ...
   mod "!rbo_balance_bugfix_patch.pack";
   mod "!mk1212_base_bugfix_patch.pack";
   ```

## Build & Verify

```bash
python build_mk1212_bugfix_patch.py
python build_visible_caps_ui.py
python build_quality_balance.py
python test_bugfix_patch.py
python test_visible_caps_ui.py
python test_quality_balance.py
```
