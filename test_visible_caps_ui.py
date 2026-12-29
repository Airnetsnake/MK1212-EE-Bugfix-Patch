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
import shutil
import subprocess
import sys
import tempfile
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

    def test_05_real_lua51_compile_and_live_execution(self):
        """Compile generated mechanics_population_ui.lua with real Lua 5.1 luac -p and run live mock tests."""
        luac = shutil.which("luac")
        lua = shutil.which("lua")
        self.assertIsNotNone(luac, "Expected Lua 5.1 luac on PATH")
        self.assertIsNotNone(lua, "Expected Lua 5.1 lua on PATH")

        with tempfile.TemporaryDirectory() as td:
            ui_path = os.path.join(td, "mechanics_population_ui.lua")
            with open(ui_path, "wb") as f:
                f.write(self.pack[LUA_PATH])

            # 1. Exact Lua 5.1 bytecode compilation check
            rc = subprocess.run([luac, "-p", ui_path], capture_output=True, text=True)
            self.assertEqual(rc.returncode, 0, f"luac -p failed:\n{rc.stderr}")

            # 2. Live Lua 5.1 end-to-end execution test with mock ATTILA objects
            harness = os.path.join(td, "harness.lua")
            with open(harness, "w", encoding="utf-8") as f:
                f.write(
                    f"""
function SplitString(str, delim)
  local res = {{}}
  local pattern = string.format("([^%s]+)%s()", delim, delim)
  local pos = 1
  while true do
    local line, nextpos = str:match(pattern, pos)
    if not line then break end
    table.insert(res, line)
    pos = nextpos
  end
  return res
end

subRecruitableUnit = "ЛКМ - нанять этот отряд."
POPULATIONS_CLASSES_STRINGS = {{"знати", "горожан", "крестьян", "туземцев", "иноземцев"}}
REGIONS_NAMES_LOCALISATION = {{ att_reg_makran_phra = "Зарандж" }}
POPULATION_REGIONS_MANPOWER = {{ att_reg_makran_phra = {{100, 900, 1200, 300, 50}} }}
POPULATION_UNITS_TO_POPULATION = {{ mk_ghu_t1_indian_elephants = {{72, 3}} }}
POPULATION_UNITS_IN_RECRUITMENT = {{ ["42"] = {{"mk_ghu_t1_indian_elephants"}} }}
RBO_CAP_REGION_OVERRIDE = {{
  att_reg_makran_phra = {{ earl_unit_set_elephant = 5 }},
  att_reg_makran_pura = {{ earl_unit_set_elephant = 5 }},
}}

local function mk_list(items)
  return {{
    num_items = function() return #items end,
    item_at = function(_, i) return items[i + 1] end,
  }}
end

local mock_region1 = {{
  name = function() return "att_reg_makran_phra" end,
  slot_list = function() return mk_list({{}}) end,
}}
local mock_region2 = {{
  name = function() return "att_reg_makran_pura" end,
  slot_list = function() return mk_list({{}}) end,
}}
local mock_unit1 = {{ unit_key = function() return "mk_ghu_t1_indian_elephants" end }}
local mock_unit2 = {{ unit_key = function() return "mk_ghu_t1_indian_elephants" end }}
local mock_gen = {{ cqi = function() return 42 end }}
local mock_force = {{
  has_general = function() return true end,
  general_character = function() return mock_gen end,
  unit_list = function() return mk_list({{mock_unit1, mock_unit2}}) end,
}}
local mock_faction = {{
  is_null_interface = function() return false end,
  name = function() return "mk_fact_ghurids" end,
  is_horde = function() return false end,
  has_technology = function() return false end,
  region_list = function() return mk_list({{mock_region1, mock_region2}}) end,
  military_force_list = function() return mk_list({{mock_force}}) end,
}}
LAST_CHARACTER_SELECTED = {{
  faction = function() return mock_faction end,
  region = function() return mock_region1 end,
  cqi = function() return 42 end,
}}

local current_tt = "Индийские слоны (Ранние)||Невозможно нанять отряд\\nУ вас нет ресурсов, необходимых для найма этого отряда.\\nЛКМ - нанять этот отряд; ПКМ - узнать больше"
local disabled_called = false
local state = "inactive"
local mock_uic = {{
  GetTooltipText = function() return current_tt end,
  SetTooltipText = function(_, t) current_tt = t end,
  CurrentState = function() return state end,
  SetDisabled = function(_, v) disabled_called = v end,
  Find = function(_, name)
    return {{
      Visible = function() return false end,
      GetStateText = function() return "180" end,
    }}
  end,
}}
function UIComponent(x) return x end
cm = {{
  ui_root = function() return mock_uic end,
  add_time_trigger = function() end,
}}

dofile({ui_path!r})

-- Test 1: Hover over recruitable elephant card with native || lock warning (base 10 + 5 + 5 = 20, 2 active + 1 queued)
local ctx = {{ string = "mk_ghu_t1_indian_elephants_recruitable", component = mock_uic }}
OnComponentMouseOn_Population_UI(ctx)
local tt1 = current_tt
assert(not string.find(tt1, "||", 1, true), "|| must be eliminated: " .. tt1)
assert(string.find(tt1, "У вас нет ресурсов", 1, true), "Native warning lost: " .. tt1)
assert(string.find(tt1, "Лимит отряда во фракции: 2 (+1 в очереди) / 20", 1, true), "Wrong live cap: " .. tt1)
assert(string.find(tt1, "Доступная численность крестьян в регионе Зарандж: 1200", 1, true), "Pop line missing: " .. tt1)
assert(string.find(tt1, "Требуемое число людей: 72", 1, true), "Pop cost missing: " .. tt1)

-- Test 2: Hover a 2nd and 3rd time -> must be 100% idempotent
OnComponentMouseOn_Population_UI(ctx)
assert(current_tt == tt1, "Not idempotent on 2nd hover!")
OnComponentMouseOn_Population_UI(ctx)
assert(current_tt == tt1, "Not idempotent on 3rd hover!")

-- Test 3: Clicking unavailable (inactive) unit must NOT call SetDisabled(true)
OnComponentLClickUp_Population_UI(ctx)
assert(disabled_called == false, "SetDisabled was called on inactive unit!")

-- Test 4: LandUnit hover with stripped || tooltip must NOT throw nil concat error
current_tt = "Копейщики\\n\\nИспользуемое число людей: 180"
OnComponentMouseOn_Population_UI({{ string = "LandUnit 3", component = mock_uic }})
assert(string.find(current_tt, "Копейщики", 1, true), "LandUnit name lost")

print("LIVE_LUA51_PASS")
"""
                )
            run = subprocess.run([lua, harness], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, f"Live Lua 5.1 harness failed:\nSTDOUT:{run.stdout}\nSTDERR:{run.stderr}")
            self.assertIn("LIVE_LUA51_PASS", run.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
