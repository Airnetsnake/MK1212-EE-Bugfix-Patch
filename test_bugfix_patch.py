#!/usr/bin/env python3
"""
Automated Schema, Lua API, Asset & Regression Test Suite for !mk1212_ee_bugfix_patch.pack.
"""
import os
import re
import struct
import sys
import unittest

sys.path.insert(0, r"C:\Antigravity\Projects\RBO_x64\tools")
sys.path.insert(0, r"C:\Antigravity\Projects\MK1212-Crowns-Gods-Cogs-RU")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_trilogy_ru import read_pfh4
from build_overlay_pack import parse_loc_dict
from rbo_overlay_extras import scan_db_table
from build_mk1212_bugfix_patch import (
    GAME_DIR,
    OUT_PACK_MK1212,
    OUT_PACK_RBO,
    PACK_COMP,
    PACK_DATA,
    PACK_EARL,
    FRAG_PREF_MK,
    FRAG_PREF_RBO,
    ELEPHANT_FIXES,
    EARL_LADDER_FIXES,
    MISSED_COMP_UNITS_FIXES,
    ROYAL_BODYGUARD_RESTORE_WL,
    ROYAL_BODYGUARD_CLONE_CAPS,
    ROYAL_BODYGUARD_EXISTING_WL_CAPS,
    ROYAL_BODYGUARD_ALL_CAPS,
    NON_LEADER_BODYGUARD_RESTORE,
    MISSING_UNIT_SET_LINKS,
    BARRACKS_TO_LIMIT,
    ZAFFONES_FIX,
    _collect_earl_ai_cap_units,
    _parse_db_header,
    _read_u16_str,
    _read_opt_str,
)


class MK1212BugfixPatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.path.isfile(OUT_PACK_MK1212), f"Missing MK1212 pack: {OUT_PACK_MK1212}"
        assert os.path.isfile(OUT_PACK_RBO), f"Missing RBO pack: {OUT_PACK_RBO}"
        cls.mk_pack = read_pfh4(OUT_PACK_MK1212)
        cls.rbo_pack = read_pfh4(OUT_PACK_RBO)
        cls.data = read_pfh4(PACK_DATA)

    def test_01_expected_entries_and_zero_overlap(self):
        self.assertEqual(len(self.mk_pack), 12)
        self.assertEqual(len(self.rbo_pack), 4)
        self.assertEqual(set(self.mk_pack) & set(self.rbo_pack), set())

    def test_02_elephants_ladder_and_missed_units(self):
        raw = self.rbo_pack[f"db\\main_units_tables\\{FRAG_PREF_RBO}main_units"]
        rows = list(scan_db_table(raw, "main_units"))
        expected_n = (
            len(ELEPHANT_FIXES)
            + len(EARL_LADDER_FIXES)
            + len(MISSED_COMP_UNITS_FIXES)
            + len(ROYAL_BODYGUARD_ALL_CAPS)
            + len(NON_LEADER_BODYGUARD_RESTORE)
        )
        self.assertEqual(len(rows), expected_n)
        got = {cols[17]: (cols[8], cols[18], cols[6], cols[1], cols[22]) for cols, _ in rows}
        self.assertEqual(len(got), expected_n, "Duplicate unit primary keys in main_units override")
        for u, (rc, up, men, cap) in ELEPHANT_FIXES.items():
            self.assertEqual(got[u][:3], (rc, up, men), f"Mismatch on elephant {u}")
            if cap is not None:
                self.assertEqual(got[u][3], cap, f"Wrong cap on elephant {u}")
        self.assertEqual(got["mk_ghu_t2_indian_elephants"][3], 110)
        self.assertEqual(got["mk_ghu_t3_hathnal_cannon_elephants"][:3], (4774, 2832, 18))
        # Ladder & crossbow squad sizes
        self.assertEqual(got["mk_khw_t2_ghulaman"][:2], (1770, 531))
        self.assertEqual(got["mk_nap_t2_crossbowmen"][2], 120)
        self.assertEqual(got["mk_gen_t3_militia_crossbowmen"][2], 120)
        self.assertEqual(got["mk_por_t3_besteiro_do_conto"][2], 120)
        self.assertEqual(got["earl_nor_t3_scouts"][0], 890)
        self.assertEqual(got["mk_lor_t3_horsemen"][:2], (686, 206))
        # Missed regular + 3 garrison units
        self.assertEqual(got["mk_khw_t3_tirkash_band"][:3], (1007, 302, 60))
        self.assertEqual(got["mk_gran_t2_heavy_andalusian_crossbowmen_garrison"][2], 120)
        self.assertEqual(got["mk_abb_t3_bedouin_lancers_garrison"][2], 60)
        self.assertEqual(got["mk_ayy_t3_bedouin_lancers_garrison"][2], 60)

    def test_02c_royal_bodyguards_leader_only_and_cap_1(self):
        raw = self.rbo_pack[f"db\\main_units_tables\\{FRAG_PREF_RBO}main_units"]
        got = {cols[17]: cols for cols, _ in scan_db_table(raw, "main_units")}

        # 1. Exact counts & every royal/ruler bodyguard has world_leader_only=1 and campaign_cap=1
        self.assertEqual(len(ROYAL_BODYGUARD_RESTORE_WL), 26)
        self.assertEqual(len(ROYAL_BODYGUARD_CLONE_CAPS), 29)
        self.assertEqual(len(ROYAL_BODYGUARD_EXISTING_WL_CAPS), 42)
        self.assertEqual(len(ROYAL_BODYGUARD_ALL_CAPS), 97)
        for u in ROYAL_BODYGUARD_ALL_CAPS:
            self.assertIn(u, got, f"Missing royal bodyguard override: {u}")
            self.assertEqual(got[u][22], 1, f"Expected world_leader_only=1 on {u}")
            self.assertEqual(got[u][1], 1, f"Expected campaign_cap=1 on {u}")

        # 2. Portugal T1 ordinary general bodyguard restored to world_leader_only=0
        self.assertIn("mk_por_t1_general_bodyguards", got)
        self.assertEqual(got["mk_por_t1_general_bodyguards"][22], 0)
        self.assertEqual(got["mk_por_t1_general_bodyguards"][1], 0)

        # 3. Verify NONE of the cap=1 royal bodyguards is in Earl's -100 AI cap set
        earl = read_pfh4(PACK_EARL)
        ai_cap = _collect_earl_ai_cap_units(earl)
        self.assertEqual(ROYAL_BODYGUARD_ALL_CAPS & ai_cap, set())

        # 4. Verify ZERO shadowing by #1 @@@@@@rbo_x64_ee.pack if installed
        ee_path = os.path.join(GAME_DIR, "data", "@@@@@@rbo_x64_ee.pack")
        if os.path.isfile(ee_path):
            ee = read_pfh4(ee_path)
            ee_mu = {c[17] for c, _ in scan_db_table(ee["db\\main_units_tables\\main_units"], "main_units")}
            self.assertEqual((ROYAL_BODYGUARD_ALL_CAPS | NON_LEADER_BODYGUARD_RESTORE) & ee_mu, set())

        # 5. Live invariant across ALL mk_fact_* factions in commander_unit_permissions:
        #    no faction/tier may lose its last non-leader bodyguard, and Portugal T1 must be fixed!
        comp = read_pfh4(PACK_COMP)
        eff_mu = {c[17]: c for c, _ in scan_db_table(comp["db\\main_units_tables\\main_units"], "main_units")}
        eff_mu.update({c[17]: c for c, _ in scan_db_table(earl["db\\main_units_tables\\@@@@@@@@@@earl_cav_main_units"], "main_units")})
        post_mu = dict(eff_mu)
        post_mu.update(got)

        def tier_of(u):
            ul = u.lower()
            if "_t1_" in ul: return 1
            if "_t2_" in ul: return 2
            if "_t3_" in ul: return 3
            return 0

        fact_units = {}
        for p in (comp, earl):
            for k in sorted(p):
                if k.lower().startswith("db\\commander_unit_permissions_tables\\"):
                    r = p[k]
                    _, cnt, pos = _parse_db_header(r)
                    for _ in range(cnt):
                        _, pos = _read_opt_str(r, pos)
                        fact, pos = _read_opt_str(r, pos)
                        _, pos = _read_opt_str(r, pos)
                        u, pos = _read_u16_str(r, pos)
                        if fact and fact.startswith("mk_fact_"):
                            fact_units.setdefault(fact, set()).add(u)

        for fact, units in sorted(fact_units.items()):
            by_t = {}
            for u in units:
                if u in eff_mu:
                    by_t.setdefault(tier_of(u), []).append(u)
            for t, ul in sorted(by_t.items()):
                pre_ok = [u for u in ul if eff_mu[u][22] == 0]
                post_ok = [u for u in ul if post_mu[u][22] == 0]
                if pre_ok:
                    self.assertTrue(post_ok, f"{fact} T{t} lost its last non-leader bodyguard! units={ul}")
        # Confirm Portugal T1 now has an uncapped non-leader bodyguard
        por_t1_post = [u for u in fact_units["mk_fact_portugal"] if tier_of(u) == 1 and post_mu[u][22] == 0]
        self.assertEqual(por_t1_post, ["mk_por_t1_general_bodyguards"])

    def test_02a_elephants_land_units_aligned(self):
        raw = self.rbo_pack[f"db\\land_units_tables\\{FRAG_PREF_RBO}land_units"]
        rows = list(scan_db_table(raw, "land_units"))
        self.assertEqual(len(rows), 2)
        by_k = {c[11]: c for c, _ in rows}
        for k, exp_arm, exp_chg, exp_tusk in (
            ("mk_ghu_t2_indian_elephants", "mk_t2_medium", 44, "mk_t2_tusk"),
            ("mk_merc_ind_t1_indian_elephants", "mk_t1_medium", 40, "mk_t1_tusk"),
        ):
            c = by_k[k]
            self.assertEqual((c[2], c[5], c[14], c[15], c[21], c[22], c[50]), (exp_arm, exp_chg, 36, 33, 30, exp_tusk, 3.0))

    def test_02b_missing_elephant_and_camel_unit_sets(self):
        raw = self.rbo_pack[f"db\\unit_set_to_unit_junctions_tables\\{FRAG_PREF_RBO}unit_sets"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual((ver, cnt), (0, len(MISSING_UNIT_SET_LINKS)))
        got = []
        for _ in range(cnt):
            excl = raw[pos]; pos += 1
            self.assertEqual(excl, 0)
            c1, pos = _read_opt_str(raw, pos)
            c2, pos = _read_opt_str(raw, pos)
            c3, pos = _read_opt_str(raw, pos)
            unit, pos = _read_opt_str(raw, pos)
            uset, pos = _read_u16_str(raw, pos)
            self.assertIsNone(c1); self.assertIsNone(c2); self.assertIsNone(c3)
            got.append((unit, uset))
        self.assertEqual(pos, len(raw))
        self.assertEqual(got, MISSING_UNIT_SET_LINKS)

    def test_03_construction_discounts_scope(self):
        raw = self.mk_pack["db\\building_effects_junction_tables\\building_effects_junction"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual(ver, 3)
        old_scope_left = 0
        region_scope = 0
        for _ in range(cnt):
            _, pos = _read_u16_str(raw, pos)
            ef, pos = _read_u16_str(raw, pos)
            sc, pos = _read_u16_str(raw, pos)
            pos += 12
            if ef in {"att_effect_building_construction_cost_mod", "att_effect_building_construction_cost_mod_sanitation"}:
                if sc == "province_to_province_own":
                    old_scope_left += 1
                elif sc == "province_to_region_own":
                    region_scope += 1
        self.assertEqual(pos, len(raw))
        self.assertEqual(old_scope_left, 0)
        self.assertGreaterEqual(region_scope, 74)

    def test_04_barracks_limit_9_rows(self):
        raw = self.mk_pack[f"db\\building_levels_tables\\{FRAG_PREF_MK}building_levels"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual(ver, 11)
        self.assertEqual(cnt, 9)
        seen = set()
        for _ in range(cnt):
            lvl, pos = _read_u16_str(raw, pos)
            _, pos = _read_u16_str(raw, pos)
            pos += 49
            inst, pos = _read_opt_str(raw, pos)
            aud, pos = _read_u16_str(raw, pos)
            pos += 12
            self.assertEqual(inst, "att_military_infantry")
            self.assertEqual(aud, "military")
            seen.add(lvl)
        self.assertEqual(pos, len(raw))
        self.assertEqual(seen, BARRACKS_TO_LIMIT)

    def test_05_zaffones_portraits(self):
        raw = self.mk_pack[f"db\\unit_variants_tables\\{FRAG_PREF_MK}unit_variants"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual(ver, 4)
        self.assertEqual(cnt, 2)
        got = {}
        for _ in range(cnt):
            _, pos = _read_opt_str(raw, pos)
            _, pos = _read_u16_str(raw, pos)
            u, pos = _read_u16_str(raw, pos)
            _, pos = _read_u16_str(raw, pos)
            pos += 8
            card, pos = _read_u16_str(raw, pos)
            got[u] = card
        self.assertEqual(pos, len(raw))
        self.assertEqual(got, ZAFFONES_FIX)

    def test_06_seasonal_effects_186_provinces(self):
        raw = self.mk_pack[f"db\\season_province_effect_bundles_tables\\{FRAG_PREF_MK}speb"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual(ver, 1)
        self.assertEqual(cnt, 186 * 12)
        provs = {}
        for _ in range(cnt):
            fl = raw[pos]; pos += 1
            self.assertIn(fl, (0, 1))
            bun, pos = _read_u16_str(raw, pos)
            prov, pos = _read_u16_str(raw, pos)
            seas, pos = _read_u16_str(raw, pos)
            w, unk = struct.unpack_from("<II", raw, pos); pos += 8
            self.assertTrue(prov.startswith("mk_prov_"))
            self.assertTrue(bun.startswith("att_bundle_season_"))
            self.assertIn(seas, ("season_spring", "season_summer", "season_autumn", "season_winter"))
            self.assertGreater(w, 0)
            self.assertEqual(unk, 0)
            provs[prov] = provs.get(prov, 0) + 1
        self.assertEqual(pos, len(raw))
        self.assertEqual(len(provs), 186)
        self.assertTrue(all(v == 12 for v in provs.values()))

    def test_07_unit_tech_requirements(self):
        raw = self.mk_pack["db\\unit_required_technology_junctions_tables\\unit_required_technology_junctions"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual(ver, 0)
        by_u = {}
        for _ in range(cnt):
            u, pos = _read_u16_str(raw, pos)
            t, pos = _read_u16_str(raw, pos)
            by_u.setdefault(u, []).append(t)
        self.assertEqual(pos, len(raw))
        self.assertEqual(by_u["mk_ghu_t2_indian_elephants"], ["mk_east_military_furusiyya_manuals"])
        self.assertEqual(by_u["mk_ghu_t2_khasa_khali"], ["mk_east_military_furusiyya_manuals"])
        self.assertEqual(by_u["mk_lit_t3_handgunners"], ["mk_barb_military_matchlock_design"])
        for u in ("mk_dan_t1_polearms", "mk_nor_t1_bondir_crossbows", "mk_nor_t1_polearms"):
            self.assertNotIn("mk_west_military_lance_units", by_u.get(u, []))

    def test_07b_fast_research_tuned_to_2x(self):
        raw = self.rbo_pack["db\\effect_bundles_to_effects_junctions_tables\\cheat_effect_bundles_to_effects_junctions"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual((ver, cnt), (2, 62))
        for _ in range(cnt):
            _, pos = _read_u16_str(raw, pos)
            ef, pos = _read_u16_str(raw, pos)
            _, pos = _read_u16_str(raw, pos)
            val = struct.unpack_from("<f", raw, pos)[0]; pos += 4
            _, pos = _read_opt_str(raw, pos)
            self.assertEqual(ef, "att_effect_technology_research_points_mod")
            self.assertEqual(val, 100.0)
        self.assertEqual(pos, len(raw))

    def test_08_effects_tej_bundles_and_valid_icons(self):
        # effects_tables
        raw_e = self.mk_pack[f"db\\effects_tables\\{FRAG_PREF_MK}effects"]
        ver, cnt, pos = _parse_db_header(raw_e)
        self.assertEqual((ver, cnt), (1, 1))
        ek, pos = _read_u16_str(raw_e, pos)
        ic1, pos = _read_opt_str(raw_e, pos)
        pos += 4
        ic2, pos = _read_opt_str(raw_e, pos)
        self.assertEqual(pos, len(raw_e))
        self.assertEqual(ek, "mk_ee_dummy_gun_foundry_unlocks")
        self.assertEqual(ic1, "artillery_positive.png")
        self.assertEqual(ic2, "artillery_positive.png")
        self.assertIn(f"ui\\campaign ui\\effect_bundles\\{ic1}", self.data)

        # technology_effects_junction
        raw_t = self.mk_pack[f"db\\technology_effects_junction_tables\\{FRAG_PREF_MK}tej"]
        ver, cnt, pos = _parse_db_header(raw_t)
        self.assertEqual((ver, cnt), (0, 5))
        for _ in range(cnt):
            _, pos = _read_u16_str(raw_t, pos)
            ef, pos = _read_u16_str(raw_t, pos)
            sc, pos = _read_u16_str(raw_t, pos)
            val = struct.unpack_from("<f", raw_t, pos)[0]; pos += 4
            self.assertEqual(ef, "mk_ee_dummy_gun_foundry_unlocks")
            self.assertEqual(sc, "faction_to_faction_own_unseen")
            self.assertEqual(val, 1.0)
        self.assertEqual(pos, len(raw_t))

        # effect_bundles
        raw_b = self.mk_pack[f"db\\effect_bundles_tables\\{FRAG_PREF_MK}eb"]
        ver, cnt, pos = _parse_db_header(raw_b)
        self.assertEqual((ver, cnt), (1, 1))
        bk, pos = _read_u16_str(raw_b, pos)
        _, pos = _read_u16_str(raw_b, pos)
        _, pos = _read_u16_str(raw_b, pos)
        bic, pos = _read_u16_str(raw_b, pos)
        bt, pos = _read_u16_str(raw_b, pos)
        self.assertEqual(pos, len(raw_b))
        self.assertEqual((bk, bt), ("mk_ee_fix_leaderless_integrity", "force"))
        self.assertIn(f"ui\\campaign ui\\effect_bundles\\{bic}", self.data)

        # effect_bundles_to_effects_junctions
        raw_j = self.mk_pack[f"db\\effect_bundles_to_effects_junctions_tables\\{FRAG_PREF_MK}ebtej"]
        ver, cnt, pos = _parse_db_header(raw_j)
        self.assertEqual((ver, cnt), (2, 3))
        seen = []
        for _ in range(cnt):
            b, pos = _read_u16_str(raw_j, pos)
            ef, pos = _read_u16_str(raw_j, pos)
            sc, pos = _read_u16_str(raw_j, pos)
            v = struct.unpack_from("<f", raw_j, pos)[0]; pos += 4
            st, pos = _read_opt_str(raw_j, pos)
            seen.append((b, ef, sc, v, st))
        self.assertEqual(pos, len(raw_j))
        self.assertIn(("mk_effect_bundle_reform_5", "att_effect_public_order_events", "faction_to_province_own", 1.0, "start_turn_completed"), seen)

    def test_09_lua_attila_api_safety_no_warhammer_apis(self):
        tim = self.mk_pack["campaigns\\main_attila\\timurids\\timurid_invasion.lua"].decode("utf-8")
        pre = self.mk_pack["campaigns\\main_attila\\pretender_crash_stopgap.lua"].decode("utf-8")
        for name, code in (("timurid_invasion.lua", tim), ("pretender_crash_stopgap.lua", pre)):
            self.assertNotIn(":is_dead(", code, f"Warhammer-only is_dead() found in {name}")
            self.assertNotIn(":is_abandoned(", code, f"Warhammer-only is_abandoned() found in {name}")
        # Timurids specific checks
        self.assertIn('cm:add_time_trigger("timurid_war", 0.1);', tim)
        self.assertNotIn('--cm:add_time_trigger("timurid_war", 0.1);', tim)
        self.assertGreaterEqual(tim.count("not region:is_null_interface()"), 2)
        self.assertIn('~= "rebels"', tim)
        # Pretender + Leaderless specific checks
        self.assertNotIn("num_items() < 0", pre)
        self.assertIn("MK_EE_PROTECTED_FORCES", pre)
        self.assertIn("Protect_Leaderless_Armies_Stopgap(context:faction())", pre)
        self.assertIn("not force:is_null_interface()", pre)

    def test_10_russian_loc_keys(self):
        loc = parse_loc_dict(self.mk_pack["text\\db\\mk1212_ee_bugfix_patch.loc"])
        self.assertEqual(len(loc), 6)
        for k in (
            "message_event_text_text_mk_event_persian_empire_formed_title",
            "message_event_text_text_mk_event_persian_empire_formed_primary",
            "message_event_text_text_mk_event_persian_empire_formed_secondary",
            "effects_description_mk_ee_dummy_gun_foundry_unlocks",
            "effect_bundles_localised_title_mk_ee_fix_leaderless_integrity",
            "effect_bundles_localised_description_mk_ee_fix_leaderless_integrity",
        ):
            self.assertTrue(loc.get(k), f"Missing/empty loc key: {k}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
