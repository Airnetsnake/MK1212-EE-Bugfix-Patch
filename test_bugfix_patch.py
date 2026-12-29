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
    OUT_PACK,
    PACK_DATA,
    FRAG_PREF,
    ELEPHANT_FIXES,
    MISSED_COMP_UNITS_FIXES,
    MISSING_UNIT_SET_LINKS,
    BARRACKS_TO_LIMIT,
    ZAFFONES_FIX,
    _parse_db_header,
    _read_u16_str,
    _read_opt_str,
)


class MK1212BugfixPatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.path.isfile(OUT_PACK), f"Missing built pack: {OUT_PACK}"
        cls.pack = read_pfh4(OUT_PACK)
        cls.data = read_pfh4(PACK_DATA)

    def test_01_expected_entries_count(self):
        self.assertEqual(len(self.pack), 14)

    def test_02_elephants_and_missed_units_all_17(self):
        raw = self.pack[f"db\\main_units_tables\\{FRAG_PREF}main_units"]
        rows = list(scan_db_table(raw, "main_units"))
        self.assertEqual(len(rows), len(ELEPHANT_FIXES) + len(MISSED_COMP_UNITS_FIXES))
        got = {cols[17]: (cols[8], cols[18], cols[6]) for cols, _ in rows}
        for u, expected in ELEPHANT_FIXES.items():
            self.assertEqual(got[u], expected, f"Mismatch on elephant {u}")
        # Verify matchlock keeps +28% premium and hathnal cannon elephant matches war_elephants scale
        self.assertGreater(got["mk_ghu_t3_war_elephants_matchlock"][0], got["mk_ghu_t3_indian_elephants"][0])
        self.assertEqual(got["mk_ghu_t3_hathnal_cannon_elephants"], (4774, 2832, 18))
        # Verify all 8 missed MK1212 units have RBO squad sizes & Khwarazm T3 Tirkash Band matches Ilkhanate
        self.assertEqual(got["mk_khw_t3_tirkash_band"], (1007, 302, 60))
        for u, (_, _, exp_men) in MISSED_COMP_UNITS_FIXES.items():
            self.assertEqual(got[u][2], exp_men, f"Wrong squad size on {u}")

    def test_02b_missing_elephant_and_camel_unit_sets(self):
        raw = self.pack[f"db\\unit_set_to_unit_junctions_tables\\{FRAG_PREF}unit_sets"]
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
        raw = self.pack["db\\building_effects_junction_tables\\building_effects_junction"]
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
        raw = self.pack[f"db\\building_levels_tables\\{FRAG_PREF}building_levels"]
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
        raw = self.pack[f"db\\unit_variants_tables\\{FRAG_PREF}unit_variants"]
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
        raw = self.pack[f"db\\season_province_effect_bundles_tables\\{FRAG_PREF}speb"]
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

    def test_07_ghurid_t2_elephants_tech(self):
        raw = self.pack["db\\unit_required_technology_junctions_tables\\unit_required_technology_junctions"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual(ver, 0)
        techs = []
        for _ in range(cnt):
            u, pos = _read_u16_str(raw, pos)
            t, pos = _read_u16_str(raw, pos)
            if u == "mk_ghu_t2_indian_elephants":
                techs.append(t)
        self.assertEqual(pos, len(raw))
        self.assertEqual(techs, ["mk_east_military_furusiyya_manuals"])

    def test_08_effects_tej_bundles_and_valid_icons(self):
        # effects_tables
        raw_e = self.pack[f"db\\effects_tables\\{FRAG_PREF}effects"]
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
        raw_t = self.pack[f"db\\technology_effects_junction_tables\\{FRAG_PREF}tej"]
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
        raw_b = self.pack[f"db\\effect_bundles_tables\\{FRAG_PREF}eb"]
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
        raw_j = self.pack[f"db\\effect_bundles_to_effects_junctions_tables\\{FRAG_PREF}ebtej"]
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
        tim = self.pack["campaigns\\main_attila\\timurids\\timurid_invasion.lua"].decode("utf-8")
        pre = self.pack["campaigns\\main_attila\\pretender_crash_stopgap.lua"].decode("utf-8")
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
        loc = parse_loc_dict(self.pack["text\\db\\mk1212_ee_bugfix_patch.loc"])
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
