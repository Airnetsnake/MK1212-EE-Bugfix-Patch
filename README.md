# MK1212 AD — Singleplayer Bugfix Patch (ATTILA EE + RBO_x64)

Standalone, schema-verified singleplayer bugfix `.pack` (`!mk1212_ee_bugfix_patch.pack`) for **Total War: ATTILA Enhanced Edition** + **Medieval Kingdoms 1212 AD** + **RBO_x64**.

## Included Verified Singleplayer Fixes (15)

1. **All 9 missed/unscaled Elephants (`main_units` + `land_units`)**: Rescales all 8 Indian/Matchlock/Mercenary elephants to Earl's Zagwe/Makuria scale (`3464/1377`, `4232/1505`, `4648/1574`, Matchlock `5048/1670`, squad size `72`, restoring `cap=110` on Ghurid T2), rescales `mk_ghu_t3_hathnal_cannon_elephants` (`2774/832` → `4774/2832`), AND aligns `mk_ghu_t2_indian_elephants` & `mk_merc_ind_t1_indian_elephants` in `land_units` to Earl's exact RBO elephant baseline (`morale=36, hp=+33, medium armour, spacing=3.0, t2_tusk`).
2. **11 MK1212 units (8 regular + 3 garrison) missing from Earl `main_units`**: Restores RBO squad sizes on 7 Jerusalem T1 units (`mk_jer_t1_*`), 3 garrison units (`mk_gran_t2_heavy_andalusian_crossbowmen_garrison` `130→120`, `mk_abb/ayy_t3_bedouin_lancers_garrison` `80→60`), and fixes `mk_khw_t3_tirkash_band` (`80m 1111/333` → `60m 1007/302`).
3. **8 Tier-Progression Cost & Squad-Size Ladder Fixes (`main_units`)**: Ensures `T1 < T2 < T3` pricing (`mk_khw_t2_ghulaman` `1224/367 → 1770/531`, `earl_nor/swd/swi_t3_scouts` `706 → 890`, `mk_lor_t3_horsemen` `406/206 → 686/206`) and uniform RBO `120`-man crossbowman sizing (`mk_nap_t2_crossbowmen`, `mk_gen_t3_militia_crossbowmen`, `mk_por_t3_besteiro_do_conto`).
4. **5 missed Elephants & 10 missed Camels in `unit_set_to_unit_junctions` (23 links)**: Restores `mk_ghu_t2_indian_elephants` (+ `earl_unit_set_for_ai_recruitment_cap`), `mk_khw_t1..t3_indian_elephants`, and `mk_merc_ind_t1_indian_elephants` to `earl_unit_set_elephant` + `earl_unit_set_elephant_cheap` (and `missile_units_bows`), and adds 10 missed camel units (`earl_haf_t1..t3_armored_camel_cavalry`, `mk_aor_mag_t1_tuareg_camel_riders`, `mk_ghu/khw_t1..t3_camelry`) to `earl_unit_set_camel`.
5. **Unit Technology Requirements (`unit_required_technology_junctions`)**: Fixes Lithuania's unresearchable `mk_lit_t3_handgunners` (`mk_orth_military_provincial_military_administration` → `mk_barb_military_matchlock_design`), moves Ghurid T2 elephants (#19) & T2 `mk_ghu_t2_khasa_khali` from T3 to T2 `mk_east_military_furusiyya_manuals`, and removes erroneous T2 tech gates on 3 basic T1 Scandinavian `castle_1/city_walled_1` units (`mk_dan_t1_polearms`, `mk_nor_t1_bondir_crossbows`, `mk_nor_t1_polearms`).
6. **True `2.0×` Fast Research Tuning (`cheat_effect_bundles_to_effects_junctions`)**: Tunes `2x-fast-research_1212AD.pack` from `+175%` (`2.75×`) down to true `+100%` (`2.0×`) across all 62 factions without modifying the Workshop pack.
7. **MK1212 #1 & #36 — Stonecutter, Architects & Bricklayers construction discounts (`building_effects_junction`)**: Fixes `74` rows (`province_to_province_own` → `province_to_region_own`).
8. **MK1212 #2 — Form Persia completion message (`.loc`)**: Restores 3 missing Russian `.loc` keys.
9. **MK1212 #5 — HRE Reform V missing `+1` Public Order**.
10. **MK1212 #15 & #35 — Ghurid, Arab & African barracks limit (1 per settlement, 9 rows)**.
11. **MK1212 #16 — Swapped Foot Zaffones (High & Late) portraits**.
12. **MK1212 #17 — Seasonal effects mapped to all 186 MK1212AD `mk_prov_*` provinces (`2,232` rows)**.
13. **MK1212 #18 — Gun Foundry technology tooltip (`artillery_positive.png`, `unseen = 1.0`)**.
14. **MK1212 #21 — Passive Timurid invasion (`timurid_invasion.lua`, ATTILA-native guards)**.
15. **MK1212 #34 — Leaderless army integrity CTD + Pretender stopgap L82 (`pretender_crash_stopgap.lua`)**.

## Installation & Load Order

1. Copy `dist/!mk1212_ee_bugfix_patch.pack` into `Total War Attila/data/`.
2. Enable it in your ATTILA EE mod list **above** `earl_ai_enhancement.pack`, `realistic_battle_overhaul_ultimate_1212_integrated.pack`, and `1-1212scripts.pack` (and below `@@@@@@rbo_x64_ee.pack` and `!crowns_gods_cogs_rus.pack`).

## Build & Verify

```bash
python build_mk1212_bugfix_patch.py
python test_bugfix_patch.py
```
