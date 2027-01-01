#!/usr/bin/env python3
"""
Build !mk1212_ee_bugfix_patch.pack — Verified Singleplayer Bugfix Patch for
Total War: ATTILA — Medieval Kingdoms 1212 AD + ATTILA EE + RBO_x64.

Includes 11 schema-verified, zero-risk singleplayer campaign & unit fixes:
  1. Ghurid, Khwarazmian & Mercenary Indian Elephants + Matchlock Elephants
     cost/upkeep/size (aligns all 8 of Earl's forgotten elephant rows to his own
     Zagwe/Makuria scale so Ghurids' -80%/-60% elephant trait gives 693/551
     instead of 289/174, preserves +28% matchlock premium at 5048/1670, and
     fixes T2/Merc Indian Elephants squad size 18 -> 72).
  2. MK1212 #1 & #36: Stonecutter, Architects & Bricklayers construction cost
     discount scope (74 rows: province_to_province_own -> province_to_region_own).
  3. MK1212 #2: Form Persia completion message (3 missing Russian .loc keys).
  4. MK1212 #5: HRE Reform V missing +1 Public Order on mk_effect_bundle_reform_5.
  5. MK1212 #15 & #35: Limit Ghurid (easkingdoms), Arab (arakingdoms), and African
     (afrkingdoms) barracks to 1 per settlement (9 rows: att_military_cavalry ->
     att_military_infantry).
  6. MK1212 #16: Fix swapped Foot Zaffones (High & Late) portraits without
     touching Earl RBO's custom mounted Zaffones cards.
  7. MK1212 #17: Map vanilla seasonal effects (season_province_effect_bundles) to
     all 186 MK1212AD mk_prov_* provinces (2,232 rows: 180 exact 1-to-1 region
     matches + 6 Mediterranean islands mapped to vanilla med climate).
  8. MK1212 #18: Add Gun Foundry tech tooltip showing Great Bombard & Mortar
     (using valid artillery_positive.png icon & faction_to_faction_own_unseen=1.0).
  9. MK1212 #19: Fix Ghurid T2 Indian Elephants tech requirement (Tier 3 -> Tier 2
     mk_east_military_furusiyya_manuals).
 10. MK1212 #21: Fix passive Timurid invasion (uncomment timurid_war trigger +
     ATTILA-native null-owner/rebels guards on L56 & L196 in timurid_invasion.lua).
 11. MK1212 #34: Prevent leaderless army integrity <= 0 CTD via force-scoped
     +100 integrity bundle applied to leaderless field forces with ATTILA-native
     liveness checks and CQI cache (+ fix L82 < 0 bug in pretender_crash_stopgap.lua).
"""
import os
import struct
import sys
from collections import Counter, defaultdict
from uuid import NAMESPACE_URL, uuid5

sys.path.insert(0, r"C:\Antigravity\Projects\RBO_x64\tools")
sys.path.insert(0, r"C:\Antigravity\Projects\MK1212-Crowns-Gods-Cogs-RU")
from build_trilogy_ru import read_pfh4, write_pfh4, build_loc
from rbo_overlay_extras import DB_SCHEMAS, scan_db_table, _pack_str, _build_db_table

GAME_DIR = r"C:\Program Files (x86)\Steam\steamapps\common\Total War Attila"
WS = r"C:\Program Files (x86)\Steam\steamapps\workshop\content\325610"
PACK_DATA = os.path.join(GAME_DIR, "data", "data.pack")
PACK_COMP = os.path.join(WS, "1429109380", "1212compbuild_v2.pack")
PACK_SCRIPTS = os.path.join(WS, "1934544571", "1-1212scripts.pack")
PACK_EARL = os.path.join(WS, "3847898039", "realistic_battle_overhaul_ultimate_1212_integrated.pack")
PACK_FAST_RESEARCH = next(
    (os.path.join(root, f) for root, _, files in os.walk(WS) for f in files if f == "2x-fast-research_1212AD.pack"),
    None,
)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PACK_MK1212 = os.path.join(HERE, "dist", "!mk1212_base_bugfix_patch.pack")
OUT_PACK_RBO = os.path.join(HERE, "dist", "!rbo_balance_bugfix_patch.pack")

# 50 '@' prefix ensures small fragment overrides beat Earl (10/39 '@'), Garrison (44 '@'), and Navy (45 '@')
FRAG_PREF_MK = "@" * 50 + "mk1212_fix_"
FRAG_PREF_RBO = "@" * 50 + "rbo_fix_"


def _read_u16_str(raw, pos):
    n = struct.unpack_from("<H", raw, pos)[0]
    pos += 2
    return raw[pos : pos + n].decode("utf-8"), pos + n


def _read_opt_str(raw, pos):
    flag = raw[pos]
    pos += 1
    if flag == 0:
        return None, pos
    if flag != 1:
        raise ValueError(f"Invalid opt_str flag {flag} at {pos-1}")
    return _read_u16_str(raw, pos)


def _pack_opt_str(s):
    if s is None:
        return b"\x00"
    return b"\x01" + _pack_str(s)


def _parse_db_header(raw):
    if not raw.startswith(b"\xfd\xfe\xfc\xff$\x00"):
        raise ValueError("Unsupported DB header")
    off = 78
    ver = 0
    if raw[off : off + 4] == b"\xfc\xfd\xfe\xff":
        ver = struct.unpack_from("<I", raw, off + 4)[0]
        off += 8
    mark = raw[off]
    if mark != 1:
        raise ValueError(f"Unexpected DB marker {mark}")
    off += 1
    count = struct.unpack_from("<I", raw, off)[0]
    return ver, count, off + 4


def _emit_db(ver, rows, seed):
    guid = str(uuid5(NAMESPACE_URL, f"mk1212-ee-bugfix/{seed}")).encode("utf-16le")
    tag = (b"\xfc\xfd\xfe\xff" + struct.pack("<I", ver) if ver else b"") + b"\x01"
    return b"\xfd\xfe\xfc\xff$\x00" + guid + tag + struct.pack("<I", len(rows)) + b"".join(rows)


def _pack_db_row(schema_name, cols):
    layout = DB_SCHEMAS[schema_name][1]
    parts = []
    for kind, val in zip(layout, cols):
        if kind == "?":
            parts.append(_pack_opt_str(val))
        elif kind == "s":
            parts.append(_pack_str(val))
        elif kind == "b":
            parts.append(struct.pack("<B", val))
        elif kind == "i":
            parts.append(struct.pack("<i", val))
        elif kind == "q":
            parts.append(struct.pack("<q", val))
        elif kind == "f":
            parts.append(struct.pack("<f", val))
        else:
            raise ValueError(f"Unknown kind {kind}")
    return b"".join(parts)


def _pack_main_units_row(cols):
    return _pack_db_row("main_units", cols)


# --- Fix 1: Elephants (all 9 missed/unscaled) + Tier ladder fixes + 11 missed MK1212/garrison units ---
ELEPHANT_FIXES = {
    # unit -> (recruit_cost, upkeep_cost, num_men, campaign_cap_override_or_None)
    "mk_ghu_t1_indian_elephants":         (3464, 1377, 72, None),
    "mk_ghu_t2_indian_elephants":         (4232, 1505, 72, 110),   # Restore cap=110 (-100=10) matching T1/T3!
    "mk_ghu_t3_indian_elephants":         (4648, 1574, 72, None),
    "mk_ghu_t3_war_elephants_matchlock":  (5048, 1670, 72, None),
    "mk_ghu_t3_hathnal_cannon_elephants": (4774, 2832, 18, None),  # +2000/+2000 matching Earl war_elephants formula
    "mk_khw_t1_indian_elephants":         (3464, 1377, 72, None),
    "mk_khw_t2_indian_elephants":         (4232, 1505, 72, None),
    "mk_khw_t3_indian_elephants":         (4648, 1574, 72, None),
    "mk_merc_ind_t1_indian_elephants":    (3464, 1377, 72, None),
}

# Tier progression cost/size ladder fixes (T1 < T2 < T3 & uniform RBO crossbow squad sizes)
EARL_LADDER_FIXES = {
    # unit -> (recruit_cost_or_None, upkeep_cost_or_None, num_men_or_None)
    "mk_khw_t2_ghulaman":             (1770, 531, None),  # Was 1224/367 between T1 1527/458 and T3 2017/605
    "mk_nap_t2_crossbowmen":          (None, None, 120),  # Was 90 between T1 120 and T3 120
    "mk_gen_t3_militia_crossbowmen":  (None, None, 120),  # Was 90 after T1/T2 120
    "mk_por_t3_besteiro_do_conto":    (None, None, 120),  # Was 90 after T2 120
    "earl_nor_t3_scouts":             (890, None, None),  # Was 706 after T2 827 (matches earl_croat_t3_scouts)
    "earl_swd_t3_scouts":             (890, None, None),  # Was 706 after T2 827
    "earl_swi_t3_scouts":             (890, None, None),  # Was 706 after T2 827
    "mk_lor_t3_horsemen":             (686, 206, None),   # Was 406/206 after T2 566/170
}

# 11 MK1212 units (8 regular + 3 garrison) missing from Earl's main_units (stuck at old MK1212 squad sizes!)
MISSED_COMP_UNITS_FIXES = {
    # unit -> (recruit_cost, upkeep_cost, num_men)  (None = keep comp cost/upkeep)
    "mk_khw_t3_tirkash_band":                          (1007, 302, 60),  # Matches Earl's mk_ilkhan_t3_tirkash_band
    "mk_jer_t1_crossbowmen":                           (None, None, 120),
    "mk_jer_t1_foot_turcopoles":                       (None, None, 90),
    "mk_jer_t1_knights":                               (None, None, 60),
    "mk_jer_t1_knights_dismounted":                    (None, None, 150),
    "mk_jer_t1_militia_spearmen":                      (None, None, 210),
    "mk_jer_t1_spearmen":                              (None, None, 180),
    "mk_jer_t1_turcopole_scouts":                      (None, None, 60),
    "mk_gran_t2_heavy_andalusian_crossbowmen_garrison":(None, None, 120),
    "mk_abb_t3_bedouin_lancers_garrison":              (None, None, 60),
    "mk_ayy_t3_bedouin_lancers_garrison":              (None, None, 60),
}


# Royal / ruler bodyguard clone fixes:
# - Group A (26): MK1212 world_leader_only=1 accidentally dropped to 0 by Earl RBO
#   (caused ordinary generals to see duplicate "+500 gold King's Bodyguard" cards).
ROYAL_BODYGUARD_RESTORE_WL = {
    "mk_arm_t1_king_levon", "mk_arm_t2_king", "mk_arm_t3_king",
    "mk_boh_t1_king_bodyguard", "mk_boh_t2_king_bodyguard", "mk_boh_t3_king_bodyguard",
    "mk_croat_T1_king_bodyguard", "mk_croat_T2_king_bodyguard", "mk_croat_T3_king_bodyguard",
    "mk_eng_t1_king_bodyguard",
    "mk_fre_t1_kings_bodyguard", "mk_fre_t2_kings_bodyguard", "mk_fre_t3_king_bodyguard",
    "mk_hun_t1_king_bodyguard", "mk_hun_t2_king_bodyguard", "mk_hun_t3_king_bodyguard",
    "mk_hun_t3_king_bodyguard_mathias_rex",
    "mk_pol_t1_king_bodyguard_lesser_poland", "mk_pol_t2_king_bodyguard", "mk_pol_t3_king_bodyguard",
    "mk_sco_t1_king_bodyguard",
    "mk_serb_t2_king_bodyguard",
    "mk_sic_t2_king_bodyguard",
    "mk_tri_t1_mounted_elector_guard", "mk_tri_t2_mounted_elector_guard", "mk_tri_t3_mounted_elector_guard",
}

# - Group B (29): Cosmetic ruler bodyguard clones left world_leader_only=0 in MK1212,
#   each verified safe (every mk_fact_* user keeps an uncapped regular general bodyguard
#   at the exact same tier). Deliberately skips mk_hre_t3_kaiser_und_gefolge (Austria has
#   no other T3 bodyguard) and brab/bur/wel duke/prince units (sole faction bodyguards).
ROYAL_BODYGUARD_CLONE_CAPS = {
    "mk_lat_t1_emperor_bodyguard", "mk_lat_t2_emperor_bodyguard", "mk_lat_t3_emperor_bodyguard",
    "mk_bulg_t1_tsar_bodyguard", "mk_bulg_t2_tsar_bodyguards", "mk_bulg_t3_tsar_bodyguards",
    "mk_ven_t1_doge_bodyguard", "mk_ven_t2_doge_bodyguard", "mk_ven_t3_doge_bodyguard",
    "mk_tou_t1_count_bodyguard", "mk_tou_t2_count_bodyguard", "mk_tou_t3_count_bodyguard",
    "mk_fla_t1_countguard", "mk_fla_t2_countguard", "mk_fla_t3_count_retinue",
    "mk_hre_t1_kaiser_und_gefolge", "mk_hre_t2_kaiser_und_gefolge",
    "mk_lit_t1_grand_duke_bodyguard", "mk_lit_t2_grand_duke_bodyguard", "mk_lit_t3_grand_duke_bodyguard",
    "mk_sic_t1_bodyguard", "mk_sic_t2_bodyguard", "mk_sic_t3_bodyguard",
    "mk_ger_t1_bav_duke_bodyguard", "mk_ger_t2_bav_duke_bodyguard", "mk_ger_t3_bav_duke_bodyguard",
    "mk_rum_t1_sultan_bodyguards", "mk_rum_t2_sultan_bodyguards", "mk_rum_t3_sultan_bodyguards",
}

# - Group C (42): Existing world_leader_only=1 royal bodyguards that had campaign_cap=0
#   (uncapped); adds campaign_cap=1 matching Castile/Aragon royal guards.
ROYAL_BODYGUARD_EXISTING_WL_CAPS = {
    "mk_abb_t1_caliph_bodyguard", "mk_abb_t2_caliph_bodyguard", "mk_abb_t3_caliph_bodyguard",
    "mk_alm_t1_batana_al_rum",
    "mk_alm_t1_nobat_al_djandariya", "mk_alm_t2_nobat_al_djandariya", "mk_alm_t3_nobat_al_djandariya",
    "mk_ant_t1_prince_of_antioch", "mk_ant_t2_prince_of_antioch", "mk_ant_t3_prince_of_antioch",
    "mk_ara_t1_king_bodyguard",
    "mk_ayy_t1_sultans_bodyguard", "mk_ayy_t2_sultan_bodyguards", "mk_ayy_t3_sultan_bodyguards",
    "mk_eng_t2_king_bodyguard", "mk_eng_t3_king_bodyguard",
    "mk_gold_t1_khan_bodyguard", "mk_gold_t2_khan_bodyguard", "mk_gold_t3_khan_bodyguard",
    "mk_gran_t2_malughun_bodyguard", "mk_gran_t3_boabdil_bodyguard", "mk_gran_t3_malughun_bodyguard",
    "mk_haf_t1_ghuzz_bodyguard", "mk_haf_t1_nasara_al_rabat", "mk_haf_t2_nasara_al_rabat", "mk_haf_t3_nasara_al_rabat",
    "mk_ilkhan_t1_khan_bodyguard", "mk_ilkhan_t2_khan_bodyguard", "mk_ilkhan_t3_khan_bodyguard",
    "mk_jer_t1_jerusalem_kingsguard", "mk_jer_t2_king_bodyguard", "mk_jer_t3_king_bodyguard",
    "mk_nap_t1_king", "mk_nap_t2_king", "mk_nap_t3_king",
    "mk_nav_t1_kings_bodyguard", "mk_nav_t2_kings_bodyguard", "mk_nav_t3_kings_bodyguard",
    "mk_por_t1_king_bodyguards", "mk_por_t2_king_bodyguards", "mk_por_t3_king_bodyguards",
    "mk_sic_t3_naples_king_bodyguard",
}

ROYAL_BODYGUARD_ALL_CAPS = (
    ROYAL_BODYGUARD_RESTORE_WL | ROYAL_BODYGUARD_CLONE_CAPS | ROYAL_BODYGUARD_EXISTING_WL_CAPS
)

# - Group D (1): Portugal ordinary T1 general bodyguard accidentally flagged world_leader_only=1 by Earl!
NON_LEADER_BODYGUARD_RESTORE = {
    "mk_por_t1_general_bodyguards",
}


def _collect_earl_ai_cap_units(earl_pack):
    ai_cap = set()
    for k in sorted(earl_pack):
        if "unit_set_to_unit_junctions" not in k.lower():
            continue
        raw = earl_pack[k]
        _, cnt, pos = _parse_db_header(raw)
        for _ in range(cnt):
            pos += 1  # exclude bool
            for _ in range(3):
                _, pos = _read_opt_str(raw, pos)
            unit, pos = _read_opt_str(raw, pos)
            uset, pos = _read_u16_str(raw, pos)
            if unit and uset == "earl_unit_set_for_ai_recruitment_cap":
                ai_cap.add(unit)
    return ai_cap


def build_fix_elephants_and_missed_units(earl_pack, comp_pack):
    # Ensure disjoint fix sets and zero membership in Earl's -100 AI cap unit set
    fix_sets = [
        set(ELEPHANT_FIXES),
        set(EARL_LADDER_FIXES),
        set(MISSED_COMP_UNITS_FIXES),
        set(ROYAL_BODYGUARD_ALL_CAPS),
        set(NON_LEADER_BODYGUARD_RESTORE),
    ]
    total_unique = set().union(*fix_sets)
    assert len(total_unique) == sum(len(s) for s in fix_sets), "Overlap detected across main_units fix sets!"
    ai_cap_units = _collect_earl_ai_cap_units(earl_pack)
    bad_ai_cap = ROYAL_BODYGUARD_ALL_CAPS & ai_cap_units
    assert not bad_ai_cap, f"Royal bodyguard units in -100 AI cap set (would underflow cap=1): {bad_ai_cap}"

    raw = earl_pack["db\\main_units_tables\\@@@@@@@@@@earl_cav_main_units"]
    out_rows = []
    found_ele = set()
    found_lad = set()
    found_royal = set()
    found_non_leader = set()
    for cols, _ in scan_db_table(raw, "main_units"):
        unit = cols[17]
        if unit in ELEPHANT_FIXES:
            rc, up, men, cap = ELEPHANT_FIXES[unit]
            new_cols = list(cols)
            new_cols[6] = men
            new_cols[8] = rc
            new_cols[14] = rc
            new_cols[18] = up
            if cap is not None:
                new_cols[1] = cap
            out_rows.append(_pack_main_units_row(new_cols))
            found_ele.add(unit)
        elif unit in EARL_LADDER_FIXES:
            rc, up, men = EARL_LADDER_FIXES[unit]
            new_cols = list(cols)
            if men is not None:
                new_cols[6] = men
            if rc is not None:
                new_cols[8] = rc
                new_cols[14] = rc
            if up is not None:
                new_cols[18] = up
            out_rows.append(_pack_main_units_row(new_cols))
            found_lad.add(unit)
        elif unit in ROYAL_BODYGUARD_ALL_CAPS:
            assert cols[1] == 0, f"Unexpected existing campaign_cap={cols[1]} on {unit}"
            new_cols = list(cols)
            new_cols[1] = 1   # campaign_cap = 1 (exact cap 1, not in Earl's -100 AI cap set)
            new_cols[22] = 1  # world_leader_only = True (faction leader only)
            out_rows.append(_pack_main_units_row(new_cols))
            found_royal.add(unit)
        elif unit in NON_LEADER_BODYGUARD_RESTORE:
            new_cols = list(cols)
            new_cols[22] = 0  # Restore world_leader_only = False on ordinary general bodyguard
            out_rows.append(_pack_main_units_row(new_cols))
            found_non_leader.add(unit)
    assert found_ele == set(ELEPHANT_FIXES.keys()), f"Missing elephant units: {set(ELEPHANT_FIXES) - found_ele}"
    assert found_lad == set(EARL_LADDER_FIXES.keys()), f"Missing ladder units: {set(EARL_LADDER_FIXES) - found_lad}"
    assert found_royal == set(ROYAL_BODYGUARD_ALL_CAPS), f"Missing royal bodyguards: {ROYAL_BODYGUARD_ALL_CAPS - found_royal}"
    assert found_non_leader == set(NON_LEADER_BODYGUARD_RESTORE), f"Missing non-leader restores: {NON_LEADER_BODYGUARD_RESTORE - found_non_leader}"

    raw_comp = comp_pack["db\\main_units_tables\\main_units"]
    found_miss = set()
    for cols, _ in scan_db_table(raw_comp, "main_units"):
        unit = cols[17]
        if unit in MISSED_COMP_UNITS_FIXES:
            rc, up, men = MISSED_COMP_UNITS_FIXES[unit]
            new_cols = list(cols)
            new_cols[6] = men
            if rc is not None:
                new_cols[8] = rc
                new_cols[14] = rc
            if up is not None:
                new_cols[18] = up
            out_rows.append(_pack_main_units_row(new_cols))
            found_miss.add(unit)
    assert found_miss == set(MISSED_COMP_UNITS_FIXES.keys()), f"Missing comp units: {set(MISSED_COMP_UNITS_FIXES) - found_miss}"
    return (
        _build_db_table("main_units", out_rows, "fix_elephants_main_units"),
        len(found_ele),
        len(found_lad),
        len(found_miss),
        len(found_royal),
        len(found_non_leader),
    )


# --- Fix 1a: Align 2 forgotten Indian Elephants in land_units to Earl's RBO elephant baseline ---
def build_fix_elephants_land_units(earl_pack):
    # Prefer RBO_x64 overlay's spotting-restored earl_land_units if installed so spotting range (2000) is preserved!
    rbo_ee_path = os.path.join(GAME_DIR, "data", "@@@@@@rbo_x64_ee.pack")
    lu_entry = "db\\land_units_tables\\@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@earl_land_units"
    if os.path.isfile(rbo_ee_path):
        rbo_ee = read_pfh4(rbo_ee_path)
        raw = rbo_ee.get(lu_entry, earl_pack[lu_entry])
    else:
        raw = earl_pack[lu_entry]
    by_key = {cols[11]: cols for cols, _ in scan_db_table(raw, "land_units")}

    # Align combat/armour/HP/morale/spacing fields to Earl's matching tier peers while preserving unit identity/visuals/officer/voice
    # Shared combat fields to copy: 0(acc), 2(armour), 5(chg), 13(man_entity), 14(morale), 15(hp+), 21(animals/stat), 22(melee_wep), 24(rank_depth), 25(armour_class), 45(flag), 50(spacing)
    COPY_IDXS = (0, 2, 5, 13, 14, 15, 21, 22, 24, 25, 45, 50)
    PAIRS = [
        ("mk_ghu_t2_indian_elephants",      "mk_khw_t2_indian_elephants"),
        ("mk_merc_ind_t1_indian_elephants", "mk_ghu_t1_indian_elephants"),
    ]
    out_rows = []
    for target_k, tmpl_k in PAIRS:
        t_cols = list(by_key[target_k])
        src_cols = by_key[tmpl_k]
        for idx in COPY_IDXS:
            t_cols[idx] = src_cols[idx]
        out_rows.append(_pack_db_row("land_units", t_cols))
    return _build_db_table("land_units", out_rows, "fix_elephants_land_units"), len(out_rows)


# --- Fix 1b: Missed Elephant & Camel memberships in Earl's unit_set_to_unit_junctions ---
MISSING_UNIT_SET_LINKS = [
    # 5 Indian elephants missed in earl_unit_set_elephant & earl_unit_set_elephant_cheap
    ("mk_ghu_t2_indian_elephants",      "earl_unit_set_elephant"),
    ("mk_ghu_t2_indian_elephants",      "earl_unit_set_elephant_cheap"),
    ("mk_ghu_t2_indian_elephants",      "earl_unit_set_for_ai_recruitment_cap"),  # Matches cap=110 (-100=10)
    ("mk_ghu_t2_indian_elephants",      "missile_units_bows"),
    ("mk_khw_t1_indian_elephants",      "earl_unit_set_elephant"),
    ("mk_khw_t1_indian_elephants",      "earl_unit_set_elephant_cheap"),
    ("mk_khw_t2_indian_elephants",      "earl_unit_set_elephant"),
    ("mk_khw_t2_indian_elephants",      "earl_unit_set_elephant_cheap"),
    ("mk_khw_t3_indian_elephants",      "earl_unit_set_elephant"),
    ("mk_khw_t3_indian_elephants",      "earl_unit_set_elephant_cheap"),
    ("mk_merc_ind_t1_indian_elephants", "earl_unit_set_elephant"),
    ("mk_merc_ind_t1_indian_elephants", "earl_unit_set_elephant_cheap"),
    ("mk_merc_ind_t1_indian_elephants", "missile_units_bows"),
    # 10 Camel units missed in earl_unit_set_camel (Hafsids armored camels, Ghurid/Khwarazm camelry, AoR Tuareg)
    ("earl_haf_t1_armored_camel_cavalry", "earl_unit_set_camel"),
    ("earl_haf_t2_armored_camel_cavalry", "earl_unit_set_camel"),
    ("earl_haf_t3_armored_camel_cavalry", "earl_unit_set_camel"),
    ("mk_aor_mag_t1_tuareg_camel_riders", "earl_unit_set_camel"),
    ("mk_ghu_t1_camelry",                 "earl_unit_set_camel"),
    ("mk_ghu_t2_camelry",                 "earl_unit_set_camel"),
    ("mk_ghu_t3_camelry",                 "earl_unit_set_camel"),
    ("mk_khw_t1_camelry",                 "earl_unit_set_camel"),
    ("mk_khw_t2_camelry",                 "earl_unit_set_camel"),
    ("mk_khw_t3_camelry",                 "earl_unit_set_camel"),
]


def build_fix_unit_sets(earl_pack):
    # Verify unit_set_to_unit_junctions (ver=0) schema against Earl's table first
    raw = earl_pack["db\\unit_set_to_unit_junctions_tables\\@@@@@@@@@@earl_unit_set_to_unit_junctions"]
    ver, cnt, pos = _parse_db_header(raw)
    assert ver == 0
    for _ in range(cnt):
        pos += 1  # exclude bool
        for _ in range(4):
            _, pos = _read_opt_str(raw, pos)  # caste, category, class, unit
        _, pos = _read_u16_str(raw, pos)      # unit_set
    assert pos == len(raw), f"unit_set_to_unit_junctions EOF mismatch: {pos} != {len(raw)}"

    out_rows = []
    for unit, uset in MISSING_UNIT_SET_LINKS:
        out_rows.append(
            b"\x00" + b"\x00\x00\x00" + _pack_opt_str(unit) + _pack_str(uset)
        )
    return _emit_db(0, out_rows, "fix_unit_set_to_unit_junctions"), len(out_rows)


# --- Fix 2: MK1212 #1 & #36 Stonecutter / Architects / Bricklayers cost discount scope ---
def build_fix_construction_discounts(comp_pack):
    raw = comp_pack["db\\building_effects_junction_tables\\building_effects_junction"]
    ver, count, pos = _parse_db_header(raw)
    assert ver == 3
    rows = []
    fixed = 0
    TARGET_EFFECTS = {
        "att_effect_building_construction_cost_mod",
        "att_effect_building_construction_cost_mod_sanitation",
    }
    for _ in range(count):
        b, pos = _read_u16_str(raw, pos)
        ef, pos = _read_u16_str(raw, pos)
        sc, pos = _read_u16_str(raw, pos)
        tail = raw[pos : pos + 12]  # 3 x float32 (value, value_damaged, value_ruined)
        pos += 12
        if ef in TARGET_EFFECTS and sc == "province_to_province_own":
            sc = "province_to_region_own"
            fixed += 1
        rows.append(_pack_str(b) + _pack_str(ef) + _pack_str(sc) + tail)
    assert pos == len(raw), f"building_effects_junction trailing bytes: {pos} != {len(raw)}"
    assert fixed == 74, f"Expected 74 construction discount fixes, got {fixed}"
    return _emit_db(ver, rows, "fix_building_effects_junction"), fixed


# --- Fix 5: MK1212 #15 & #35 Ghurid / Arab / African barracks limit (1 per settlement) ---
BARRACKS_TO_LIMIT = {
    "mk_bld_easkingdoms_military_barracks_1",
    "mk_bld_easkingdoms_military_barracks_2",
    "mk_bld_easkingdoms_military_barracks_3",
    "mk_bld_arakingdoms_military_barracks_1",
    "mk_bld_arakingdoms_military_barracks_2",
    "mk_bld_arakingdoms_military_barracks_3",
    "mk_bld_afrkingdoms_military_barracks_1",
    "mk_bld_afrkingdoms_military_barracks_2",
    "mk_bld_afrkingdoms_military_barracks_3",
}


def build_fix_barracks_limit(comp_pack):
    raw = comp_pack["db\\building_levels_tables\\building_levels"]
    ver, _, _ = _parse_db_header(raw)
    assert ver == 11
    out_rows = []
    for lvl in sorted(BARRACKS_TO_LIMIT):
        needle = _pack_str(lvl)
        pos = raw.find(needle)
        assert pos != -1, f"Missing building_levels row: {lvl}"
        assert raw.find(needle, pos + 1) == -1, f"Duplicate match for {lvl}"
        lvl_name, p = _read_u16_str(raw, pos)
        assert lvl_name == lvl
        chain, p = _read_u16_str(raw, p)
        mid_49 = raw[p : p + 49]
        p += 49
        inst_key, p = _read_opt_str(raw, p)
        assert inst_key == "att_military_cavalry", f"Unexpected instance_key {inst_key!r} on {lvl}"
        s_audio, p = _read_u16_str(raw, p)
        assert s_audio == "military", f"Unexpected audio_type {s_audio!r} on {lvl}"
        tail_12 = raw[p : p + 12]
        out_rows.append(
            _pack_str(lvl_name) + _pack_str(chain) + mid_49 +
            _pack_opt_str("att_military_infantry") + _pack_str(s_audio) + tail_12
        )
    assert len(out_rows) == 9
    return _emit_db(ver, out_rows, "fix_building_levels_barracks"), len(out_rows)


# --- Fix 6: MK1212 #16 Swapped Foot Zaffones portraits (High & Late) ---
ZAFFONES_FIX = {
    "mk_ven_t2_foot_zaffones": "ven Dismounted Zaffones High",
    "mk_ven_t3_foot_zaffones": "ven Dismounted Zaffones Late",
}


def build_fix_zaffones(comp_pack):
    raw = comp_pack["db\\unit_variants_tables\\unit_variants"]
    ver, count, pos = _parse_db_header(raw)
    assert ver == 4
    out_rows = []
    found = set()
    for _ in range(count):
        opt_faction, pos = _read_opt_str(raw, pos)
        name, pos = _read_u16_str(raw, pos)
        unit, pos = _read_u16_str(raw, pos)
        variant, pos = _read_u16_str(raw, pos)
        f8 = raw[pos : pos + 8]  # 2 x float32
        pos += 8
        unit_card, pos = _read_u16_str(raw, pos)
        if unit in ZAFFONES_FIX:
            new_card = ZAFFONES_FIX[unit]
            out_rows.append(
                _pack_opt_str(opt_faction) + _pack_str(name) + _pack_str(unit) +
                _pack_str(variant) + f8 + _pack_str(new_card)
            )
            found.add(unit)
    assert pos == len(raw), f"unit_variants schema mismatch: pos={pos} != len={len(raw)}"
    assert found == set(ZAFFONES_FIX.keys()), f"Missing Zaffones: {set(ZAFFONES_FIX) - found}"
    return _emit_db(ver, out_rows, "fix_zaffones_unit_variants"), len(out_rows)


# --- Fix 7: MK1212 #17 Seasonal Effects mapped to ALL 186 MK1212 mk_prov_* provinces ---
MED_ISLAND_FALLBACK = {
    "mk_prov_ajax": "att_prov_italia",        # Corsica (att_prov_mediterraneus_occidentalis)
    "mk_prov_caralis": "att_prov_italia",     # Sardinia
    "mk_prov_palma": "att_prov_italia",       # Balearic Islands
    "mk_prov_constantia": "att_prov_italia",  # Cyprus (att_prov_mediterraneus_orientalis)
    "mk_prov_gortyna": "att_prov_italia",     # Crete
    "mk_prov_rhodes": "att_prov_italia",      # Rhodes
}


def _parse_rtpj(raw):
    ver, count, pos = _parse_db_header(raw)
    assert ver == 0
    r2p = {}
    for _ in range(count):
        prov, pos = _read_u16_str(raw, pos)
        reg, pos = _read_u16_str(raw, pos)
        r2p[reg] = prov
    assert pos == len(raw), f"region_to_province_junctions EOF mismatch: {pos} != {len(raw)}"
    return r2p


def build_fix_seasonal_effects(data_pack, comp_pack):
    speb_raw = data_pack["db\\season_province_effect_bundles_tables\\season_province_effect_bundles"]
    ver, count, pos = _parse_db_header(speb_raw)
    assert ver == 1
    by_vprov = defaultdict(list)
    for _ in range(count):
        flag = speb_raw[pos]
        pos += 1
        bundle, pos = _read_u16_str(speb_raw, pos)
        prov, pos = _read_u16_str(speb_raw, pos)
        season, pos = _read_u16_str(speb_raw, pos)
        weight, unk = struct.unpack_from("<II", speb_raw, pos)
        pos += 8
        by_vprov[prov].append((flag, bundle, season, weight, unk))
    assert pos == len(speb_raw), f"season_province_effect_bundles EOF mismatch: {pos} != {len(speb_raw)}"

    v_r2p = _parse_rtpj(data_pack["db\\region_to_province_junctions_tables\\region_to_province_junctions"])
    m_r2p = _parse_rtpj(comp_pack["db\\region_to_province_junctions_tables\\region_to_province_junctions"])

    mk_to_v = defaultdict(Counter)
    for reg, mkp in m_r2p.items():
        if mkp.startswith("mk_prov_") and reg in v_r2p and v_r2p[reg] in by_vprov:
            mk_to_v[mkp][v_r2p[reg]] += 1

    all_mk_provs = sorted(p for p in set(m_r2p.values()) if p.startswith("mk_prov_"))
    out_rows = []
    for mkp in all_mk_provs:
        if mkp in mk_to_v:
            vprov = mk_to_v[mkp].most_common(1)[0][0]
        elif mkp in MED_ISLAND_FALLBACK:
            vprov = MED_ISLAND_FALLBACK[mkp]
        else:
            raise AssertionError(f"Unmapped MK1212 province for seasonal effects: {mkp}")
        tmpl = by_vprov[vprov]
        assert len(tmpl) == 12, f"Expected 12 seasonal rows for {vprov}, got {len(tmpl)}"
        for flag, bundle, season, weight, unk in tmpl:
            out_rows.append(
                struct.pack("<B", flag) + _pack_str(bundle) + _pack_str(mkp) +
                _pack_str(season) + struct.pack("<II", weight, unk)
            )
    assert len(all_mk_provs) == 186, f"Expected 186 mk_prov_* provinces, got {len(all_mk_provs)}"
    assert len(out_rows) == 186 * 12
    return _emit_db(ver, out_rows, "fix_season_province_effect_bundles"), len(all_mk_provs), len(out_rows)


# --- Fix 9: Unit required technology fixes (Ghurid T2 elephants & Khasa Khali, Lithuania T3 handgunners, Scandinavian T1 base units) ---
TECH_REMAP = {
    ("mk_ghu_t2_indian_elephants", "mk_east_military_centralized_army_structure"): "mk_east_military_furusiyya_manuals",
    ("mk_ghu_t2_khasa_khali",      "mk_east_military_centralized_army_structure"): "mk_east_military_furusiyya_manuals",
    ("mk_lit_t3_handgunners",      "mk_orth_military_provincial_military_administration"): "mk_barb_military_matchlock_design",
}
TECH_REMOVE = {
    # Basic T1 castle_1 / city_walled_1 units mistakenly gated behind T2 mk_west_military_lance_units
    ("mk_dan_t1_polearms",         "mk_west_military_lance_units"),
    ("mk_nor_t1_bondir_crossbows", "mk_west_military_lance_units"),
    ("mk_nor_t1_polearms",         "mk_west_military_lance_units"),
}


def build_fix_unit_tech_requirements(comp_pack):
    raw = comp_pack["db\\unit_required_technology_junctions_tables\\unit_required_technology_junctions"]
    ver, count, pos = _parse_db_header(raw)
    assert ver == 0
    rows = []
    remapped = 0
    removed = 0
    for _ in range(count):
        u, pos = _read_u16_str(raw, pos)
        t, pos = _read_u16_str(raw, pos)
        if (u, t) in TECH_REMOVE:
            removed += 1
            continue
        if (u, t) in TECH_REMAP:
            t = TECH_REMAP[(u, t)]
            remapped += 1
        rows.append(_pack_str(u) + _pack_str(t))
    assert pos == len(raw), f"unit_required_technology_junctions mismatch: {pos} != {len(raw)}"
    assert remapped == len(TECH_REMAP), f"Expected {len(TECH_REMAP)} tech remaps, got {remapped}"
    assert removed == len(TECH_REMOVE), f"Expected {len(TECH_REMOVE)} tech removals, got {removed}"
    return _emit_db(ver, rows, "fix_urtj"), remapped, removed


# --- Fix 12: Tune 2x-fast-research_1212AD.pack from +175% (2.75x) down to true +100% (2.0x) ---
def build_fix_fast_research_2x(res_pack):
    raw = res_pack["db\\effect_bundles_to_effects_junctions_tables\\cheat_effect_bundles_to_effects_junctions"]
    ver, cnt, pos = _parse_db_header(raw)
    assert ver == 2
    rows = []
    changed = 0
    for _ in range(cnt):
        b, pos = _read_u16_str(raw, pos)
        ef, pos = _read_u16_str(raw, pos)
        sc, pos = _read_u16_str(raw, pos)
        val = struct.unpack_from("<f", raw, pos)[0]; pos += 4
        st, pos = _read_opt_str(raw, pos)
        if ef == "att_effect_technology_research_points_mod" and abs(val - 175.0) < 0.01:
            val = 100.0  # Base 100% + 100% = true 2.0x research speed!
            changed += 1
        rows.append(_pack_str(b) + _pack_str(ef) + _pack_str(sc) + struct.pack("<f", val) + _pack_opt_str(st))
    assert pos == len(raw), f"fast_research EOF mismatch: {pos} != {len(raw)}"
    assert changed == 62, f"Expected 62 research rows tuned, got {changed}"
    return _emit_db(ver, rows, "fix_fast_research_2x"), changed


# --- Fix 4 (HRE Reform V +1 PO) + Fix 8 (Gun Foundry tooltip) + Fix 11 (Leaderless integrity bundle) ---
def build_fix_effects_and_bundles(data_pack, comp_pack, scr_pack):
    # Verify artillery_positive.png icon actually exists in data.pack
    assert "ui\\campaign ui\\effect_bundles\\artillery_positive.png" in data_pack, "Missing artillery_positive.png icon"

    # 1. Verify effects_tables (ver=1) exact schema on comp_pack
    raw_eff = comp_pack["db\\effects_tables\\effects"]
    ver_e, cnt_e, pos = _parse_db_header(raw_eff)
    assert ver_e == 1
    for _ in range(cnt_e):
        _, pos = _read_u16_str(raw_eff, pos)
        _, pos = _read_opt_str(raw_eff, pos)
        pos += 4  # priority (i32)
        _, pos = _read_opt_str(raw_eff, pos)
    assert pos == len(raw_eff), f"effects_tables schema mismatch: {pos} != {len(raw_eff)}"

    # Dummy effect for Gun Foundry tech tooltip (using real artillery_positive.png icon!)
    eff_row = (
        _pack_str("mk_ee_dummy_gun_foundry_unlocks") +
        _pack_opt_str("artillery_positive.png") +
        struct.pack("<i", 50) +
        _pack_opt_str("artillery_positive.png")
    )
    effects_bin = _emit_db(1, [eff_row], "fix_effects")

    # 2. Verify technology_effects_junction_tables (ver=0) exact schema on comp_pack
    raw_tej = comp_pack["db\\technology_effects_junction_tables\\technology_effects_junction"]
    ver_t, cnt_t, pos = _parse_db_header(raw_tej)
    assert ver_t == 0
    for _ in range(cnt_t):
        _, pos = _read_u16_str(raw_tej, pos)
        _, pos = _read_u16_str(raw_tej, pos)
        _, pos = _read_u16_str(raw_tej, pos)
        pos += 4  # float32 value
    assert pos == len(raw_tej), f"technology_effects_junction mismatch: {pos} != {len(raw_tej)}"

    gun_techs = [
        "mk_barb_military_gun_foundry",
        "mk_east_military_gun_foundry",
        "mk_noma_military_gun_foundry",
        "mk_orth_military_gun_foundry",
        "mk_west_military_gun_foundry",
    ]
    # Matches all 35+ vanilla/MK1212 non-numeric unlock effects: unseen scope + value 1.0!
    tej_rows = [
        _pack_str(t) + _pack_str("mk_ee_dummy_gun_foundry_unlocks") +
        _pack_str("faction_to_faction_own_unseen") + struct.pack("<f", 1.0)
        for t in gun_techs
    ]
    tej_bin = _emit_db(0, tej_rows, "fix_tej_gun_foundry")

    # 3. Verify effect_bundles_tables (ver=1) exact schema on scr_pack
    raw_eb = scr_pack["db\\effect_bundles_tables\\mkscript_effect_bundles"]
    ver_b, cnt_b, pos = _parse_db_header(raw_eb)
    assert ver_b == 1
    for _ in range(cnt_b):
        _, pos = _read_u16_str(raw_eb, pos)
        _, pos = _read_u16_str(raw_eb, pos)
        _, pos = _read_u16_str(raw_eb, pos)
        _, pos = _read_u16_str(raw_eb, pos)
        _, pos = _read_u16_str(raw_eb, pos)
    assert pos == len(raw_eb), f"effect_bundles schema mismatch: {pos} != {len(raw_eb)}"

    eb_row = (
        _pack_str("mk_ee_fix_leaderless_integrity") +
        _pack_str("Временное поддержание дисциплины до назначения нового полководца.") +
        _pack_str("Ожидание полководца") +
        _pack_str("morale_positive.png") +
        _pack_str("force")
    )
    eb_bin = _emit_db(1, [eb_row], "fix_effect_bundles")

    # 4. Verify effect_bundles_to_effects_junctions_tables (ver=2) exact schema on scr_pack
    raw_ebj = scr_pack["db\\effect_bundles_to_effects_junctions_tables\\mkscript_effect_bundles_to_effects_junctions"]
    ver_j, cnt_j, pos = _parse_db_header(raw_ebj)
    assert ver_j == 2
    for _ in range(cnt_j):
        _, pos = _read_u16_str(raw_ebj, pos)
        _, pos = _read_u16_str(raw_ebj, pos)
        _, pos = _read_u16_str(raw_ebj, pos)
        pos += 4
        _, pos = _read_opt_str(raw_ebj, pos)
    assert pos == len(raw_ebj), f"ebtej schema mismatch: {pos} != {len(raw_ebj)}"

    def pack_ebj(bundle, eff, scope, val, stage="start_turn_completed"):
        return _pack_str(bundle) + _pack_str(eff) + _pack_str(scope) + struct.pack("<f", val) + _pack_opt_str(stage)

    ebj_rows = [
        # Fix #5: HRE Reform V missing +1 Public Order
        pack_ebj("mk_effect_bundle_reform_5", "att_effect_public_order_events", "faction_to_province_own", 1.0),
        # Fix #34: Leaderless army/navy integrity protection (+100 while awaiting replacement general)
        pack_ebj("mk_ee_fix_leaderless_integrity", "att_effect_force_all_campaign_military_morale_factor_military_force", "army_to_army_own", 100.0),
        pack_ebj("mk_ee_fix_leaderless_integrity", "att_effect_force_all_campaign_military_morale_factor_military_force", "navy_to_navy_own", 100.0),
    ]
    ebj_bin = _emit_db(2, ebj_rows, "fix_ebtej")
    return effects_bin, tej_bin, eb_bin, ebj_bin


# --- Fix 10: MK1212 #21 Passive Timurid Invasion ---
def build_fix_timurids(scr_pack):
    raw = scr_pack["campaigns\\main_attila\\timurids\\timurid_invasion.lua"].decode("utf-8")

    # 1. Guard L56 precursor check against razed/abandoned regions (ATTILA-native null_interface check!)
    old_l56 = "if region:owning_faction():is_human() then"
    new_l56 = "if region and not region:is_null_interface() and region:owning_faction() and not region:owning_faction():is_null_interface() and region:owning_faction():is_human() then"
    assert old_l56 in raw, "Expected unguarded L56 owning_faction():is_human() check"
    txt = raw.replace(old_l56, new_l56, 1)

    # 2. Restore commented-out timurid_war trigger
    old_trig = '--cm:add_time_trigger("timurid_war", 0.1);'
    assert old_trig in txt, "Expected commented timurid_war trigger"
    txt = txt.replace(old_trig, 'cm:add_time_trigger("timurid_war", 0.1);', 1)

    # 3. Guard L196 war declaration against razed/abandoned regions & rebels (ATTILA-native null_interface check!)
    old_guard = "if region:owning_faction():name() ~= TIMURIDS_KEY and region:owning_faction():name() ~= TIMURIDS_KEY then"
    assert old_guard in txt, "Expected duplicated owning_faction check"
    new_guard = (
        "if region and not region:is_null_interface() and region:owning_faction() "
        "and not region:owning_faction():is_null_interface() "
        "and region:owning_faction():name() ~= TIMURIDS_KEY "
        'and region:owning_faction():name() ~= "rebels" then'
    )
    txt = txt.replace(old_guard, new_guard, 1)
    return txt.encode("utf-8")


# --- Fix 11: MK1212 #34 Leaderless army integrity CTD + pretender_crash_stopgap L82 bug ---
LEADERLESS_LUA_APPEND = """

----------------------------------------------------------------------------------------
-- MK1212 EE Bugfix Patch (#34): Leaderless army integrity <= 0 CTD protection
-- Prevents engine crash when an army loses its general outside its faction's turn
-- and hits <= 0 integrity before a replacement general is assigned.
-- Uses ATTILA-native API checks only (no Warhammer is_dead/is_abandoned!) and a
-- CQI cache to avoid end-turn latency.
----------------------------------------------------------------------------------------
MK_EE_LEADERLESS_BUNDLE = "mk_ee_fix_leaderless_integrity";
MK_EE_PROTECTED_FORCES = {};

local function Protect_Leaderless_For_Faction(faction)
	if not faction or faction:is_null_interface() then
		return;
	end
	if not faction:has_home_region() and faction:military_force_list():num_items() == 0 then
		return;
	end
	local mlist = faction:military_force_list();
	for j = 0, mlist:num_items() - 1 do
		local force = mlist:item_at(j);
		if force and not force:is_null_interface() and not force:has_garrison_residence() then
			local cqi = force:command_queue_index();
			if not force:has_general() then
				if not MK_EE_PROTECTED_FORCES[cqi] then
					cm:apply_effect_bundle_to_force(MK_EE_LEADERLESS_BUNDLE, cqi, 2);
					MK_EE_PROTECTED_FORCES[cqi] = true;
				end
			elseif MK_EE_PROTECTED_FORCES[cqi] then
				pcall(function()
					cm:remove_effect_bundle_from_force(MK_EE_LEADERLESS_BUNDLE, cqi);
				end);
				MK_EE_PROTECTED_FORCES[cqi] = nil;
			end
		end
	end
end

function Protect_Leaderless_Armies_Stopgap(opt_faction)
	pcall(function()
		if opt_faction then
			Protect_Leaderless_For_Faction(opt_faction);
			return;
		end
		local flist = cm:model():world():faction_list();
		for i = 0, flist:num_items() - 1 do
			Protect_Leaderless_For_Faction(flist:item_at(i));
		end
	end);
end
"""


def build_fix_pretender_and_leaderless(scr_pack):
    raw = scr_pack["campaigns\\main_attila\\pretender_crash_stopgap.lua"].decode("utf-8")
    # 1. Fix L82 < 0 -> > 0 bug
    old_l82 = "if faction_parent and (faction_parent:region_list():num_items() < 0 or faction_parent:military_force_list():num_items() < 0) then"
    new_l82 = "if faction_parent and (faction_parent:region_list():num_items() > 0 or faction_parent:military_force_list():num_items() > 0) then"
    assert old_l82 in raw, "Expected L82 < 0 bug in pretender_crash_stopgap.lua"
    txt = raw.replace(old_l82, new_l82, 1)

    # 2. Hook Protect_Leaderless_Armies_Stopgap on BattleCompleted (full scan) & startup (full scan),
    #    and per-faction scan on FactionTurnStart / FactionTurnEnd for zero end-turn lag!
    old_init = "\tCheck_Pretender_Factions_Stopgap();\nend"
    old_init_crlf = "\tCheck_Pretender_Factions_Stopgap();\r\nend"
    hook_code = (
        '\tcm:add_listener(\n'
        '\t\t"BattleCompleted_Leaderless_Stopgap",\n'
        '\t\t"BattleCompleted",\n'
        '\t\ttrue,\n'
        '\t\tfunction(context) Protect_Leaderless_Armies_Stopgap() end,\n'
        '\t\ttrue\n'
        '\t);\n\n'
        '\tCheck_Pretender_Factions_Stopgap();\n'
        '\tProtect_Leaderless_Armies_Stopgap();\n'
        'end'
    )
    if old_init_crlf in txt:
        txt = txt.replace(old_init_crlf, hook_code, 1)
    else:
        assert old_init in txt
        txt = txt.replace(old_init, hook_code, 1)

    for fn in ("FactionTurnStart_Stopgap", "FactionTurnEnd_Stopgap"):
        if f"function {fn}(context)\r\n" in txt:
            txt = txt.replace(
                f"function {fn}(context)\r\n",
                f"function {fn}(context)\r\n\tProtect_Leaderless_Armies_Stopgap(context:faction());\r\n",
                1,
            )
        else:
            assert f"function {fn}(context)\n" in txt
            txt = txt.replace(
                f"function {fn}(context)\n",
                f"function {fn}(context)\n\tProtect_Leaderless_Armies_Stopgap(context:faction());\n",
                1,
            )
    txt = txt + LEADERLESS_LUA_APPEND
    return txt.encode("utf-8")


# --- Fix 3 (Form Persia loc) + Fix 8 (Gun Foundry tooltip loc) + Fix 11 (Bundle loc) ---
def build_patch_loc():
    rows = [
        ("message_event_text_text_mk_event_persian_empire_formed_title", "Возрождение Персидской империи", 1),
        ("message_event_text_text_mk_event_persian_empire_formed_primary", "Персидская империя восстановлена!", 1),
        ("message_event_text_text_mk_event_persian_empire_formed_secondary",
         "После столетий раздробленности и чужеземного владычества древний трон Ирана вновь объединён под единой державой. От Загроса до Хорасана народы приветствуют возрождение Персидской империи.", 1),
        ("effects_description_mk_ee_dummy_gun_foundry_unlocks", "Открывает найм: Большая бомбарда, Мортира", 1),
        ("effect_bundles_localised_title_mk_ee_fix_leaderless_integrity", "Ожидание полководца", 1),
        ("effect_bundles_localised_description_mk_ee_fix_leaderless_integrity",
         "Временное поддержание дисциплины в армии без полководца до назначения нового командира.", 1),
    ]
    return build_loc(rows), len(rows)


def main():
    data = read_pfh4(PACK_DATA)
    comp = read_pfh4(PACK_COMP)
    scr = read_pfh4(PACK_SCRIPTS)
    earl = read_pfh4(PACK_EARL)
    res_p = read_pfh4(PACK_FAST_RESEARCH) if PACK_FAST_RESEARCH else None

    mk_entries = {}
    rbo_entries = {}

    # === PACK 2: RBO & Submods Balance/Fix Pack (!rbo_balance_bugfix_patch.pack) ===
    ele_bin, n_ele, n_lad, n_miss, n_royal, n_non_ldr = build_fix_elephants_and_missed_units(earl, comp)
    rbo_entries[f"db\\main_units_tables\\{FRAG_PREF_RBO}main_units"] = ele_bin
    print(
        f"[RBO Fix 1] main_units: {n_ele} elephants + {n_lad} tier-ladder + {n_miss} missed/garrison "
        f"+ {n_royal} royal bodyguards (world_leader_only=1, cap=1) + {n_non_ldr} Portugal T1 general restore "
        f"(total {n_ele + n_lad + n_miss + n_royal + n_non_ldr})"
    )

    lu_bin, n_lu = build_fix_elephants_land_units(earl)
    rbo_entries[f"db\\land_units_tables\\{FRAG_PREF_RBO}land_units"] = lu_bin
    print(f"[RBO Fix 1a] Forgotten Indian Elephants land_units aligned to RBO baseline: {n_lu} units")

    us_bin, n_us = build_fix_unit_sets(earl)
    rbo_entries[f"db\\unit_set_to_unit_junctions_tables\\{FRAG_PREF_RBO}unit_sets"] = us_bin
    print(f"[RBO Fix 1b] Missed elephant/camel unit_set links restored: {n_us} rows")

    if res_p is not None:
        res_bin, n_res = build_fix_fast_research_2x(res_p)
        rbo_entries["db\\effect_bundles_to_effects_junctions_tables\\cheat_effect_bundles_to_effects_junctions"] = res_bin
        print(f"[RBO Fix 12] Fast research tuned +175% (2.75x) -> +100% (true 2.0x): {n_res} factions")

    # === PACK 1: Pure MK 1212 AD Base Bugfix Pack (!mk1212_base_bugfix_patch.pack) ===
    bej_bin, n_bej = build_fix_construction_discounts(comp)
    mk_entries["db\\building_effects_junction_tables\\building_effects_junction"] = bej_bin
    print(f"[MK1212 Fix 2] Construction discounts (#1/#36) scope fixed: {n_bej} rows")

    bl_bin, n_bl = build_fix_barracks_limit(comp)
    mk_entries[f"db\\building_levels_tables\\{FRAG_PREF_MK}building_levels"] = bl_bin
    print(f"[MK1212 Fix 5] Ghurid/Arab/African barracks (#15/#35) limited to 1: {n_bl} rows")

    zaf_bin, n_zaf = build_fix_zaffones(comp)
    mk_entries[f"db\\unit_variants_tables\\{FRAG_PREF_MK}unit_variants"] = zaf_bin
    print(f"[MK1212 Fix 6] Foot Zaffones (#16) portraits fixed: {n_zaf} rows")

    speb_bin, n_provs, n_speb = build_fix_seasonal_effects(data, comp)
    mk_entries[f"db\\season_province_effect_bundles_tables\\{FRAG_PREF_MK}speb"] = speb_bin
    print(f"[MK1212 Fix 7] Seasonal effects (#17) mapped to {n_provs} MK1212 provinces: {n_speb} rows")

    urtj_bin, n_remap, n_rem = build_fix_unit_tech_requirements(comp)
    mk_entries["db\\unit_required_technology_junctions_tables\\unit_required_technology_junctions"] = urtj_bin
    print(f"[MK1212 Fix 9] Unit tech requirements fixed: {n_remap} remapped (Ghurids T2, Lithuania T3) + {n_rem} removed (Scandinavia T1)")

    eff_bin, tej_bin, eb_bin, ebj_bin = build_fix_effects_and_bundles(data, comp, scr)
    mk_entries[f"db\\effects_tables\\{FRAG_PREF_MK}effects"] = eff_bin
    mk_entries[f"db\\technology_effects_junction_tables\\{FRAG_PREF_MK}tej"] = tej_bin
    mk_entries[f"db\\effect_bundles_tables\\{FRAG_PREF_MK}eb"] = eb_bin
    mk_entries[f"db\\effect_bundles_to_effects_junctions_tables\\{FRAG_PREF_MK}ebtej"] = ebj_bin
    print("[MK1212 Fix 4/8/11] HRE Reform V +1 PO (#5), Gun Foundry tooltip (#18), Leaderless integrity bundle (#34) built")

    mk_entries["campaigns\\main_attila\\timurids\\timurid_invasion.lua"] = build_fix_timurids(scr)
    print("[MK1212 Fix 10] Timurid invasion (#21) timurid_war trigger & ATTILA null-owner guards restored")

    mk_entries["campaigns\\main_attila\\pretender_crash_stopgap.lua"] = build_fix_pretender_and_leaderless(scr)
    print("[MK1212 Fix 11] Leaderless army CTD protection (#34, ATTILA-native + CQI cache) + pretender L82 fix built")

    loc_bin, n_loc = build_patch_loc()
    mk_entries["text\\db\\mk1212_ee_bugfix_patch.loc"] = loc_bin
    print(f"[MK1212 Fix 3/8/11] Russian .loc built: {n_loc} keys")

    # Verify strict zero-overlap separation between the 2 packs!
    overlap = set(mk_entries) & set(rbo_entries)
    assert not overlap, f"Unexpected file overlap between MK1212 and RBO packs: {overlap}"

    write_pfh4(OUT_PACK_MK1212, mk_entries)
    write_pfh4(OUT_PACK_RBO, rbo_entries)
    print(f"Wrote {OUT_PACK_MK1212}: {len(mk_entries)} entries, {os.path.getsize(OUT_PACK_MK1212):,} bytes")
    print(f"Wrote {OUT_PACK_RBO}: {len(rbo_entries)} entries, {os.path.getsize(OUT_PACK_RBO):,} bytes")


if __name__ == "__main__":
    main()
