#!/usr/bin/env python3
"""Static validator for a SlashBlade: Resharped addon project (1.21.1 / NeoForge).

Usage:
    python validate_addon.py [project_root]

Checks:
  - data/<modid>/slashblade/named_blades/*.json   (codec fields, enums, resource refs, lang keys)
  - data/<modid>/recipe/*.json                    (shaped_blade: pattern/key consistency, refs)
  - assets/<modid>/lang/{zh_cn,en_us}.json        (blade / SA / SE keys)
  - assets/<modid>/model/**                       (texture PNG readable, OBJ indices & UV range)
  - dist/ or build/libs/ jar                      (contains resources + classes, no dev leftovers)
Requires: Pillow for PNG checks (optional: skip PNG decode if missing).
"""
import json
import os
import re
import sys
import zipfile

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None

PROJECT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
RES = os.path.join(PROJECT, "src", "main", "resources")

RL = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")

BUILTIN_SLASH_ARTS = {
    "slashblade:none", "slashblade:judgement_cut", "slashblade:sakura_end", "slashblade:void_slash",
    "slashblade:circle_slash", "slashblade:drive_vertical", "slashblade:drive_horizontal",
    "slashblade:wave_edge", "slashblade:piercing",
}
BUILTIN_SE = {"slashblade:wither_edge"}
SWORD_TYPES = {"none", "edgefragment", "broken", "enchanted", "bewitched", "fierceredge",
               "noscabbard", "sealed", "unbreakable", "souleeater"}
CARRY_TYPES = {"none", "default", "pso2", "ninja", "katana", "rninja"}
KNOWN_ITEMS = {
    "minecraft:iron_ingot", "minecraft:netherite_ingot", "minecraft:diamond", "minecraft:gold_ingot",
    "slashblade:slashblade", "slashblade:slashblade_wood", "slashblade:slashblade_bamboo",
    "slashblade:slashblade_silverbamboo", "slashblade:slashblade_white", "slashblade:proudsoul",
    "slashblade:proudsoul_tiny", "slashblade:proudsoul_ingot", "slashblade:proudsoul_sphere",
    "slashblade:proudsoul_crystal", "slashblade:proudsoul_trapezohedron",
}

errors, warnings = [], []


def err(m):
    errors.append(m)


def warn(m):
    warnings.append(m)


def detect_modid():
    gp = os.path.join(PROJECT, "gradle.properties")
    if os.path.exists(gp):
        for line in open(gp, encoding="utf-8"):
            m = re.match(r"^\s*mod_id\s*=\s*(\S+)", line)
            if m:
                return m.group(1).strip()
    toml = os.path.join(RES, "META-INF", "neoforge.mods.toml")
    if os.path.exists(toml):
        m = re.search(r'modId\s*=\s*"([^"]+)"', open(toml, encoding="utf-8").read())
        if m:
            return m.group(1)
    err("cannot detect modid (gradle.properties mod_id= / neoforge.mods.toml)")
    return None


MODID = detect_modid()
if not MODID:
    print("FAIL: modid not found")
    sys.exit(1)

blade_dir = os.path.join(RES, "data", MODID, "slashblade", "named_blades")
recipe_dir = os.path.join(RES, "data", MODID, "recipe")
lang_dir = os.path.join(RES, "assets", MODID, "lang")


def load_lang(name):
    p = os.path.join(lang_dir, name)
    if not os.path.exists(p):
        err(f"missing lang file assets/{MODID}/lang/{name}")
        return {}
    return json.load(open(p, encoding="utf-8"))


zh = load_lang("zh_cn.json")
en = load_lang("en_us.json")

# ---------------------------------------------------------------- blade definitions
blades = {}
if not os.path.isdir(blade_dir):
    warn(f"no named_blades directory: {blade_dir}")
else:
    for fn in sorted(os.listdir(blade_dir)):
        if not fn.endswith(".json"):
            continue
        path = os.path.join(blade_dir, fn)
        try:
            doc = json.load(open(path, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            err(f"{fn}: invalid JSON: {e}")
            continue
        bid = f"{MODID}:{fn[:-5]}"
        blades[bid] = doc
        if not isinstance(doc.get("name"), str) or not RL.match(doc["name"]):
            err(f"{fn}: 'name' missing or not a ResourceLocation")
        elif doc["name"] != bid:
            err(f"{fn}: name '{doc['name']}' != registry id '{bid}'")
        props = doc.get("properties")
        if not isinstance(props, dict):
            err(f"{fn}: missing 'properties'")
            props = {}
        if "attack_base" in props and not isinstance(props["attack_base"], (int, float)):
            err(f"{fn}: attack_base must be a number")
        if "max_damage" in props and not isinstance(props["max_damage"], int):
            err(f"{fn}: max_damage must be an int")
        sa = props.get("slash_art")
        if sa is not None:
            if not RL.match(str(sa)):
                err(f"{fn}: slash_art is not a ResourceLocation")
            elif sa not in BUILTIN_SLASH_ARTS and not sa.startswith(MODID + ":"):
                err(f"{fn}: unknown slash_art '{sa}' (not a builtin, not {MODID}:*)")
        for st in props.get("sword_type", []):
            if st.lower() not in SWORD_TYPES:
                err(f"{fn}: unknown sword_type {st}")
        for se in props.get("special_effects", []):
            if se not in BUILTIN_SE and not se.startswith(MODID + ":"):
                warn(f"{fn}: special_effect '{se}' not builtin and not in {MODID} namespace")
        for k in props:
            if k not in {"root_combo", "slash_art", "attack_base", "max_damage", "sword_type",
                         "special_effects", "unbreakable", "destructable"}:
                err(f"{fn}: unknown properties key '{k}'")
        render = doc.get("render")
        if not isinstance(render, dict):
            err(f"{fn}: missing 'render'")
            render = {}
        for key in ("model", "texture"):
            rl = render.get(key)
            if not isinstance(rl, str) or not RL.match(rl):
                err(f"{fn}: render.{key} invalid")
                continue
            nsp, p = rl.split(":", 1)
            full = os.path.join(RES, "assets", nsp, p)
            if not os.path.exists(full):
                err(f"{fn}: render.{key} file missing: assets/{nsp}/{p}")
        if "carry_type" in render and render["carry_type"] not in CARRY_TYPES:
            err(f"{fn}: unknown carry_type {render['carry_type']}")
        for k in render:
            if k not in {"texture", "model", "summon_sword_color", "color_inverse", "carry_type",
                         "first_person_offset"}:
                err(f"{fn}: unknown render key '{k}'")
        for ench in doc.get("enchantments", []):
            if not isinstance(ench, dict) or not RL.match(str(ench.get("id", ""))):
                err(f"{fn}: bad enchantment entry {ench}")
        for k in doc:
            if k not in {"item", "name", "render", "properties", "enchantments", "creativeGroup"}:
                err(f"{fn}: unknown top-level key '{k}'")
        ns, pth = bid.split(":", 1)
        key = f"item.{ns}.{pth}"
        for lang_name, table in (("zh_cn", zh), ("en_us", en)):
            if key not in table:
                err(f"{fn}: missing {lang_name} translation '{key}'")
        for se in props.get("special_effects", []):
            if se.startswith(MODID + ":"):
                sns, sp = se.split(":", 1)
                skey = f"se.{sns}.{sp}"
                for lang_name, table in (("zh_cn", zh), ("en_us", en)):
                    if skey not in table:
                        err(f"{fn}: missing {lang_name} translation '{skey}'")
        if isinstance(props.get("slash_art"), str) and props["slash_art"].startswith(MODID + ":"):
            ans, ap = props["slash_art"].split(":", 1)
            akey = f"slash_art.{ans}.{ap}"
            for lang_name, table in (("zh_cn", zh), ("en_us", en)):
                if akey not in table:
                    err(f"{fn}: missing {lang_name} translation '{akey}'")

# ---------------------------------------------------------------- recipes
recipes = {}
if os.path.isdir(recipe_dir):
    for fn in sorted(os.listdir(recipe_dir)):
        if not fn.endswith(".json"):
            continue
        path = os.path.join(recipe_dir, fn)
        try:
            doc = json.load(open(path, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            err(f"{fn}: invalid JSON: {e}")
            continue
        recipes[fn] = doc
        if doc.get("type") != "slashblade:shaped_blade":
            err(f"{fn}: type must be slashblade:shaped_blade")
        if doc.get("blade") not in blades:
            err(f"{fn}: blade '{doc.get('blade')}' has no definition")
        if doc.get("category") not in {"building", "redstone", "equipment", "misc"}:
            err(f"{fn}: bad category {doc.get('category')}")
        pattern = doc.get("pattern")
        key = doc.get("key") or {}
        if not isinstance(pattern, list) or not (1 <= len(pattern) <= 3):
            err(f"{fn}: pattern must be 1..3 rows")
            continue
        if any(len(row) != len(pattern[0]) or len(row) > 3 for row in pattern):
            err(f"{fn}: pattern rows must have equal length <= 3")
        used = set("".join(pattern)) - {" "}
        if used != set(key):
            err(f"{fn}: pattern symbols {sorted(used)} != key map {sorted(key)}")
        for sym, ing in key.items():
            if "type" in ing:
                if ing["type"] != "slashblade:blade":
                    err(f"{fn}: unsupported ingredient type {ing['type']}")
                if ing.get("items") != ["slashblade:slashblade"]:
                    err(f"{fn}: blade ingredient must list slashblade:slashblade")
                req = ing.get("request", {})
                for k in req:
                    if k not in {"name", "proud_soul", "kill", "refine", "enchantments", "sword_type"}:
                        err(f"{fn}: unknown request key '{k}'")
                if "name" in req and req["name"] not in blades:
                    err(f"{fn}: request name '{req['name']}' has no definition")
            elif "item" in ing:
                if ing["item"] not in KNOWN_ITEMS:
                    warn(f"{fn}: item '{ing['item']}' not in known list")
            else:
                err(f"{fn}: ingredient for '{sym}' has neither item nor type")
        res = doc.get("result")
        if not isinstance(res, dict) or res.get("id") != "slashblade:slashblade":
            err(f"{fn}: result should be {{'id': 'slashblade:slashblade', 'count': 1}}")
for bid in blades:
    if not any(r.get("blade") == bid for r in recipes.values()):
        warn(f"{bid}: no crafting recipe")

# ---------------------------------------------------------------- resources
asset_root = os.path.join(RES, "assets", MODID)
if os.path.isdir(asset_root):
    for base, _dirs, files in os.walk(asset_root):
        for fn in files:
            full = os.path.join(base, fn)
            if fn.endswith(".png"):
                if Image is not None:
                    try:
                        im = Image.open(full)
                        im.load()
                    except Exception as e:  # noqa: BLE001
                        err(f"{os.path.relpath(full, RES)}: unreadable PNG: {e}")
            elif fn.endswith(".obj"):
                V = VT = VN = 0
                faces = 0
                for ln, line in enumerate(open(full, encoding="utf-8", errors="ignore"), 1):
                    p = line.split()
                    if not p:
                        continue
                    if p[0] == "v":
                        V += 1
                    elif p[0] == "vt":
                        VT += 1
                        u, v = float(p[1]), float(p[2])
                        if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
                            err(f"{fn}:{ln}: vt out of range")
                    elif p[0] == "vn":
                        VN += 1
                    elif p[0] == "f":
                        faces += 1
                        for tok in p[1:]:
                            parts = tok.split("/")
                            if len(parts) != 3:
                                err(f"{fn}:{ln}: face token '{tok}' is not v/vt/vn")
                                continue
                            vi, ti, ni = (int(x) for x in parts)
                            if not (1 <= vi <= V and 1 <= ti <= VT and 1 <= ni <= VN):
                                err(f"{fn}:{ln}: index out of range in '{tok}'")
                if faces == 0:
                    err(f"{fn}: no faces")

# ---------------------------------------------------------------- jar
jar_candidates = []
for d in (os.path.join(PROJECT, "dist"), os.path.join(PROJECT, "build", "libs")):
    if os.path.isdir(d):
        jar_candidates += [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".jar")]
for jp in jar_candidates:
    with zipfile.ZipFile(jp) as z:
        names = set(z.namelist())
        for req in (f"META-INF/neoforge.mods.toml", "pack.mcmeta"):
            if req not in names:
                err(f"jar {os.path.basename(jp)}: missing {req}")
        if any("DevVerify" in n for n in names):
            err(f"jar {os.path.basename(jp)}: temporary dev probe leaked into jar")
        for base, _d, files in os.walk(RES):
            for fn in files:
                arc = os.path.relpath(os.path.join(base, fn), RES).replace(os.sep, "/")
                if arc not in names:
                    err(f"jar {os.path.basename(jp)}: resource {arc} not packaged")

print(f"modid={MODID} blades={len(blades)} recipes={len(recipes)}")
for w in warnings:
    print("WARN ", w)
for e in errors:
    print("ERROR", e)
print("RESULT:", "PASS" if not errors else f"FAIL ({len(errors)} errors)")
sys.exit(1 if errors else 0)
