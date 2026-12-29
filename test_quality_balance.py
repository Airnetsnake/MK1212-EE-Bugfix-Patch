#!/usr/bin/env python3
"""
Automated verification tests for !mk1212_rbo_quality_balance.pack.
Verifies:
  - Strict zero overlap across ALL 4 modular packs (!mk1212_base, !rbo_balance, !visible_unit_caps_ui, !rbo_quality_balance)
  - 100% human-only handicap enforcement (ZERO AI rows!)
  - Valid icons, exact DB binary schemas, and proportional upkeep values
  - Elephant habitat cap (+5), cost (-60%), upkeep (-15%) + RBO_CAP_REGION_OVERRIDE sync
  - Periphery starting population conservation (exact total preserved, Europe 100% untouched)
  - Russian localization preserved in mechanics_population_lists.lua and .loc
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, r"C:\Antigravity\Projects\RBO_x64\tools")
sys.path.insert(0, r"C:\Antigravity\Projects\MK1212-Crowns-Gods-Cogs-RU")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_trilogy_ru import read_pfh4
from build_overlay_pack import parse_loc_dict
from build_mk1212_bugfix_patch import (
    OUT_PACK_MK1212,
    OUT_PACK_RBO,
    PACK_DATA,
    _parse_db_header,
    _read_u16_str,
    _read_opt_str,
)
from build_visible_caps_ui import OUT_PACK as OUT_PACK_CAPS, PACK_EARL_RU
from build_quality_balance import OUT_PACK, FRAG_PREF, BALANCE_CONFIG, NEW_UPKEEP_EFFECTS


class QualityBalancePackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.path.isfile(OUT_PACK), f"Missing pack: {OUT_PACK}"
        cls.pack = read_pfh4(OUT_PACK)
        cls.mk_pack = read_pfh4(OUT_PACK_MK1212)
        cls.rbo_pack = read_pfh4(OUT_PACK_RBO)
        cls.caps_pack = read_pfh4(OUT_PACK_CAPS)
        cls.data = read_pfh4(PACK_DATA)
        cls.earl_ru = read_pfh4(PACK_EARL_RU)

    def test_01_entries_and_four_way_zero_overlap(self):
        self.assertEqual(len(self.pack), 8)
        for name, other in [
            ("mk1212_base", self.mk_pack),
            ("rbo_balance", self.rbo_pack),
            ("visible_caps_ui", self.caps_pack),
        ]:
            self.assertEqual(set(self.pack) & set(other), set(), f"Overlap with {name}")

    def test_02_handicap_strictly_human_only(self):
        raw = self.pack[f"db\\campaign_difficulty_handicap_effects_tables\\{FRAG_PREF}handicap"]
        ver, cnt, pos = _parse_db_header(raw)
        self.assertEqual(ver, 0)
        self.assertEqual(cnt, 7 * 8)
        diffs_seen = set()
        eff_vals = {}
        for _ in range(cnt):
            diff, hum = struct.unpack_from("<iB", raw, pos); pos += 5
            self.assertEqual(hum, 1, "AI (hum=0) must NEVER be penalized!")
            ef, pos = _read_u16_str(raw, pos)
            sc, pos = _read_u16_str(raw, pos)
            val = struct.unpack_from("<f", raw, pos)[0]; pos += 4
            opt, pos = _read_opt_str(raw, pos)
            self.assertEqual(sc, "faction_to_force_own")
            self.assertIsNone(opt)
            diffs_seen.add(diff)
            eff_vals[ef] = val
        self.assertEqual(pos, len(raw))
        self.assertEqual(diffs_seen, {-3, -2, -1, 0, 1, 2, 3})
        self.assertEqual(eff_vals["mk_effect_force_army_campaign_upkeep_cost_nobles"], BALANCE_CONFIG["upkeep_nobles_pct"])
        self.assertEqual(eff_vals["rbo_bal_effect_upkeep_imperial_guard"], BALANCE_CONFIG["upkeep_imperial_guard_pct"])
        self.assertEqual(eff_vals["rbo_bal_effect_upkeep_banneret"], BALANCE_CONFIG["upkeep_banneret_pct"])
        self.assertEqual(eff_vals["att_effect_force_army_campaign_upkeep_land_in_foreign_territory"], BALANCE_CONFIG["upkeep_foreign_land_pct"])

    def test_03_effects_unit_sets_bundles_and_icons(self):
        raw_e = self.pack[f"db\\effects_tables\\{FRAG_PREF}effects"]
        ver, cnt, pos = _parse_db_header(raw_e)
        self.assertEqual((ver, cnt), (1, len(NEW_UPKEEP_EFFECTS)))
        for _ in range(cnt):
            _, pos = _read_u16_str(raw_e, pos)
            ic1, pos = _read_opt_str(raw_e, pos)
            pos += 4
            ic2, pos = _read_opt_str(raw_e, pos)
            self.assertIn(f"ui\\campaign ui\\effect_bundles\\{ic1}", self.data)
            self.assertIn(f"ui\\campaign ui\\effect_bundles\\{ic2}", self.data)
        self.assertEqual(pos, len(raw_e))

        raw_u = self.pack[f"db\\effect_bonus_value_ids_unit_sets_tables\\{FRAG_PREF}ebvus"]
        ver, cnt, pos = _parse_db_header(raw_u)
        self.assertEqual((ver, cnt), (0, len(NEW_UPKEEP_EFFECTS)))
        for _ in range(cnt):
            bv, pos = _read_u16_str(raw_u, pos)
            _, pos = _read_u16_str(raw_u, pos)
            _, pos = _read_u16_str(raw_u, pos)
            self.assertEqual(bv, "upkeep_mod")
        self.assertEqual(pos, len(raw_u))

        raw_j = self.pack[f"db\\effect_bundles_to_effects_junctions_tables\\{FRAG_PREF}ebtej"]
        ver, cnt, pos = _parse_db_header(raw_j)
        self.assertEqual((ver, cnt), (2, 7))
        got = {}
        for _ in range(cnt):
            bun, pos = _read_u16_str(raw_j, pos)
            ef, pos = _read_u16_str(raw_j, pos)
            sc, pos = _read_u16_str(raw_j, pos)
            val = struct.unpack_from("<f", raw_j, pos)[0]; pos += 4
            _, pos = _read_opt_str(raw_j, pos)
            got[(bun, ef)] = (sc, val)
        self.assertEqual(pos, len(raw_j))
        self.assertEqual(got[("earl_elephant_habitat", "earl_effect_force_army_campaign_elephant_unit_cap")], ("province_to_faction_unseen", 5.0))
        self.assertEqual(got[("earl_elephant_habitat", "earl_effect_force_army_campaign_elephant_unit_cost")], ("region_to_force_own", -60.0))
        self.assertEqual(got[("earl_elephant_habitat", "earl_effect_force_army_campaign_elephant_unit_upkeep")], ("region_to_force_own", -15.0))
        for lvl, expected in BALANCE_CONFIG["imperium_tax_mod_pct"].items():
            self.assertEqual(got[(f"mk_rbo_bal_imperium_tax_{lvl}", "att_effect_economy_tax_mod")], ("faction_to_faction_own", expected))

    def test_04_population_economy_lua_and_cap_sync(self):
        # Must NOT touch mechanics_population.lua (owned by @@@@@@rbo_x64_ee.pack!)
        self.assertNotIn("campaigns\\main_attila\\mechanics\\population\\mechanics_population.lua", self.pack)
        lua = self.pack["campaigns\\main_attila\\mechanics\\population\\mechanics_population_economy.lua"].decode("utf-8")
        self.assertIn("nobles    = 0.20,", lua)
        self.assertIn("burghers  = 0.20,", lua)
        self.assertIn("peasants  = 0.30,", lua)
        self.assertIn("tribesmen = 0.35,", lua)
        self.assertIn('RBO_CAP_REGION_OVERRIDE["att_reg_makran_phra"] = {["earl_unit_set_elephant"] = 5};', lua)
        self.assertIn("RBO_Bal_Apply_Manpower_Shares(cm:is_new_game());", lua)
        self.assertIn("RBO_Bal_Sync_Human_Imperium_Tax(all_factions:item_at(i));", lua)
        self.assertIn("RBO_Bal_Sync_Human_Imperium_Tax(context:faction());", lua)
        self.assertIn("not faction:is_human()", lua)
        self.assertEqual(lua.count("{"), lua.count("}"))
        self.assertEqual(lua.count("("), lua.count(")"))

    def test_05_periphery_population_rebalance_and_russian_preserved(self):
        orig = self.earl_ru["campaigns\\main_attila\\mechanics\\population\\mechanics_population_lists.lua"].decode("utf-8")
        mod = self.pack["campaigns\\main_attila\\mechanics\\population\\mechanics_population_lists.lua"].decode("utf-8")
        # Russian strings intact
        self.assertIn('subRecruitableUnit = "ЛКМ - нанять этот отряд.";', mod)
        self.assertIn('"Горожане"', mod)
        self.assertIn('"Крайне высокая"', mod)

        def parse_pops(txt):
            m = re.search(r"POPULATION_REGIONS_STARTING_POPULATIONS\s*=\s*\{(.*?)\n\};", txt, re.S)
            return {r: [int(x.strip()) for x in v.split(",")] for r, v in re.findall(r"(att_reg_[a-z0-9_]+)\s*=\s*\{([^}]+)\}", m.group(1))}

        p_orig = parse_pops(orig)
        p_mod = parse_pops(mod)
        self.assertEqual(set(p_orig), set(p_mod))
        changed = 0
        for reg, o in p_orig.items():
            n = p_mod[reg]
            # Exact total population ALWAYS conserved
            self.assertEqual(sum(o), sum(n), f"Total pop changed in {reg}")
            if o[3] == 0:
                # Europe (tribesmen == 0) MUST remain 100% untouched!
                self.assertEqual(o, n, f"European region {reg} was unexpectedly modified!")
            elif o != n:
                changed += 1
        self.assertGreaterEqual(changed, 74)
        # Ghurids & Zagwe ratios ~1.0-1.15 instead of 2.4-3.6
        ghu = p_mod["att_reg_makran_phra"]
        zag = p_mod["att_reg_aethiopia_aksum"]
        self.assertLess(ghu[1] / ghu[2], 1.2)
        self.assertLess(zag[1] / zag[2], 1.2)

    def test_06_russian_loc_complete_and_typo_fixed(self):
        d = parse_loc_dict(self.pack["text\\db\\@@@rbo_quality_balance_ru.loc"])
        for ek, _, _, _, ru_desc in NEW_UPKEEP_EFFECTS:
            self.assertEqual(d[f"effects_description_{ek}"], ru_desc)
        for lvl in (4, 5, 6, 7):
            self.assertIn(f"effect_bundles_localised_title_mk_rbo_bal_imperium_tax_{lvl}", d)
            self.assertIn(f"effect_bundles_localised_description_mk_rbo_bal_imperium_tax_{lvl}", d)
        self.assertEqual(
            d["effects_description_earl_effect_force_army_campaign_elephant_unit_upkeep"],
            "Стоимость содержания слонов: %+n%",
        )

    def test_07_real_lua51_compile_all_lua_files(self):
        """Verify EVERY Lua file in quality balance & base bugfix packs compiles cleanly with Lua 5.1 luac -p."""
        luac = shutil.which("luac")
        self.assertIsNotNone(luac, "Expected Lua 5.1 luac on PATH")
        with tempfile.TemporaryDirectory() as td:
            for label, pk in [("quality_balance", self.pack), ("mk1212_base", self.mk_pack)]:
                for k, v in pk.items():
                    if k.endswith(".lua"):
                        fp = os.path.join(td, f"{label}_{os.path.basename(k)}")
                        with open(fp, "wb") as f:
                            f.write(v)
                        rc = subprocess.run([luac, "-p", fp], capture_output=True, text=True)
                        self.assertEqual(rc.returncode, 0, f"luac -p failed on {label}/{k}:\n{rc.stderr}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
