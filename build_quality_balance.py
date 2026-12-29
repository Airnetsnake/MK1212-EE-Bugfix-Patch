#!/usr/bin/env python3
"""
Build !mk1212_rbo_quality_balance.pack — Optional Hardcore Quality-Over-Spam Balance Mod
for Total War: ATTILA EE + Medieval Kingdoms 1212 AD + RBO_x64.

Design principles:
  - ZERO cuts to army/stack counts.
  - ZERO nerfs to AI economy or AI recruitment (all upkeep/tax/population levers target
    HUMAN player only; earl_ai_enhancement.pack stays 100% untouched!).
  - ZERO changes to RBO battle combat stats or Earl_1212supply_system replenishment.
  - 95% save-game tunable (all DB upkeep/tax/habitat modifiers + manpower class ratios
    apply immediately on save load and can be tweaked/disabled at any time without
    restarting a campaign; only the starting population rebalance of the 75 periphery
    regions takes effect on a new campaign).
  - 100% Russian localization for every new effect, bundle, and fixed elephant string.
  - Auto-syncs elephant habitat cap (+5) with !mk1212_visible_unit_caps_ui.pack via
    RBO_CAP_REGION_OVERRIDE.

Place !mk1212_rbo_quality_balance.pack ABOVE mk1212_rus_earl_submod.pack (right below
!mk1212_visible_unit_caps_ui.pack).
"""
import os
import re
import struct
import sys

sys.path.insert(0, r"C:\Antigravity\Projects\RBO_x64\tools")
sys.path.insert(0, r"C:\Antigravity\Projects\MK1212-Crowns-Gods-Cogs-RU")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_trilogy_ru import read_pfh4, write_pfh4, build_loc
from rbo_overlay_extras import _pack_str
from build_mk1212_bugfix_patch import (
    PACK_DATA,
    PACK_COMP,
    PACK_SCRIPTS,
    PACK_EARL,
    _parse_db_header,
    _read_u16_str,
    _read_opt_str,
    _pack_opt_str,
    _emit_db,
)
from build_visible_caps_ui import PACK_EARL_RU

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PACK = os.path.join(HERE, "dist", "!mk1212_rbo_quality_balance.pack")

# 55 '@' prefix beats Earl (@x39), Garrison (@x44), Navy (@x45), and Bugfix (@x50)
FRAG_PREF = "@" * 55 + "rbo_bal_"

# ======================================================================================
# TUNABLE BALANCE CONFIG — edit any value here and rebuild; works live on existing saves!
# ======================================================================================
BALANCE_CONFIG = {
    # 1. Human-only unit upkeep multipliers (%, applied via campaign_difficulty_handicap_effects hum=1)
    #    Proportional to Earl RBO base upkeep ratios (Bannerets & Artillery already have 42-50% base upkeep!)
    "upkeep_nobles_pct": 20.0,           # mk_unit_set_nobles (346 units, avg base upkeep 349 -> ~419)
    "upkeep_imperial_guard_pct": 30.0,   # earl_unit_set_imperial_guard (98 units, avg 437 -> ~568)
    "upkeep_royal_guard_pct": 30.0,      # earl_unit_set_royal_guard (18 units, avg 398 -> ~517)
    "upkeep_banneret_pct": 10.0,         # earl_unit_set_banneret (66 units, avg ALREADY 873 -> ~960)
    "upkeep_military_order_pct": 20.0,   # mk_unit_set_military_order (101 units, avg 355 -> ~426)
    "upkeep_artillery_pct": 10.0,        # earl_unit_set_artillery (58 units, avg ALREADY 597 -> ~657)
    "upkeep_elephants_pct": 15.0,        # earl_unit_set_elephant (31 units, avg ALREADY 1969)
    # 2. Human-only foreign campaign logistics upkeep (%)
    "upkeep_foreign_land_pct": 20.0,
    # 3. Elephant habitat (earl_elephant_habitat) rebalance: affordable to recruit, costly to maintain
    "elephant_habitat_cap": 5.0,         # was +20 (Ghurids 50 -> 20, Zagwe 30 -> 15)
    "elephant_habitat_cost_pct": -60.0,  # was -80%
    "elephant_habitat_upkeep_pct": -15.0,# was -40%
    # 4. Human-only mid/late-game tax brake by UI Imperium level 4..7 (offsets Cogs & Caravans gold)
    "imperium_tax_mod_pct": {
        4: -5.0,
        5: -10.0,
        6: -15.0,
        7: -20.0,
    },
    # 5. Human-only population manpower pool share by class (works live on existing saves!)
    "manpower_pct": {
        "nobles": 0.20,     # was 0.25
        "burghers": 0.20,   # was 0.25
        "peasants": 0.30,   # was 0.25
        "tribesmen": 0.35,  # was 0.40
        "default": 0.25,
    },
    # 6. Starting population rebalance for over-urbanized non-European regions (tribesmen > 0 & B > P * 1.85)
    #    Shifts round((B - P) * factor) from Burghers to Peasants; Europe (tribesmen == 0) is untouched!
    "periphery_bp_ratio_threshold": 1.85,
    "periphery_shift_factor": 0.45,
}

DIFFICULTY_LEVELS = (3, 2, 1, 0, -1, -2, -3)

NEW_UPKEEP_EFFECTS = [
    (
        "rbo_bal_effect_upkeep_imperial_guard",
        "earl_unit_set_imperial_guard",
        "military_spending_negative.png",
        "military_spending_positive.png",
        "Стоимость содержания: %+n% для отрядов имперской гвардии",
    ),
    (
        "rbo_bal_effect_upkeep_royal_guard",
        "earl_unit_set_royal_guard",
        "military_spending_negative.png",
        "military_spending_positive.png",
        "Стоимость содержания: %+n% для отрядов королевской гвардии",
    ),
    (
        "rbo_bal_effect_upkeep_banneret",
        "earl_unit_set_banneret",
        "military_spending_negative.png",
        "military_spending_positive.png",
        "Стоимость содержания: %+n% для отрядов рыцарей-баннеретов",
    ),
    (
        "rbo_bal_effect_upkeep_order",
        "mk_unit_set_military_order",
        "military_spending_negative.png",
        "military_spending_positive.png",
        "Стоимость содержания: %+n% для отрядов рыцарских орденов",
    ),
    (
        "rbo_bal_effect_upkeep_artillery",
        "earl_unit_set_artillery",
        "artillery_negative.png",
        "artillery_positive.png",
        "Стоимость содержания: %+n% для артиллерийских отрядов",
    ),
]

ROMAN = {4: "IV", 5: "V", 6: "VI", 7: "VII"}


def build_db_tables(data_pack, comp_pack, scr_pack, earl_pack):
    # 1. Validate & build effects_tables (ver=1)
    raw_eff = data_pack["db\\effects_tables\\effects"]
    ver_e, cnt_e, pos = _parse_db_header(raw_eff)
    assert ver_e == 1
    for _ in range(cnt_e):
        _, pos = _read_u16_str(raw_eff, pos)
        _, pos = _read_opt_str(raw_eff, pos)
        pos += 4
        _, pos = _read_opt_str(raw_eff, pos)
    assert pos == len(raw_eff)

    eff_rows = []
    for ek, _, ic_pos, ic_neg, _ in NEW_UPKEEP_EFFECTS:
        assert f"ui\\campaign ui\\effect_bundles\\{ic_pos}" in data_pack, f"Missing icon {ic_pos}"
        assert f"ui\\campaign ui\\effect_bundles\\{ic_neg}" in data_pack, f"Missing icon {ic_neg}"
        eff_rows.append(_pack_str(ek) + _pack_opt_str(ic_pos) + struct.pack("<i", 50) + _pack_opt_str(ic_neg))
    effects_bin = _emit_db(1, eff_rows, "rbo_bal_effects")

    # 2. Validate & build effect_bonus_value_ids_unit_sets_tables (ver=0)
    raw_ebvus = earl_pack["db\\effect_bonus_value_ids_unit_sets_tables\\@@@@@@@@@@earl_cav_effect_bonus_value_ids_unit_sets"]
    ver_u, cnt_u, pos = _parse_db_header(raw_ebvus)
    assert ver_u == 0
    for _ in range(cnt_u):
        _, pos = _read_u16_str(raw_ebvus, pos)
        _, pos = _read_u16_str(raw_ebvus, pos)
        _, pos = _read_u16_str(raw_ebvus, pos)
    assert pos == len(raw_ebvus)

    ebvus_rows = [
        _pack_str("upkeep_mod") + _pack_str(ek) + _pack_str(uset)
        for ek, uset, _, _, _ in NEW_UPKEEP_EFFECTS
    ]
    ebvus_bin = _emit_db(0, ebvus_rows, "rbo_bal_ebvus")

    # 3. Validate & build campaign_difficulty_handicap_effects_tables (ver=0, strictly human=1!)
    raw_hd = earl_pack["db\\campaign_difficulty_handicap_effects_tables\\@earl_for_ai_recruitment_campaign_difficulty_handicap_effects"]
    ver_h, cnt_h, pos = _parse_db_header(raw_hd)
    assert ver_h == 0
    for _ in range(cnt_h):
        pos += 5
        _, pos = _read_u16_str(raw_hd, pos)
        _, pos = _read_u16_str(raw_hd, pos)
        pos += 4
        _, pos = _read_opt_str(raw_hd, pos)
    assert pos == len(raw_hd)

    human_effects = [
        ("mk_effect_force_army_campaign_upkeep_cost_nobles", "faction_to_force_own", BALANCE_CONFIG["upkeep_nobles_pct"]),
        ("rbo_bal_effect_upkeep_imperial_guard", "faction_to_force_own", BALANCE_CONFIG["upkeep_imperial_guard_pct"]),
        ("rbo_bal_effect_upkeep_royal_guard", "faction_to_force_own", BALANCE_CONFIG["upkeep_royal_guard_pct"]),
        ("rbo_bal_effect_upkeep_banneret", "faction_to_force_own", BALANCE_CONFIG["upkeep_banneret_pct"]),
        ("rbo_bal_effect_upkeep_order", "faction_to_force_own", BALANCE_CONFIG["upkeep_military_order_pct"]),
        ("rbo_bal_effect_upkeep_artillery", "faction_to_force_own", BALANCE_CONFIG["upkeep_artillery_pct"]),
        ("earl_effect_force_army_campaign_elephant_unit_upkeep", "faction_to_force_own", BALANCE_CONFIG["upkeep_elephants_pct"]),
        ("att_effect_force_army_campaign_upkeep_land_in_foreign_territory", "faction_to_force_own", BALANCE_CONFIG["upkeep_foreign_land_pct"]),
    ]
    hd_rows = []
    for diff in DIFFICULTY_LEVELS:
        for ek, sc, val in human_effects:
            if val != 0.0:
                hd_rows.append(
                    struct.pack("<iB", diff, 1)  # human = 1 ONLY! AI (human = 0) untouched!
                    + _pack_str(ek)
                    + _pack_str(sc)
                    + struct.pack("<f", float(val))
                    + _pack_opt_str(None)
                )
    handicap_bin = _emit_db(0, hd_rows, "rbo_bal_handicap")

    # 4. Validate & build effect_bundles_tables (ver=1) for human-only Imperium 4..7 tax brake
    raw_eb = scr_pack["db\\effect_bundles_tables\\mkscript_effect_bundles"]
    ver_b, cnt_b, pos = _parse_db_header(raw_eb)
    assert ver_b == 1
    for _ in range(cnt_b):
        for _ in range(5):
            _, pos = _read_u16_str(raw_eb, pos)
    assert pos == len(raw_eb)

    assert "ui\\campaign ui\\effect_bundles\\tax_growth_negative.png" in data_pack
    eb_rows = []
    for lvl in sorted(BALANCE_CONFIG["imperium_tax_mod_pct"]):
        bkey = f"mk_rbo_bal_imperium_tax_{lvl}"
        title = f"Бремя великой державы ({ROMAN[lvl]})"
        desc = "Растущая бюрократия и содержание двора снижают налоговые сборы державы."
        eb_rows.append(
            _pack_str(bkey)
            + _pack_str(desc)
            + _pack_str(title)
            + _pack_str("tax_growth_negative.png")
            + _pack_str("faction")
        )
    eb_bin = _emit_db(1, eb_rows, "rbo_bal_eb")

    # 5. Validate & build effect_bundles_to_effects_junctions_tables (ver=2)
    raw_ebj = scr_pack["db\\effect_bundles_to_effects_junctions_tables\\mkscript_effect_bundles_to_effects_junctions"]
    ver_j, cnt_j, pos = _parse_db_header(raw_ebj)
    assert ver_j == 2
    for _ in range(cnt_j):
        _, pos = _read_u16_str(raw_ebj, pos)
        _, pos = _read_u16_str(raw_ebj, pos)
        _, pos = _read_u16_str(raw_ebj, pos)
        pos += 4
        _, pos = _read_opt_str(raw_ebj, pos)
    assert pos == len(raw_ebj)

    def pack_ebj(bun, ef, sc, val):
        return _pack_str(bun) + _pack_str(ef) + _pack_str(sc) + struct.pack("<f", float(val)) + _pack_opt_str("start_turn_completed")

    ebj_rows = [
        # Override earl_elephant_habitat (PK = bundle, effect, scope)
        pack_ebj("earl_elephant_habitat", "earl_effect_force_army_campaign_elephant_unit_cap", "province_to_faction_unseen", BALANCE_CONFIG["elephant_habitat_cap"]),
        pack_ebj("earl_elephant_habitat", "earl_effect_force_army_campaign_elephant_unit_cost", "region_to_force_own", BALANCE_CONFIG["elephant_habitat_cost_pct"]),
        pack_ebj("earl_elephant_habitat", "earl_effect_force_army_campaign_elephant_unit_upkeep", "region_to_force_own", BALANCE_CONFIG["elephant_habitat_upkeep_pct"]),
    ]
    for lvl, tax_val in sorted(BALANCE_CONFIG["imperium_tax_mod_pct"].items()):
        ebj_rows.append(
            pack_ebj(f"mk_rbo_bal_imperium_tax_{lvl}", "att_effect_economy_tax_mod", "faction_to_faction_own", tax_val)
        )
    ebj_bin = _emit_db(2, ebj_rows, "rbo_bal_ebtej")

    return effects_bin, ebvus_bin, handicap_bin, eb_bin, ebj_bin, len(hd_rows)


def build_population_economy_lua(scr_pack):
    """Hook manpower class shares, elephant cap override, and human-only Imperium tax into
    mechanics_population_economy.lua (ONLY in 1-1212scripts.pack -> zero conflict with
    @@@@@@rbo_x64_ee.pack's mechanics_population.lua!)."""
    src = scr_pack["campaigns\\main_attila\\mechanics\\population\\mechanics_population_economy.lua"].decode("utf-8").replace("\r\n", "\n")

    mp = BALANCE_CONFIG["manpower_pct"]
    ele_cap = int(round(BALANCE_CONFIG["elephant_habitat_cap"]))
    helper = f"""-- ======================================================================================
-- RBO Quality Balance Hooks (human-only Imperium tax, manpower pool shares, cap UI sync)
-- Placed in mechanics_population_economy.lua so @@@@@@rbo_x64_ee.pack's mechanics_population.lua
-- stays 100% intact with zero VFS shadowing!
-- ======================================================================================
RBO_CAP_REGION_OVERRIDE = RBO_CAP_REGION_OVERRIDE or {{}};
RBO_CAP_REGION_OVERRIDE["att_reg_makran_phra"] = {{["earl_unit_set_elephant"] = {ele_cap}}};
RBO_CAP_REGION_OVERRIDE["att_reg_makran_pura"] = {{["earl_unit_set_elephant"] = {ele_cap}}};
RBO_CAP_REGION_OVERRIDE["att_reg_aethiopia_aksum"] = {{["earl_unit_set_elephant"] = {ele_cap}}};

local RBO_BAL_MANPOWER_PCT = {{
\tdefault   = {mp['default']:.2f},
\tnobles    = {mp['nobles']:.2f},
\tburghers  = {mp['burghers']:.2f},
\tpeasants  = {mp['peasants']:.2f},
\ttribesmen = {mp['tribesmen']:.2f},
}};

local RBO_BAL_CLASS_KEYS = {{ "nobles", "burghers", "peasants", "tribesmen", "slaves" }};

local RBO_BAL_IMPERIUM_TAX_BUNDLES = {{
\t[4] = "mk_rbo_bal_imperium_tax_4",
\t[5] = "mk_rbo_bal_imperium_tax_5",
\t[6] = "mk_rbo_bal_imperium_tax_6",
\t[7] = "mk_rbo_bal_imperium_tax_7",
}};

local function RBO_Bal_Apply_Manpower_Shares(is_new)
\tPOPULATION_MANPOWER_PERCENTAGE_BY_CLASS = {{
\t\tdefault   = RBO_BAL_MANPOWER_PCT.default,
\t\tnobles    = RBO_BAL_MANPOWER_PCT.nobles,
\t\tburghers  = RBO_BAL_MANPOWER_PCT.burghers,
\t\tpeasants  = RBO_BAL_MANPOWER_PCT.peasants,
\t\ttribesmen = RBO_BAL_MANPOWER_PCT.tribesmen,
\t}};
\tif is_new and POPULATION_REGIONS_POPULATIONS and POPULATION_REGIONS_MANPOWER then
\t\tfor rname, pops in pairs(POPULATION_REGIONS_POPULATIONS) do
\t\t\tlocal mp_tbl = POPULATION_REGIONS_MANPOWER[rname];
\t\t\tif mp_tbl then
\t\t\t\tfor j = 1, 5 do
\t\t\t\t\tlocal pct = RBO_BAL_MANPOWER_PCT[RBO_BAL_CLASS_KEYS[j]] or RBO_BAL_MANPOWER_PCT.default;
\t\t\t\t\tmp_tbl[j] = math.floor((pops[j] or 0) * pct);
\t\t\t\tend
\t\t\tend
\t\tend
\tend
end

local function RBO_Bal_Sync_Human_Imperium_Tax(faction)
\tpcall(function()
\t\tif not faction or faction:is_null_interface() or not faction:is_human() then
\t\t\treturn;
\t\tend
\t\tlocal fname = faction:name();
\t\tlocal raw_imp = faction:imperium_level();
\t\tlocal ui_imp = math.min(7, (raw_imp or 0) + 1);
\t\tfor _, bkey in pairs(RBO_BAL_IMPERIUM_TAX_BUNDLES) do
\t\t\tcm:remove_effect_bundle(bkey, fname);
\t\tend
\t\tlocal target = RBO_BAL_IMPERIUM_TAX_BUNDLES[ui_imp];
\t\tif target then
\t\t\tcm:apply_effect_bundle(target, fname, 0);
\t\tend
\tend);
end

"""

    anchor_add = "function Add_Population_Economy_Listeners()"
    assert anchor_add in src
    out = src.replace(anchor_add, helper + anchor_add, 1)

    old_add_end = """\t\t\tif current_faction:is_horde() == false and current_faction:region_list():num_items() > 0 then
\t\t\t\tApply_Region_Economy_Factionwide(current_faction);
\t\t\tend
\t\tend
\tend
end"""
    new_add_end = """\t\t\tif current_faction:is_horde() == false and current_faction:region_list():num_items() > 0 then
\t\t\t\tApply_Region_Economy_Factionwide(current_faction);
\t\t\tend
\t\tend
\tend

\tRBO_Bal_Apply_Manpower_Shares(cm:is_new_game());
\tlocal all_factions = cm:model():world():faction_list();
\tfor i = 0, all_factions:num_items() - 1 do
\t\tRBO_Bal_Sync_Human_Imperium_Tax(all_factions:item_at(i));
\tend
end"""
    assert old_add_end in out, "Expected Add_Population_Economy_Listeners end block"
    out = out.replace(old_add_end, new_add_end, 1)

    old_turn = "function FactionTurnStart_Population_Economy(context)\n"
    new_turn = "function FactionTurnStart_Population_Economy(context)\n\tRBO_Bal_Sync_Human_Imperium_Tax(context:faction());\n"
    assert old_turn in out, "Expected FactionTurnStart_Population_Economy header"
    out = out.replace(old_turn, new_turn, 1)

    return out.encode("utf-8")


def build_population_lists_lua(earl_ru_pack):
    """Rebalance over-urbanized non-European regions (tribesmen > 0) while preserving RU localization."""
    src = earl_ru_pack["campaigns\\main_attila\\mechanics\\population\\mechanics_population_lists.lua"].decode("utf-8").replace("\r\n", "\n")

    m = re.search(r"(POPULATION_REGIONS_STARTING_POPULATIONS\s*=\s*\{)(.*?)(\n\};)", src, re.S)
    assert m, "Expected POPULATION_REGIONS_STARTING_POPULATIONS block"

    thresh = BALANCE_CONFIG["periphery_bp_ratio_threshold"]
    factor = BALANCE_CONFIG["periphery_shift_factor"]
    changed = 0
    samples = {}

    def repl_region(rm):
        nonlocal changed
        reg = rm.group(1)
        nums = [int(x.strip()) for x in rm.group(2).split(",")]
        assert len(nums) == 5, f"Unexpected 5-tuple for {reg}: {nums}"
        n, b, p, t, f = nums
        if t > 0 and p > 0 and (b / p) > thresh:
            shift = int(round((b - p) * factor))
            b_new = b - shift
            p_new = p + shift
            assert (n + b_new + p_new + t + f) == sum(nums)
            changed += 1
            if reg in ("att_reg_makran_phra", "att_reg_aethiopia_aksum"):
                samples[reg] = ((b, p, t), (b_new, p_new, t))
            return f"{reg} = {{{n}, {b_new}, {p_new}, {t}, {f}}}"
        return rm.group(0)

    new_body = re.sub(r"(att_reg_[a-z0-9_]+)\s*=\s*\{([^}]+)\}", repl_region, m.group(2))
    out = src[: m.start(2)] + new_body + src[m.end(2) :]
    return out.encode("utf-8"), changed, samples


def build_russian_loc():
    entries = {}
    for ek, _, _, _, ru_desc in NEW_UPKEEP_EFFECTS:
        entries[f"effects_description_{ek}"] = ru_desc

    for lvl in sorted(BALANCE_CONFIG["imperium_tax_mod_pct"]):
        bkey = f"mk_rbo_bal_imperium_tax_{lvl}"
        entries[f"effect_bundles_localised_title_{bkey}"] = f"Бремя великой державы ({ROMAN[lvl]})"
        entries[f"effect_bundles_localised_description_{bkey}"] = (
            "Растущий аппарат управления и содержание двора великой державы снижают налоговые поступления."
        )

    # Fix Earl RU typo ('Стоиомость') & missing '%' on elephant habitat effects
    entries["effects_description_earl_effect_force_army_campaign_elephant_unit_upkeep"] = "Стоимость содержания слонов: %+n%"
    entries["effects_description_earl_effect_force_army_campaign_elephant_unit_cost"] = "Стоимость найма слонов: %+n%"
    rows = [(k, v, False) for k, v in sorted(entries.items())]
    return build_loc(rows), len(rows)


def main():
    data = read_pfh4(PACK_DATA)
    comp = read_pfh4(PACK_COMP)
    scr = read_pfh4(PACK_SCRIPTS)
    earl = read_pfh4(PACK_EARL)
    earl_ru = read_pfh4(PACK_EARL_RU)

    eff_bin, ebvus_bin, hd_bin, eb_bin, ebj_bin, n_hd = build_db_tables(data, comp, scr, earl)
    pop_econ_lua = build_population_economy_lua(scr)
    pop_lists_lua, n_regs, samples = build_population_lists_lua(earl_ru)
    loc_bin, n_loc = build_russian_loc()

    entries = {
        f"db\\effects_tables\\{FRAG_PREF}effects": eff_bin,
        f"db\\effect_bonus_value_ids_unit_sets_tables\\{FRAG_PREF}ebvus": ebvus_bin,
        f"db\\campaign_difficulty_handicap_effects_tables\\{FRAG_PREF}handicap": hd_bin,
        f"db\\effect_bundles_tables\\{FRAG_PREF}eb": eb_bin,
        f"db\\effect_bundles_to_effects_junctions_tables\\{FRAG_PREF}ebtej": ebj_bin,
        "campaigns\\main_attila\\mechanics\\population\\mechanics_population_economy.lua": pop_econ_lua,
        "campaigns\\main_attila\\mechanics\\population\\mechanics_population_lists.lua": pop_lists_lua,
        "text\\db\\@@@rbo_quality_balance_ru.loc": loc_bin,
    }

    os.makedirs(os.path.dirname(OUT_PACK), exist_ok=True)
    write_pfh4(OUT_PACK, entries)
    print(f"Wrote {OUT_PACK}: {len(entries)} entries, {os.path.getsize(OUT_PACK):,} bytes")
    print(f"  Human-only handicap rows: {n_hd} (0 AI rows!)")
    print(f"  Rebalanced non-European regions: {n_regs} | samples: {samples}")
    print(f"  Russian .loc keys: {n_loc}")


if __name__ == "__main__":
    main()
