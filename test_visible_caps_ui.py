#!/usr/bin/env python3
"""
Automated verification tests for !mk1212_visible_unit_caps_ui.pack.
Verifies:
  - Single-entry pack, strict zero overlap with !mk1212_base_bugfix_patch.pack and !rbo_balance_bugfix_patch.pack
  - Exact cap metadata extraction (Ghurid T1/T2 elephants, France bannerets, Crusader order unlimited, artillery techs, castles/estates)
  - Balanced Lua block/brace/string syntax + UTF-8 integrity + Russian UI strings preserved
  - Simulation of RBO_Strip_Custom_Recruit_Tooltip idempotence and native lock-warning preservation
"""
import os
import re
import sys
import unittest

sys.path.insert(0, r"C:\Antigravity\Projects\MK1212-Crowns-Gods-Cogs-RU")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_trilogy_ru import read_pfh4
from build_mk1212_bugfix_patch import OUT_PACK_MK1212, OUT_PACK_RBO
from build_visible_caps_ui import (
    OUT_PACK,
    LUA_PATH,
    PACK_COMP,
    PACK_EARL,
    PACK_RBO_FIX,
    collect_cap_metadata,
)


class VisibleUnitCapsUITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.path.isfile(OUT_PACK), f"Missing pack: {OUT_PACK}"
        cls.pack = read_pfh4(OUT_PACK)
        cls.lua = cls.pack[LUA_PATH].decode("utf-8")
        cls.mk_pack = read_pfh4(OUT_PACK_MK1212)
        cls.rbo_pack = read_pfh4(OUT_PACK_RBO)
        cls.meta = collect_cap_metadata(read_pfh4(PACK_COMP), read_pfh4(PACK_EARL), read_pfh4(PACK_RBO_FIX))

    def test_01_single_entry_and_zero_overlap(self):
        self.assertEqual(list(self.pack.keys()), [LUA_PATH])
        self.assertEqual(set(self.pack) & set(self.mk_pack), set())
        self.assertEqual(set(self.pack) & set(self.rbo_pack), set())

    def test_02_metadata_accuracy(self):
        # 411 Earl AI-cap units + 3 low-cap (1..100) + our fixed mk_ghu_t2_indian_elephants = 415+
        self.assertGreaterEqual(len(self.meta["cap_base"]), 415)
        # Ghurid T1 & T2 elephants both effective base cap = 10 and linked to earl_unit_set_elephant
        self.assertEqual(self.meta["cap_base"]["mk_ghu_t1_indian_elephants"], 10)
        self.assertEqual(self.meta["cap_base"]["mk_ghu_t2_indian_elephants"], 10)
        self.assertIn("earl_unit_set_elephant", self.meta["unit_cap_sets"]["mk_ghu_t1_indian_elephants"])
        self.assertIn("earl_unit_set_elephant", self.meta["unit_cap_sets"]["mk_ghu_t2_indian_elephants"])
        # Elephant habitat gives +20 per region in base Earl RBO
        self.assertEqual(self.meta["region_bonuses"]["att_reg_makran_phra"]["earl_unit_set_elephant"], 20)
        self.assertEqual(self.meta["region_bonuses"]["att_reg_makran_pura"]["earl_unit_set_elephant"], 20)
        self.assertEqual(self.meta["region_bonuses"]["att_reg_aethiopia_aksum"]["earl_unit_set_elephant"], 20)
        # France +3 bannerets, Crusader states unlimited military orders
        self.assertEqual(self.meta["faction_bonuses"]["mk_fact_france"]["earl_unit_set_banneret"], 3)
        self.assertEqual(self.meta["faction_bonuses"]["mk_fact_teutonicorder"]["mk_unit_set_military_order"], 9999)
        self.assertEqual(self.meta["region_bonuses"]["att_reg_palaestinea_aelia_capitolina"]["mk_unit_set_military_order"], 9999)
        # Artillery tech bonuses
        self.assertEqual(self.meta["tech_bonuses"]["mk_west_military_gun_foundry"]["earl_unit_set_artillery"], 2)
        self.assertEqual(self.meta["tech_bonuses"]["mk_west_military_artillery_corps"]["earl_unit_set_artillery"], 3)
        # No negative effective base caps
        self.assertTrue(all(v >= 0 for v in self.meta["cap_base"].values()))

    def test_03_lua_structure_and_russian_ui_preserved(self):
        # Old destructive splitstr[1] in _recruitable must be gone
        self.assertNotIn("local oldToolTip = splitstr[1];\n\t\t\t\tlocal newToolTip = \"\";", self.lua)
        # New helper functions and pcall guard present
        self.assertIn("local function RBO_Strip_Custom_Recruit_Tooltip(raw_tt)", self.lua)
        self.assertIn("local function RBO_Format_Unit_Cap_Line(unit_key, faction)", self.lua)
        self.assertIn("pcall(RBO_Compute_Unit_Cap_Line_Inner, unit_key, faction)", self.lua)
        # Russian population UI strings preserved intact
        self.assertIn("Население региона", self.lua)
        self.assertIn("Доступная численность ", self.lua)
        self.assertIn("Требуемое число людей: ", self.lua)
        self.assertIn("Лимит отряда во фракции: ", self.lua)
        # Balanced braces/parens in injected block
        self.assertEqual(self.lua.count("{"), self.lua.count("}"))
        self.assertEqual(self.lua.count("("), self.lua.count(")"))
        # No forbidden Warhammer-only Lua APIs!
        self.assertNotIn("is_armed_citizenry", self.lua)
        self.assertNotIn("cm:get_faction(", self.lua)
        self.assertNotIn("region:settlement():slot_list()", self.lua)
        self.assertIn("region:slot_list()", self.lua)
        # Must convert native ATTILA "||" into "\n" so cap & pop lines are NEVER hidden in expanded_text!
        self.assertIn('raw_tt = string.gsub(raw_tt, "||", "\\n");', self.lua)
        # LandUnit nil-tooltip guard present (both MouseOn and LClickUp)
        self.assertEqual(self.lua.count("local raw_lu_tt = UIComponent(context.component):GetTooltipText() or \"\";"), 2)
        # Clicking an unavailable unit must NOT call SetDisabled(true) outside active check
        self.assertNotIn("\t\t\tend\n\n\t\t\tUIComponent(context.component):SetDisabled(true);", self.lua)

    def test_04_tooltip_strip_idempotence_simulation(self):
        """Mirror RBO_Strip_Custom_Recruit_Tooltip logic in Python and verify 100% idempotence."""
        sub = "ЛКМ - нанять этот отряд."
        markers = [
            "\n\n[[rgba:255:70:70:255]]Лимит отряда",
            "\n\n[[rgba:255:210:60:255]]Лимит отряда",
            "\n\n[[rgba:110:230:110:255]]Лимит отряда",
            "\n\n[[rgba:8:201:27:220]]Лимит отряда",
            "\n\nДоступная численность ",
            "\n\n" + sub,
        ]

        def strip_custom(raw_tt):
            raw_tt = raw_tt.replace("||", "\n")
            cut = None
            for m in markers:
                idx = raw_tt.find(m)
                if idx != -1 and (cut is None or idx < cut):
                    cut = idx
            if cut is not None:
                raw_tt = raw_tt[:cut]
            raw_tt = re.sub(r"\n\nЛКМ - нанять этот отряд; ПКМ - узнать больше$", "", raw_tt)
            raw_tt = re.sub(r"\nЛКМ - нанять этот отряд; ПКМ - узнать больше$", "", raw_tt)
            return raw_tt.rstrip("\n")

        def render(raw_tt, cap_line, pop_line):
            base = strip_custom(raw_tt)
            out = base
            if cap_line:
                out += "\n\n" + cap_line
            if pop_line:
                out += "\n\n" + pop_line
            out += "\n\n" + sub
            return out

        native_locked = (
            "Индийские слоны (Ранние)||"
            "[[col:red]]Вы уже наняли максимально возможное число таких отрядов.[[/col]]\n"
            "ЛКМ - нанять этот отряд; ПКМ - узнать больше"
        )
        cap = "[[rgba:255:70:70:255]]Лимит отряда во фракции: 10 / 10[[/rgba]]"
        pop = "Доступная численность крестьян в регионе Зарандж: 656\nТребуемое число людей: 72"

        pass1 = render(native_locked, cap, pop)
        pass2 = render(pass1, cap, pop)
        pass3 = render(pass2, cap, pop)

        self.assertEqual(pass1, pass2)
        self.assertEqual(pass2, pass3)
        self.assertNotIn("||", pass1)
        self.assertIn("[[col:red]]Вы уже наняли максимально возможное число таких отрядов.[[/col]]", pass1)
        self.assertIn("Лимит отряда во фракции: 10 / 10", pass1)
        self.assertEqual(pass1.count("ЛКМ - нанять"), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
