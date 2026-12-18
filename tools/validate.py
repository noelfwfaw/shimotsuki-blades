"""Static validation of the addon's data files against SlashBlade: Resharped 1.21.1 codecs."""
import json
import os
import re
import sys
import zipfile

from PIL import Image

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PROJECT)
RES = os.path.join(PROJECT, "src", "main", "resources")
NS = "shimotsuki"

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


RL = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")

SLASH_ARTS = {
    "slashblade:none", "slashblade:judgement_cut", "slashblade:sakura_end", "slashblade:void_slash",
    "slashblade:circle_slash", "slashblade:drive_vertical", "slashblade:drive_horizontal",
    "slashblade:wave_edge", "slashblade:piercing",
    "shimotsuki:hyourin_requiem",
    "shimotsuki:shimotsuki_mai",
}
SWORD_TYPES = {"none", "edgefragment", "broken", "enchanted", "bewitched", "fierceredge",
               "noscabbard", "sealed", "unbreakable", "souleeater"}
CARRY_TYPES = {"none", "default", "pso2", "ninja", "katana", "rninja"}
SPECIAL_EFFECTS = {"slashblade:wither_edge"}

# vanilla / slashblade items referenced by recipes
KNOWN_ITEMS = {
    "minecraft:iron_ingot", "minecraft:netherite_ingot", "minecraft:diamond", "minecraft:gold_ingot",
    "slashblade:slashblade", "slashblade:slashblade_wood", "slashblade:slashblade_bamboo",
    "slashblade:slashblade_silverbamboo", "slashblade:slashblade_white", "slashblade:proudsoul",
    "slashblade:proudsoul_tiny", "slashblade:proudsoul_ingot", "slashblade:proudsoul_sphere",
    "slashblade:proudsoul_crystal", "slashblade:proudsoul_trapezohedron",
}

blade_dir = os.path.join(RES, "data", NS, "slashblade", "named_blades")
recipe_dir = os.path.join(RES, "data", NS, "recipe")
lang_dir = os.path.join(RES, "assets", NS, "lang")

zh = json.load(open(os.path.join(lang_dir, "zh_cn.json"), encoding="utf-8"))
en = json.load(open(os.path.join(lang_dir, "en_us.json"), encoding="utf-8"))

# ---------------------------------------------------------------- blade definitions
blades = {}
for fn in sorted(os.listdir(blade_dir)):
    if not fn.endswith(".json"):
        continue
    path = os.path.join(blade_dir, fn)
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        err(f"{fn}: invalid JSON: {e}")
        continue
    bid = f"{NS}:{fn[:-5]}"
    blades[bid] = doc
    if not isinstance(doc.get("name"), str) or not RL.match(doc["name"]):
        err(f"{fn}: 'name' missing or not a ResourceLocation")
    elif doc["name"] != bid:
        err(f"{fn}: name '{doc['name']}' does not match registry id '{bid}'")
    props = doc.get("properties")
    if not isinstance(props, dict):
        err(f"{fn}: missing 'properties'")
        continue
    if "attack_base" in props and not isinstance(props["attack_base"], (int, float)):
        err(f"{fn}: attack_base must be a number")
    if "max_damage" in props and not isinstance(props["max_damage"], int):
        err(f"{fn}: max_damage must be an int")
    if "slash_art" in props and props["slash_art"] not in SLASH_ARTS:
        err(f"{fn}: unknown slash_art {props['slash_art']}")
    for st in props.get("sword_type", []):
        if st.lower() not in SWORD_TYPES:
            err(f"{fn}: unknown sword_type {st}")
    for se in props.get("special_effects", []):
        if se not in SPECIAL_EFFECTS and not se.startswith(NS + ":"):
            err(f"{fn}: unknown special_effect {se}")
    for k in props:
        if k not in {"root_combo", "slash_art", "attack_base", "max_damage", "sword_type",
                     "special_effects", "unbreakable", "destructable"}:
            err(f"{fn}: unknown properties key '{k}'")
    render = doc.get("render")
    if not isinstance(render, dict):
        err(f"{fn}: missing 'render'")
    else:
        for key in ("model", "texture"):
            rl = render.get(key)
            if not isinstance(rl, str) or not RL.match(rl):
                err(f"{fn}: render.{key} invalid")
                continue
            nsp, p = rl.split(":", 1)
            if nsp != NS:
                err(f"{fn}: render.{key} should live in namespace {NS}")
            full = os.path.join(RES, "assets", nsp, p)
            if not os.path.exists(full):
                err(f"{fn}: render.{key} file missing: assets/{nsp}/{p}")
        if "summon_sword_color" in render and not isinstance(render["summon_sword_color"], int):
            err(f"{fn}: summon_sword_color must be an int")
        if "carry_type" in render and render["carry_type"] not in CARRY_TYPES:
            err(f"{fn}: unknown carry_type {render['carry_type']}")
        for k in render:
            if k not in {"texture", "model", "summon_sword_color", "color_inverse", "carry_type",
                         "first_person_offset"}:
                err(f"{fn}: unknown render key '{k}'")
    for ench in doc.get("enchantments", []):
        if not isinstance(ench, dict) or not RL.match(str(ench.get("id", ""))):
            err(f"{fn}: bad enchantment entry {ench}")
        if not isinstance(ench.get("lvl", 1), int):
            err(f"{fn}: enchantment lvl must be int")
    for k in doc:
        if k not in {"item", "name", "render", "properties", "enchantments", "creativeGroup"}:
            err(f"{fn}: unknown top-level key '{k}'")
    _ns, _p = doc["name"].split(":", 1)
    key = f"item.{_ns}.{_p}"
    for lang_name, table in (("zh_cn", zh), ("en_us", en)):
        if key not in table:
            err(f"{fn}: missing {lang_name} translation '{key}'")
    for se in props.get("special_effects", []):
        if se.startswith(NS + ":"):
            sns, sp = se.split(":", 1)
            skey = f"se.{sns}.{sp}"
            for lang_name, table in (("zh_cn", zh), ("en_us", en)):
                if skey not in table:
                    err(f"{fn}: missing {lang_name} translation '{skey}'")
    if isinstance(props.get("slash_art"), str) and props["slash_art"].startswith(NS + ":"):
        ans, ap = props["slash_art"].split(":", 1)
        akey = f"slash_art.{ans}.{ap}"
        for lang_name, table in (("zh_cn", zh), ("en_us", en)):
            if akey not in table:
                err(f"{fn}: missing {lang_name} translation '{akey}'")

# ---------------------------------------------------------------- recipes
recipes = {}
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
    key = doc.get("key")
    if not isinstance(pattern, list) or not (1 <= len(pattern) <= 3):
        err(f"{fn}: pattern must be 1..3 rows")
        continue
    if any(len(row) != len(pattern[0]) or len(row) > 3 for row in pattern):
        err(f"{fn}: pattern rows must have equal length <= 3")
    used = set("".join(pattern)) - {" "}
    if used != set(key or {}):
        err(f"{fn}: pattern symbols {sorted(used)} do not match key map {sorted((key or {}).keys())}")
    for sym, ing in (key or {}).items():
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
                err(f"{fn}: unknown item '{ing['item']}'")
        else:
            err(f"{fn}: ingredient for '{sym}' has neither item nor type")
    res = doc.get("result")
    if not isinstance(res, dict) or res.get("id") != "slashblade:slashblade" or res.get("count", 1) != 1:
        err(f"{fn}: result should be {{'id': 'slashblade:slashblade', 'count': 1}}")
    for k in doc:
        if k not in {"type", "blade", "category", "key", "pattern", "result", "group", "show_notification"}:
            err(f"{fn}: unknown recipe key '{k}'")

for bid in blades:
    if not any(r.get("blade") == bid for r in recipes.values()):
        warn(f"{bid}: no crafting recipe")

# ---------------------------------------------------------------- OBJ + textures
for fn in sorted(os.listdir(os.path.dirname(blade_dir))):
    pass

model_dir = os.path.join(RES, "assets", NS, "model", "named", "shimotsuki")
for fn in sorted(os.listdir(model_dir)):
    full = os.path.join(model_dir, fn)
    if fn.endswith(".png"):
        try:
            im = Image.open(full)
            im.load()
            if im.width % 16 or im.height % 16:
                warn(f"{fn}: texture size {im.size} is not a multiple of 16")
        except Exception as e:  # noqa: BLE001
            err(f"{fn}: unreadable PNG: {e}")
    elif fn.endswith(".obj"):
        V = VT = VN = 0
        faces = 0
        max_vt = max_vn = 0
        xs, ys, zs = [], [], []
        for ln, line in enumerate(open(full, encoding="utf-8"), 1):
            p = line.split()
            if not p:
                continue
            if p[0] == "v":
                V += 1
                xs.append(float(p[1])); ys.append(float(p[2])); zs.append(float(p[3]))
            elif p[0] == "vt":
                VT += 1
                u, v = float(p[1]), float(p[2])
                if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
                    err(f"{fn}:{ln}: vt out of range ({u}, {v})")
            elif p[0] == "vn":
                VN += 1
            elif p[0] == "f":
                faces += 1
                toks = p[1:]
                if len(toks) != 3:
                    err(f"{fn}:{ln}: face is not a triangle ({len(toks)} verts)")
                for tok in toks:
                    parts = tok.split("/")
                    if len(parts) != 3:
                        err(f"{fn}:{ln}: face token '{tok}' is not v/vt/vn")
                        continue
                    vi, ti, ni = (int(x) for x in parts)
                    if not (1 <= vi <= V and 1 <= ti <= VT and 1 <= ni <= VN):
                        err(f"{fn}:{ln}: index out of range in '{tok}'")
        if faces == 0:
            err(f"{fn}: no faces")
        print(f"OBJ {fn}: v={V} vt={VT} vn={VN} tris={faces} "
              f"bbox x[{min(xs):.1f},{max(xs):.1f}] y[{min(ys):.1f},{max(ys):.1f}] z[{min(zs):.1f},{max(zs):.1f}]")

# ---------------------------------------------------------------- mods.toml / pack.mcmeta
try:
    import tomllib
    with open(os.path.join(RES, "META-INF", "neoforge.mods.toml"), "rb") as f:
        toml = tomllib.load(f)
    mods = toml.get("mods", [])
    if not mods or mods[0].get("modId") != NS:
        err("neoforge.mods.toml: first [[mods]] must declare modId shimotsuki")
    deps = {d["modId"]: d for d in toml.get("dependencies", {}).get(NS, [])}
    for need in ("neoforge", "minecraft", "slashblade"):
        if need not in deps:
            err(f"neoforge.mods.toml: missing dependency '{need}'")
        elif deps[need].get("type") != "required":
            err(f"neoforge.mods.toml: dependency '{need}' should be required")
    print("mods.toml OK:", mods[0].get("displayName"), "| deps:", {k: v.get("versionRange") for k, v in deps.items()})
except ImportError:
    warn("tomllib unavailable, skipped toml check")

meta = json.load(open(os.path.join(RES, "pack.mcmeta"), encoding="utf-8"))
if "pack" not in meta or "pack_format" not in meta["pack"]:
    err("pack.mcmeta: missing pack.pack_format")

# ---------------------------------------------------------------- jar contents (if built)
jar_path = os.path.join(PROJECT, "dist", "shimotsuki-blades-1.0.0.jar")
if not os.path.exists(jar_path):
    jar_path = os.path.join(ROOT, "dist", "shimotsuki-blades-1.0.0.jar")
if os.path.exists(jar_path):
    with zipfile.ZipFile(jar_path) as z:
        names = set(z.namelist())
        for req in ("META-INF/neoforge.mods.toml", "pack.mcmeta", "com/shimotsuki/blades/ShimotsukiBlades.class"):
            if req not in names:
                err(f"jar: missing {req}")
        if any(n.startswith("net/neoforged/fml/common/Mod.class") for n in names):
            err("jar: compile-time stub annotation leaked into the jar")
        if any("DevVerify" in n for n in names):
            err("jar: temporary dev probe leaked into the jar")
        for req in ("com/shimotsuki/blades/registry/ShimotsukiSlashArts.class",
                    "com/shimotsuki/blades/registry/ShimotsukiComboStates.class"):
            if req not in names:
                err(f"jar: missing {req}")
        for base, _d, files in os.walk(RES):
            for fn in files:
                arc = os.path.relpath(os.path.join(base, fn), RES).replace(os.sep, "/")
                if arc not in names:
                    err(f"jar: resource {arc} not packaged")
    print(f"jar OK: {jar_path} ({len(names)} entries)")

print()
print(f"blades: {len(blades)}  recipes: {len(recipes)}")
for w in warnings:
    print("WARN ", w)
for e in errors:
    print("ERROR", e)
print("RESULT:", "PASS" if not errors else f"FAIL ({len(errors)} errors)")
sys.exit(1 if errors else 0)
