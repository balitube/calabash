"""Render the item index and crafting diagrams for the static Wiki."""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent.parent / "src/main"
ASSETS = SOURCE / "resources/assets/calabash"

INDEX = (
    "calabash_seeds mysterious_calabash_seeds calabash_vine wild_calabash",
    "calabash small_calabash golden_calabash small_golden_calabash dried_calabash dried_small_calabash calabash_fiber golden_calabash_pulp dried_bamboo",
    "calabash_pith golden_calabash_pith talisman_desk swallow_nest",
    "red_dried_calabash calabash_lantern small_calabash_lantern calabash_birdhouse dried_bamboo",
    "calabash_flask hulusi",
    "sealing_calabash quelling_calabash cloud_calabash realm_calabash realm_echo",
    "calabash_puppet_spawn_egg_new swallow_spawn_egg_new",
    "villager_spawn_egg",
)

ALIASES = {
    "small_calabash": "item/fresh_calabash",
    "calabash_fiber": "item/calabash_pulp",
    "realm_echo": "item/realm_calabash",
    "calabash_vine": "block/calabash_vine_fruiting",
    "calabash_pith": "block/calabash_pith",
    "golden_calabash_pith": "block/golden_calabash_pith",
    "talisman_desk": "block/talisman_desk_top",
    "small_calabashes": "item/fresh_calabash",
    "calabash_pith_materials": "item/calabash_pulp",
}

VANILLA = {
    "wooden_buttons": "block/oak_planks",
    "planks": "block/oak_planks",
    "red": "item/red_dye",
    **{key: f"item/{key}" for key in (
        "paper", "ink_sac", "string", "ender_pearl", "ender_eye", "feather",
        "compass", "villager_spawn_egg", "bamboo",
    )},
    "torch": "block/torch",
}

LABELS = {
    "en": ("en_us", "Shapeless", "Talisman Desk", "Removed recipe", "Gold Nugget"),
    "ja": ("ja_jp", "不定形", "護符の机", "削除されたレシピ", "金塊"),
    "zh-hans": ("zh_cn", "无序合成", "画符台", "已移除配方", "金粒"),
    "zh-hant": ("zh_tw", "無序合成", "畫符台", "已移除配方", "金粒"),
}

TALISMANS = {
    "sealing_calabash": ("ender_pearl", "dried_small_calabash"),
    "quelling_calabash": ("ender_eye", "dried_calabash"),
    "cloud_calabash": ("feather", "dried_calabash"),
    "realm_calabash": ("compass", "dried_calabash"),
}


def icon(key):
    return f'<img class="wiki-icon" src="images/items/{key}.png" alt="" loading="lazy">'


def key_of(ingredient):
    if isinstance(ingredient, list):
        ingredient = ingredient[0]
    return ingredient.split(":")[-1].split("/")[-1]


def recipe_data(name):
    if name == "historic_golden_calabash_pith":
        # The original recipe, before golden pith became a separate item.
        inputs = ["gold_nugget"] * 4 + ["calabash_pith"] + ["gold_nugget"] * 4
        return inputs, "golden_calabash_pith", 1, "crafting_shaped"
    if name.startswith("draw_"):
        output = name.removeprefix("draw_")
        material, gourd = TALISMANS[output]
        return [material, "ink_sac", gourd], output, 1, "talisman"
    data = json.loads((SOURCE / "modern/data/calabash/recipe" / f"{name}.json").read_text(encoding="utf-8"))
    result = data["result"]
    kind = data["type"].split(":")[-1]
    if kind == "crafting_shaped":
        rows = [row.ljust(3) for row in data["pattern"]]
        inputs = [data["key"].get(symbol) for symbol in "".join(rows)]
    elif kind == "crafting_shapeless":
        inputs = data["ingredients"]
    elif kind == "smoking":
        inputs = [data["ingredient"]]
    else:
        raise ValueError(f"Unsupported Wiki recipe: {name} ({kind})")
    return [key_of(value) if value else None for value in inputs], key_of(result["id"]), result.get("count", 1), kind


def decorate(body, language):
    locale, shapeless, talisman, removed_recipe, gold_nugget = LABELS[language]
    names = json.loads((ASSETS / "lang" / f"{locale}.json").read_text(encoding="utf-8"))
    vanilla_names = json.loads((ROOT / "vanilla-items.json").read_text(encoding="utf-8"))[language]
    vanilla_names["gold_nugget"] = gold_nugget

    def label(key):
        return escape(vanilla_names.get(key) or names.get(f"item.calabash.{key}")
                      or names.get(f"block.calabash.{key}") or key.replace("_", " "), quote=True)

    def slot(key, count=1):
        if not key:
            return '<span class="recipe-slot" aria-hidden="true"></span>'
        name = label(key)
        amount = f'<b>{count}</b>' if count > 1 else ""
        return (f'<span class="recipe-slot" title="{name}" role="img" aria-label="{name} ×{count}">'
                f'{icon(key)}{amount}</span>')

    def card(name, removed=False):
        inputs, result, count, kind = recipe_data(name)
        crafting = kind in {"crafting_shaped", "crafting_shapeless"}
        if crafting:
            inputs += [None] * (9 - len(inputs))
        grid = "".join(slot(key) for key in inputs)
        if kind == "smoking":
            grid += '<img class="smoker-flame" src="images/smoker-flame.png" alt="">'
        tag = removed_recipe if removed else {
            "crafting_shapeless": shapeless, "talisman": talisman, "smoking": vanilla_names["smoker"],
        }.get(kind)
        badge = f'<small class="recipe-badge">{escape(tag)}</small>' if kind == "crafting_shapeless" and tag else ""
        mode = f'<small>{escape(tag)}</small>' if tag and not badge else ""
        classes = "recipe-card recipe-removed" if removed else "recipe-card"
        flow = "recipe-flow crafting-flow" if crafting else "recipe-flow"
        return (f'<figure class="{classes}"><figcaption>{label(result)}{mode}</figcaption>'
                f'<div class="{flow}">{badge}<div class="recipe-grid {kind}">{grid}</div>'
                f'<span class="recipe-arrow" aria-hidden="true"></span>{slot(result, count)}</div></figure>')

    def recipes(match):
        return '<div class="recipes">' + "".join(card(name, match[1] is not None) for name in match[2].split()) + "</div>"

    def item_rows(match):
        row = iter(INDEX)

        def add_icons(cell):
            keys = next(row).split()
            # Separators inside parentheses belong to the label.
            labels = re.split(r"(?:、|, )(?![^()（）]*[)）])", cell[2])
            if len(labels) != len(keys):
                raise ValueError(f"Item index mismatch in {language}: {labels}")
            return cell[1] + "".join(f'<span class="wiki-item">{icon(key)}{name}</span>'
                                     for key, name in zip(keys, labels)) + "</td></tr>"

        return re.sub(r"(<tr><td>[^<]+</td><td>)(.*?)</td></tr>", add_icons, match[0])

    body = re.sub(r'(<h2 id="items">.*?</table>)', item_rows, body, flags=re.S)
    body = body.replace("<!-- removed-item: baked_calabash_pulp -->",
                        f'<span class="wiki-item">{icon("baked_calabash_pulp")}{label("baked_calabash_pulp")}</span>')
    return re.sub(r"<!-- (removed-)?recipes: ([a-z0-9_ ]+) -->", recipes, body)
