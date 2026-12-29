#!/usr/bin/env python3
"""
Build !mk1212_visible_unit_caps_ui.pack — Optional UI Mini-Mod for
Total War: ATTILA EE + Medieval Kingdoms 1212 AD + RBO_x64.

Fixes two UI blind spots in recruitment tooltips without touching building panels:
  1. Preserves ALL native ATTILA recruitment tooltip lines (cap-reached, tech-lock,
     building-lock, insufficient-funds warnings) that MK1212's population UI script
     previously discarded via `local oldToolTip = splitstr[1]`.
  2. Displays live Warhammer-3-style faction unit cap counters
     ("Лимит отряда во фракции: X / Y" or "X (+Q в очереди) / Y") on hover over any
     capped unit card, calculated live from:
       - Effective base cap from main_units (accounting for Earl's -100 AI trick)
       - Active faction building cap bonuses across owned settlements
       - Active faction researched technology cap bonuses
       - Active region wonder / habitat bonuses (Constantinople, Frankfurt,
         elephant/camel habitats, Jerusalem)
       - Active faction trait bonuses (France bannerets, Crusader/Teutonic orders)
       - Active field army units + units currently queued in recruitment

Place !mk1212_visible_unit_caps_ui.pack ABOVE mk1212_rus_earl_submod.pack in the
load order (right below @@@@@@rbo_x64_ee.pack).
"""
import os
import struct
import sys
from collections import defaultdict

sys.path.insert(0, r"C:\Antigravity\Projects\RBO_x64\tools")
sys.path.insert(0, r"C:\Antigravity\Projects\MK1212-Crowns-Gods-Cogs-RU")
from build_trilogy_ru import read_pfh4, write_pfh4
from rbo_overlay_extras import scan_db_table

WS = r"C:\Program Files (x86)\Steam\steamapps\workshop\content\325610"
PACK_COMP = os.path.join(WS, "1429109380", "1212compbuild_v2.pack")
PACK_EARL = os.path.join(WS, "3847898039", "realistic_battle_overhaul_ultimate_1212_integrated.pack")
PACK_EARL_RU = os.path.join(WS, "3681696442", "mk1212_rus_earl_submod.pack")

HERE = os.path.dirname(os.path.abspath(__file__))
PACK_RBO_FIX = os.path.join(HERE, "dist", "!rbo_balance_bugfix_patch.pack")
OUT_PACK = os.path.join(HERE, "dist", "!mk1212_visible_unit_caps_ui.pack")

LUA_PATH = "campaigns\\main_attila\\mechanics\\population\\mechanics_population_ui.lua"


def _read_u16(raw, pos):
    n = struct.unpack_from("<H", raw, pos)[0]
    return raw[pos + 2 : pos + 2 + n].decode("utf-8"), pos + 2 + n


def _read_opt(raw, pos):
    if raw[pos] == 0:
        return None, pos + 1
    return _read_u16(raw, pos + 1)


def _db_hdr(raw):
    off = 78
    if raw[off : off + 4] == b"\xfc\xfd\xfe\xff":
        off += 8
    off += 1
    cnt = struct.unpack_from("<I", raw, off)[0]
    return cnt, off + 4


def _lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def collect_cap_metadata(comp, earl, rbo_fix):
    """Extract exact merged unit-cap tables from MK1212 + Earl RBO + RBO Bugfix Patch."""
    # 1. Effect -> unit_set mapping for bonus_value_id == 'unit_cap'
    effect_to_set = {}
    for pk in (comp, earl):
        for k, v in sorted(pk.items()):
            if k.startswith("db\\effect_bonus_value_ids_unit_sets_tables\\"):
                cnt, pos = _db_hdr(v)
                for _ in range(cnt):
                    bv, pos = _read_u16(v, pos)
                    ef, pos = _read_u16(v, pos)
                    us, pos = _read_u16(v, pos)
                    if bv == "unit_cap":
                        effect_to_set[ef] = us

    # 2. Unit -> unit_sets (merged comp -> earl -> rbo_fix)
    unit_to_sets = defaultdict(set)
    for pk in (comp, earl, rbo_fix):
        for k, v in sorted(pk.items()):
            if k.startswith("db\\unit_set_to_unit_junctions_tables\\"):
                cnt, pos = _db_hdr(v)
                for _ in range(cnt):
                    excl = v[pos]; pos += 1
                    _, pos = _read_opt(v, pos)
                    _, pos = _read_opt(v, pos)
                    _, pos = _read_opt(v, pos)
                    unit, pos = _read_opt(v, pos)
                    uset, pos = _read_u16(v, pos)
                    if unit and excl == 0:
                        unit_to_sets[unit].add(uset)

    # 3. Effective base campaign_cap per unit (merged comp -> earl -> rbo_fix)
    # Note: In Attila VFS, '@' sorts BEFORE alphanumeric letters, so inside a pack
    # tables sorted descending by filename? Wait: ATTILA loads tables alphabetically
    # and higher-priority (earlier alphabetical) rows win on PK collisions!
    # Therefore iterate in reverse alphabetical within a pack, and packs from lowest
    # priority (comp) to highest priority (rbo_fix).
    raw_caps = {}
    for pk in (comp, earl, rbo_fix):
        mu_keys = sorted(
            [k for k in pk if k.startswith("db\\main_units_tables\\")],
            reverse=True,
        )
        for k in mu_keys:
            for cols, _ in scan_db_table(pk[k], "main_units"):
                raw_caps[cols[17]] = cols[1]

    cap_base = {}
    active_cap_sets = set(effect_to_set.values()) - {"earl_unit_set_for_ai_recruitment_cap"}
    unit_cap_sets = {}
    for unit, rc in sorted(raw_caps.items()):
        if rc <= 0:
            continue
        sets = unit_to_sets.get(unit, set())
        if "earl_unit_set_for_ai_recruitment_cap" in sets:
            eff_base = rc - 100
        else:
            eff_base = rc
        if eff_base < 0:
            eff_base = 0
        cap_base[unit] = eff_base
        rel = sorted(sets & active_cap_sets)
        if rel:
            unit_cap_sets[unit] = rel

    # 4. Building -> {unit_set: delta}
    # Merge comp -> earl (PK = (building, effect, scope), highest priority table wins)
    bld_eff = {}
    for pk in (comp, earl):
        bkeys = sorted(
            [k for k in pk if k.startswith("db\\building_effects_junction_tables\\")],
            reverse=True,
        )
        for k in bkeys:
            v = pk[k]
            cnt, pos = _db_hdr(v)
            for _ in range(cnt):
                bld, pos = _read_u16(v, pos)
                ef, pos = _read_u16(v, pos)
                sc, pos = _read_u16(v, pos)
                val = struct.unpack_from("<f", v, pos)[0]; pos += 4
                pos += 8
                if ef in effect_to_set and effect_to_set[ef] in active_cap_sets:
                    bld_eff[(bld, ef, sc)] = int(round(val))

    bld_bonuses = defaultdict(lambda: defaultdict(int))
    for (bld, ef, _sc), val in bld_eff.items():
        if val != 0:
            bld_bonuses[bld][effect_to_set[ef]] += val

    # 5. Technology -> {unit_set: delta}
    tech_eff = {}
    for pk in (comp, earl):
        tkeys = sorted(
            [k for k in pk if k.startswith("db\\technology_effects_junction_tables\\")],
            reverse=True,
        )
        for k in tkeys:
            v = pk[k]
            cnt, pos = _db_hdr(v)
            for _ in range(cnt):
                tech, pos = _read_u16(v, pos)
                ef, pos = _read_u16(v, pos)
                sc, pos = _read_u16(v, pos)
                val = struct.unpack_from("<f", v, pos)[0]; pos += 4
                if ef in effect_to_set and effect_to_set[ef] in active_cap_sets:
                    tech_eff[(tech, ef, sc)] = int(round(val))

    tech_bonuses = defaultdict(lambda: defaultdict(int))
    for (tech, ef, _sc), val in tech_eff.items():
        if val != 0:
            tech_bonuses[tech][effect_to_set[ef]] += val

    # 6. Effect bundles -> {unit_set: delta}
    bundle_eff = {}
    for pk in (comp, earl):
        ebkeys = sorted(
            [k for k in pk if k.startswith("db\\effect_bundles_to_effects_junctions_tables\\")],
            reverse=True,
        )
        for k in ebkeys:
            v = pk[k]
            cnt, pos = _db_hdr(v)
            for _ in range(cnt):
                bun, pos = _read_u16(v, pos)
                ef, pos = _read_u16(v, pos)
                sc, pos = _read_u16(v, pos)
                val = struct.unpack_from("<f", v, pos)[0]; pos += 4
                _, pos = _read_opt(v, pos)
                if ef in effect_to_set and effect_to_set[ef] in active_cap_sets:
                    bundle_eff[(bun, ef, sc)] = int(round(val))

    bundle_bonuses = defaultdict(lambda: defaultdict(int))
    for (bun, ef, _sc), val in bundle_eff.items():
        if val != 0:
            bundle_bonuses[bun][effect_to_set[ef]] += val

    # 7. Region wonders / habitats -> {unit_set: delta}
    region_to_bundle = {
        "att_reg_thracia_constantinopolis": "att_wonder_constantinople",
        "att_reg_germania_uburzis": "earl_wonder_frankfurt",
        "att_reg_makran_phra": "earl_elephant_habitat",
        "att_reg_makran_pura": "earl_elephant_habitat",
        "att_reg_aethiopia_aksum": "earl_elephant_habitat",
        "att_reg_aethiopia_pachoras": "earl_camel_habitat",
        "att_reg_phazania_dimmidi5": "earl_camel_habitat",
        "att_reg_arabia_magna_dumatha8": "earl_camel_habitat",
        "att_reg_arabia_felix_zafar": "earl_camel_habitat",
        "att_reg_phazania_cydamus1": "earl_camel_habitat",
        "att_reg_phazania_garama": "earl_camel_habitat",
        "att_reg_libya_augila": "earl_camel_habitat",
        "att_reg_spahan_issatis": "earl_camel_habitat",
        "att_reg_palaestinea_aelia_capitolina": "earl_order_settlement_jerusalem",
    }
    region_bonuses = {}
    for reg, bun in sorted(region_to_bundle.items()):
        if bun in bundle_bonuses:
            region_bonuses[reg] = dict(bundle_bonuses[bun])

    # 8. Faction traits -> {unit_set: delta}
    faction_to_bundle = {
        "mk_fact_france": "mk_faction_trait_france",
        "mk2_fact_france": "mk_faction_trait_france",
        "mk_fact_teutonicorder": "mk_faction_trait_teuton",
        "mk2_fact_teutonic": "mk_faction_trait_teuton",
        "mk_fact_latinempire": "mk_faction_trait_latinempire",
        "mk_fact_jerusalem": "mk_faction_trait_jerusalem",
        "mk2_fact_cyprus": "mk_faction_trait_jerusalem",
        "mk2_fact_hospitaller": "mk_faction_trait_jerusalem",
        "mk_fact_antioch": "mk_faction_trait_antioch",
    }
    faction_bonuses = {}
    for fac, bun in sorted(faction_to_bundle.items()):
        if bun in bundle_bonuses:
            faction_bonuses[fac] = dict(bundle_bonuses[bun])

    return {
        "cap_base": cap_base,
        "unit_cap_sets": unit_cap_sets,
        "bld_bonuses": {k: dict(v) for k, v in sorted(bld_bonuses.items())},
        "tech_bonuses": {k: dict(v) for k, v in sorted(tech_bonuses.items())},
        "region_bonuses": region_bonuses,
        "faction_bonuses": faction_bonuses,
    }


def _emit_lua_table_int(name, mapping):
    lines = [f"local {name} = {{"]
    for k, v in sorted(mapping.items()):
        lines.append(f"\t[{_lua_str(k)}] = {int(v)},")
    lines.append("};")
    return "\n".join(lines)


def _emit_lua_table_list(name, mapping):
    lines = [f"local {name} = {{"]
    for k, vals in sorted(mapping.items()):
        inner = ", ".join(_lua_str(x) for x in vals)
        lines.append(f"\t[{_lua_str(k)}] = {{{inner}}},")
    lines.append("};")
    return "\n".join(lines)


def _emit_lua_table_nested(name, mapping):
    lines = [f"local {name} = {{"]
    for k, sub in sorted(mapping.items()):
        inner = ", ".join(f"[{_lua_str(sk)}] = {int(sv)}" for sk, sv in sorted(sub.items()))
        lines.append(f"\t[{_lua_str(k)}] = {{{inner}}},")
    lines.append("};")
    return "\n".join(lines)


def build_lua_helper_block(meta):
    parts = [
        "---------------------------------------------------------------------------------------------------------------------",
        "-- VISIBLE UNIT CAPS UI MINI-MOD (auto-generated from MK1212 + Earl RBO + RBO Bugfix Patch DB)",
        "---------------------------------------------------------------------------------------------------------------------",
        _emit_lua_table_int("RBO_CAP_BASE", meta["cap_base"]),
        _emit_lua_table_list("RBO_CAP_UNIT_SETS", meta["unit_cap_sets"]),
        _emit_lua_table_nested("RBO_CAP_BLD", meta["bld_bonuses"]),
        _emit_lua_table_nested("RBO_CAP_TECH", meta["tech_bonuses"]),
        _emit_lua_table_nested("RBO_CAP_REGION", meta["region_bonuses"]),
        _emit_lua_table_nested("RBO_CAP_FACTION", meta["faction_bonuses"]),
        """
local RBO_CAP_MARKERS = {
\t"\\n\\n[[rgba:255:70:70:255]]Лимит отряда",
\t"\\n\\n[[rgba:255:210:60:255]]Лимит отряда",
\t"\\n\\n[[rgba:110:230:110:255]]Лимит отряда",
\t"\\n\\n[[rgba:8:201:27:220]]Лимит отряда",
\t"\\n\\nДоступная численность ",
};

local function RBO_Strip_Custom_Recruit_Tooltip(raw_tt)
\tif not raw_tt or raw_tt == "" then
\t\treturn "";
\tend
\t-- CRITICAL: ATTILA's ui/common ui/tooltip splits on "||" into primary vs hidden expanded_text!
\t-- Convert any native "||" separator into newline so lock warnings, unit caps, and population stay visible.
\traw_tt = string.gsub(raw_tt, "||", "\\n");
\tlocal cut_pos = nil;
\tfor i = 1, #RBO_CAP_MARKERS do
\t\tlocal p = string.find(raw_tt, RBO_CAP_MARKERS[i], 1, true);
\t\tif p and (not cut_pos or p < cut_pos) then
\t\t\tcut_pos = p;
\t\tend
\tend
\tif subRecruitableUnit and subRecruitableUnit ~= "" then
\t\tlocal sp = string.find(raw_tt, "\\n\\n"..subRecruitableUnit, 1, true);
\t\tif sp and (not cut_pos or sp < cut_pos) then
\t\t\tcut_pos = sp;
\t\tend
\tend
\tif cut_pos then
\t\traw_tt = string.sub(raw_tt, 1, cut_pos - 1);
\tend
\t-- Remove duplicated native left-click hint line if present so subRecruitableUnit stays cleanly at the bottom
\traw_tt = string.gsub(raw_tt, "\\n\\nЛКМ %- нанять этот отряд; ПКМ %- узнать больше$", "");
\traw_tt = string.gsub(raw_tt, "\\nЛКМ %- нанять этот отряд; ПКМ %- узнать больше$", "");
\traw_tt = string.gsub(raw_tt, "\\n+$", "");
\treturn raw_tt;
end

local function RBO_Sum_Set_Map(set_map, active_sets)
\tif not set_map then return 0; end
\tlocal acc = 0;
\tfor i = 1, #active_sets do
\t\tlocal v = set_map[active_sets[i]];
\t\tif v then acc = acc + v; end
\tend
\treturn acc;
end

local function RBO_Compute_Unit_Cap_Line_Inner(unit_key, faction)
\tlocal base_cap = RBO_CAP_BASE[unit_key];
\tif not base_cap or not faction or faction:is_null_interface() then
\t\treturn nil;
\tend

\tlocal cap = base_cap;
\tlocal sets = RBO_CAP_UNIT_SETS[unit_key];
\tif sets then
\t\t-- 1. Faction trait bonuses
\t\tcap = cap + RBO_Sum_Set_Map(RBO_CAP_FACTION[faction:name()], sets);
\t\t-- 2. Researched technology bonuses
\t\tfor tech_key, set_map in pairs(RBO_CAP_TECH) do
\t\t\tlocal delta = RBO_Sum_Set_Map(set_map, sets);
\t\t\tif delta ~= 0 and faction:has_technology(tech_key) then
\t\t\t\tcap = cap + delta;
\t\t\tend
\t\tend
\t\t-- 3. Owned region wonders/habitats + settlement buildings
\t\tif not faction:is_horde() then
\t\t\tlocal regions = faction:region_list();
\t\t\tfor r = 0, regions:num_items() - 1 do
\t\t\t\tlocal region = regions:item_at(r);
\t\t\t\tlocal rname = region:name();
\t\t\t\tlocal reg_override = RBO_CAP_REGION_OVERRIDE and RBO_CAP_REGION_OVERRIDE[rname];
\t\t\t\tcap = cap + RBO_Sum_Set_Map(reg_override or RBO_CAP_REGION[rname], sets);
\t\t\t\tlocal slots = region:slot_list();
\t\t\t\tfor s = 0, slots:num_items() - 1 do
\t\t\t\t\tlocal slot = slots:item_at(s);
\t\t\t\t\tif slot:has_building() then
\t\t\t\t\t\tcap = cap + RBO_Sum_Set_Map(RBO_CAP_BLD[slot:building():name()], sets);
\t\t\t\t\tend
\t\t\t\tend
\t\t\tend
\t\tend
\tend

\tif cap >= 5000 then
\t\treturn "[[rgba:8:201:27:220]]Лимит отряда во фракции: без ограничений[[/rgba]]";
\tend

\t-- Count recruited units in active armies + queued units in recruitment
\tlocal current = 0;
\tlocal queued = 0;
\tlocal forces = faction:military_force_list();
\tfor f = 0, forces:num_items() - 1 do
\t\tlocal force = forces:item_at(f);
\t\tif force:has_general() then
\t\t\tlocal ulist = force:unit_list();
\t\t\tfor u = 0, ulist:num_items() - 1 do
\t\t\t\tif ulist:item_at(u):unit_key() == unit_key then
\t\t\t\t\tcurrent = current + 1;
\t\t\t\tend
\t\t\tend
\t\t\tif POPULATION_UNITS_IN_RECRUITMENT then
\t\t\t\tlocal qlist = POPULATION_UNITS_IN_RECRUITMENT[tostring(force:general_character():cqi())];
\t\t\t\tif qlist then
\t\t\t\t\tfor q = 1, #qlist do
\t\t\t\t\t\tif qlist[q] == unit_key then
\t\t\t\t\t\t\tqueued = queued + 1;
\t\t\t\t\t\tend
\t\t\t\t\tend
\t\t\t\tend
\t\t\tend
\t\t\t-- Safely check horde buildings if faction is a horde
\t\t\tif sets and faction:is_horde() then
\t\t\t\tpcall(function()
\t\t\t\t\tlocal hslots = force:slot_list();
\t\t\t\t\tfor s = 0, hslots:num_items() - 1 do
\t\t\t\t\t\tlocal slot = hslots:item_at(s);
\t\t\t\t\t\tif slot:has_building() then
\t\t\t\t\t\t\tcap = cap + RBO_Sum_Set_Map(RBO_CAP_BLD[slot:building():name()], sets);
\t\t\t\t\t\tend
\t\t\t\t\tend
\t\t\t\tend);
\t\t\tend
\t\tend
\tend

\tlocal total = current + queued;
\tlocal color = "[[rgba:110:230:110:255]]";
\tif total >= cap then
\t\tcolor = "[[rgba:255:70:70:255]]";
\telseif total > 0 and total >= cap - 1 then
\t\tcolor = "[[rgba:255:210:60:255]]";
\tend

\tif queued > 0 then
\t\treturn color.."Лимит отряда во фракции: "..tostring(current).." (+"..tostring(queued).." в очереди) / "..tostring(cap).."[[/rgba]]";
\telse
\t\treturn color.."Лимит отряда во фракции: "..tostring(current).." / "..tostring(cap).."[[/rgba]]";
\tend
end

local RBO_CAP_ERR_LOGGED = false;
local function RBO_Format_Unit_Cap_Line(unit_key, faction)
\tlocal ok, res = pcall(RBO_Compute_Unit_Cap_Line_Inner, unit_key, faction);
\tif ok then
\t\treturn res;
\tend
\tif not RBO_CAP_ERR_LOGGED and out then
\t\tRBO_CAP_ERR_LOGGED = true;
\t\tout("[RBO_CAP_UI ERROR] "..tostring(res));
\tend
\treturn nil;
end
""",
    ]
    return "\n".join(parts)


OLD_RECRUITABLE_BLOCK = """\telseif string.find(context.string, "_recruitable") then
\t\tlocal root = cm:ui_root();
\t\tlocal unit_name = string.gsub(context.string, "_recruitable", "");
\t\tlocal unit_population_table = POPULATION_UNITS_TO_POPULATION[unit_name];

\t\tif unit_population_table then
\t\t\tlocal unit_class = unit_population_table[2];
\t\t\tlocal unit_class_string = POPULATIONS_CLASSES_STRINGS[unit_class];

\t\t\tif unit_class_string then
\t\t\t\tlocal splitstr = SplitString(UIComponent(context.component):GetTooltipText(), "\\n");
\t\t\t\tlocal oldToolTip = splitstr[1];
\t\t\t\tlocal newToolTip = "";

\t\t\t\tif not LAST_CHARACTER_SELECTED:faction():is_horde() then
\t\t\t\t\tlocal region_name = LAST_CHARACTER_SELECTED:region():name();
\t\t\t\t\tnewToolTip = "Доступная численность "..unit_class_string.." в регионе "..REGIONS_NAMES_LOCALISATION[region_name]..": "..tostring(POPULATION_REGIONS_MANPOWER[region_name][unit_class]).."\\nТребуемое число людей: "..unit_population_table[1];

\t\t\t\t\tUIComponent(context.component):SetTooltipText(string.gsub(oldToolTip, "\\n\\n"..newToolTip, "").."\\n\\n"..newToolTip.."\\n\\n"..subRecruitableUnit);
\t\t\t\telse
\t\t\t\t\tUIComponent(context.component):SetTooltipText(oldToolTip.."\\n\\n"..subRecruitableUnit);
\t\t\t\tend
\t\t\tend\t
\t\tend"""

NEW_RECRUITABLE_BLOCK = """\telseif string.find(context.string, "_recruitable") then
\t\tlocal unit_name = string.gsub(context.string, "_recruitable", "");
\t\tlocal unit_population_table = POPULATION_UNITS_TO_POPULATION[unit_name];
\t\tlocal ok_fac, faction = pcall(function() return LAST_CHARACTER_SELECTED and LAST_CHARACTER_SELECTED:faction() or nil; end);
\t\tif not ok_fac then faction = nil; end
\t\tlocal cap_line = RBO_Format_Unit_Cap_Line(unit_name, faction);
\t\tlocal pop_line = nil;

\t\tif unit_population_table then
\t\t\tlocal unit_class = unit_population_table[2];
\t\t\tlocal unit_class_string = POPULATIONS_CLASSES_STRINGS[unit_class];

\t\t\tif unit_class_string and faction and not faction:is_horde() then
\t\t\t\tlocal ok_reg, region_name = pcall(function() return LAST_CHARACTER_SELECTED:region():name(); end);
\t\t\t\tif ok_reg and region_name and REGIONS_NAMES_LOCALISATION[region_name] and POPULATION_REGIONS_MANPOWER[region_name] then
\t\t\t\t\tpop_line = "Доступная численность "..unit_class_string.." в регионе "..REGIONS_NAMES_LOCALISATION[region_name]..": "..tostring(POPULATION_REGIONS_MANPOWER[region_name][unit_class]).."\\nТребуемое число людей: "..unit_population_table[1];
\t\t\t\tend
\t\t\tend
\t\tend

\t\tif cap_line or unit_population_table then
\t\t\tlocal uic = UIComponent(context.component);
\t\t\tlocal base_tt = RBO_Strip_Custom_Recruit_Tooltip(uic:GetTooltipText());
\t\t\tlocal out = base_tt;
\t\t\tif cap_line then
\t\t\t\tout = out.."\\n\\n"..cap_line;
\t\t\tend
\t\t\tif pop_line then
\t\t\t\tout = out.."\\n\\n"..pop_line;
\t\t\tend
\t\t\tif subRecruitableUnit and subRecruitableUnit ~= "" then
\t\t\t\tout = out.."\\n\\n"..subRecruitableUnit;
\t\t\tend
\t\t\tuic:SetTooltipText(out);
\t\tend"""


OLD_LCLICK_RECRUITABLE = """\t\t\t\ttable.insert(POPULATION_UNITS_IN_RECRUITMENT[tostring(LAST_CHARACTER_SELECTED:cqi())], unit_name);
\t\t\tend

\t\t\tUIComponent(context.component):SetDisabled(true);
\t\t\tcm:add_time_trigger("Unit_Cards", 0.0);
\t\tend"""

NEW_LCLICK_RECRUITABLE = """\t\t\t\ttable.insert(POPULATION_UNITS_IN_RECRUITMENT[tostring(LAST_CHARACTER_SELECTED:cqi())], unit_name);
\t\t\t\tUIComponent(context.component):SetDisabled(true);
\t\t\t\tcm:add_time_trigger("Unit_Cards", 0.0);
\t\t\tend
\t\tend"""

OLD_LANDUNIT_SPLIT = """\t\tlocal splitstr = SplitString(UIComponent(context.component):GetTooltipText(), "||");
\t\tlocal oldToolTip = splitstr[1];"""

NEW_LANDUNIT_SPLIT = """\t\tlocal raw_lu_tt = UIComponent(context.component):GetTooltipText() or "";
\t\tlocal splitstr = SplitString(raw_lu_tt, "||");
\t\tlocal oldToolTip = splitstr[1];
\t\tif not oldToolTip then
\t\t\tlocal nl_split = SplitString(raw_lu_tt, "\\n");
\t\t\toldToolTip = nl_split[1] or raw_lu_tt;
\t\tend"""


def build_visible_caps_lua(comp, earl, rbo_fix, earl_ru):
    meta = collect_cap_metadata(comp, earl, rbo_fix)
    src = earl_ru[LUA_PATH].decode("utf-8").replace("\r\n", "\n")
    if OLD_RECRUITABLE_BLOCK not in src:
        raise RuntimeError("Target _recruitable block not found in mk1212_rus_earl_submod.pack mechanics_population_ui.lua")
    if OLD_LCLICK_RECRUITABLE not in src:
        raise RuntimeError("Target LClickUp _recruitable block not found")
    if src.count(OLD_LANDUNIT_SPLIT) != 2:
        raise RuntimeError(f"Expected 2 LandUnit split blocks, found {src.count(OLD_LANDUNIT_SPLIT)}")

    helper = build_lua_helper_block(meta)
    anchor = "POPULATION_CURRENT_TOOLTIP_SELECTED = 0;"
    if anchor not in src:
        raise RuntimeError("Anchor not found in mechanics_population_ui.lua")

    patched = src.replace(anchor, anchor + "\n\n" + helper, 1)
    patched = patched.replace(OLD_RECRUITABLE_BLOCK, NEW_RECRUITABLE_BLOCK, 1)
    patched = patched.replace(OLD_LCLICK_RECRUITABLE, NEW_LCLICK_RECRUITABLE, 1)
    patched = patched.replace(OLD_LANDUNIT_SPLIT, NEW_LANDUNIT_SPLIT)
    return patched.encode("utf-8"), meta


def main():
    comp = read_pfh4(PACK_COMP)
    earl = read_pfh4(PACK_EARL)
    rbo_fix = read_pfh4(PACK_RBO_FIX)
    earl_ru = read_pfh4(PACK_EARL_RU)

    lua_bytes, meta = build_visible_caps_lua(comp, earl, rbo_fix, earl_ru)
    os.makedirs(os.path.dirname(OUT_PACK), exist_ok=True)
    write_pfh4(OUT_PACK, {LUA_PATH: lua_bytes})
    print(f"Wrote {OUT_PACK}: 1 entry, {os.path.getsize(OUT_PACK):,} bytes")
    print(
        f"  Capped units: {len(meta['cap_base'])} "
        f"(with unit_sets: {len(meta['unit_cap_sets'])}) | "
        f"bld bonuses: {len(meta['bld_bonuses'])} | "
        f"tech bonuses: {len(meta['tech_bonuses'])} | "
        f"region bonuses: {len(meta['region_bonuses'])} | "
        f"faction bonuses: {len(meta['faction_bonuses'])}"
    )


if __name__ == "__main__":
    main()
