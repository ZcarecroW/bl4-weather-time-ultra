"""The weather file: recipes and the layers made from them, without the game.   python -I tests/test_pack.py"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pack"))
import build_pack  # noqa: E402
import recipes  # noqa: E402

RANGES = json.loads((ROOT / "pack" / "ranges.json").read_text(encoding="utf-8"))
IDS = {name: {"a": "1", "b": "2", "c": "3", "d": "4"} for name in (*recipes.SCALARS.values(), *recipes.VECTORS.values())}


def numbers(value: object, parts: int) -> list[float]:
    if isinstance(value, bool):
        return []
    if isinstance(value, tuple):
        return [n for item in (value if len(value) == 2 else value[:parts]) for n in numbers(item, parts)]
    return [float(value)]


class Pack(unittest.TestCase):
    def test_values_are_in_the_range_of_the_game(self) -> None:
        for recipe in recipes.ALL:
            for short, value in recipes.values_of(recipe).items():
                name = recipes.SCALARS.get(short) or recipes.VECTORS.get(short) or recipes.PROPERTIES[short][1]
                for number in numbers(value, 3):
                    if name in RANGES:
                        low, high = RANGES[name]
                        self.assertTrue(low - 1e-6 <= number <= high + 1e-6, (recipe.name, short, number, low, high))
                    else:
                        self.assertEqual(short, "sun_use_kelvin")

    def test_every_weather_states_everything_that_falls(self) -> None:
        need = {"rain", "wet", "snow", "sand", "pollen", "dry_lightning", "storm_lightning", "wind", "is_storm", "layer_id", "area1", "area3",
                "area4", "types", *recipes.NEUTRAL}
        for recipe in recipes.ALL:
            self.assertLessEqual(need, set(recipes.values_of(recipe)), recipe.name)
        self.assertEqual(len({r.name for r in recipes.ALL}), len(recipes.ALL))
        self.assertTrue(all(r.name.startswith("WTU_") and r.clouds in recipes.CLOUDS for r in recipes.ALL))

    def test_layers(self) -> None:
        for recipe in recipes.ALL:
            for length in (6730.0, 5730.0, 6740.0):
                layer = build_pack.layer(recipe, IDS, length)
                self.assertTrue(layer["bisweatherlayer"] and layer["defaultweatherlayer"] == "None")
                times = [float(key["keytime"]) for key in layer["keys"] if "keytime" in key]
                self.assertEqual(times, sorted(set(times)))
                self.assertTrue(all(0 < time < length for time in times))
                self.assertEqual(sum("cloudscapedata" in key for key in layer["keys"]), 1)
                stated = {p["id"] for p in layer["overridepropertyparameters"]}
                for key in layer["keys"]:         # whatever changes over the day has a value for the whole day too
                    self.assertLessEqual({p["id"] for p in key.get("overridepropertyparameters", [])}, stated)
                sound = layer.get("weatherstate", {}).get("statename")
                self.assertEqual(sound, build_pack.SOUND.get(recipe.carrier))

    def test_the_evening_does_not_flash(self) -> None:
        """Sunlight goes down before the game swaps sun and moon at 5220 s, and comes back after 6590 s."""
        for recipe in recipes.ALL:
            for key in build_pack.layer(recipe, IDS, 6730.0)["keys"]:
                for item in key.get("overridepropertyparameters", []):
                    if item["id"].endswith("SunLight_Intensity") and 5220 <= float(key["keytime"]) <= 6590:
                        self.assertLess(float(item["data"]), 100, recipe.name)
        self.assertFalse(any("sun_colour" in recipe.values for recipe in recipes.ALL))

    def test_the_glow_of_the_sun_is_out_while_sun_and_moon_change_places(self) -> None:
        """It is a brightness of its own, and the eye of the game has opened by then."""
        for recipe in recipes.ALL:
            layer = build_pack.layer(recipe, IDS, 6730.0)
            for name in ("DirectionalInscatteringLuminance", "SunLight_BloomScale"):
                points = [(float(key["keytime"]), item["data"]) for key in layer["keys"] if "keytime" in key for item in key.get("overridepropertyparameters", [])
                          if item["id"].endswith(name)]
                fixed = [item["data"] for item in layer["overridepropertyparameters"] if item["id"].endswith(name)] if not points else []
                for at, data in [*points, *((5150.0, data) for data in fixed)]:
                    bright = max(float(data[part]) for part in "rgb") if isinstance(data, dict) else float(data)
                    if 5080 <= at <= 5225 or 6580 <= at <= 6620:
                        self.assertLessEqual(bright, 0.1, (recipe.name, name, at))

    def test_nothing_stays_behind_on_a_map_that_does_not_state_it(self) -> None:
        """A value that the map's own sky never mentions would never be set back: such a map gets the weather without it."""
        def base(*shorts: str) -> dict:
            return {"overridepropertyparameters": [{"id": "WorldTimeOfDay" + recipes.PROPERTIES[short][1]} for short in shorts]}
        sky = {"baselayers": [{"layername": name, **base("halo", "sun_size"), "keys": [base("ozone")] if i else [base("ozone", "distance")]}
                              for i, name in enumerate(build_pack.UNDER["ToD_Harmonica"])]}
        fresh = build_pack.stated("ToD_Harmonica", sky)
        self.assertEqual(fresh, {"halo", "sun_size", "ozone"}, "only what every one of them states")
        for recipe in recipes.ALL:
            layer = build_pack.layer(recipe, IDS, 5730.0, fresh)
            ids = {item["id"] for part in (layer, *layer["keys"]) for item in part.get("overridepropertyparameters", [])}
            for short in recipes.FRESH - fresh:
                self.assertNotIn("WorldTimeOfDay" + recipes.PROPERTIES[short][1], ids, recipe.name)
        with self.assertRaises(SystemExit):
            build_pack.stated("ToD_Harp_P", sky)
        self.assertEqual(set(build_pack.UNDER), set(build_pack.CYCLES))

    def test_every_new_weather_uses_more_than_colours(self) -> None:
        """The glow, the height of the clouds, the second fog, the high air ...: at least three of them, each time others."""
        used = {recipe.name: frozenset(recipe.values) & recipes.FRESH for recipe in recipes.NEW}
        self.assertEqual([name for name, fresh in used.items() if len(fresh) < 3 and name.removeprefix("WTU_") in recipes.DEPTH], [])
        self.assertGreater(len(set(used.values())), 60)
        self.assertEqual(recipes.FRESH - frozenset().union(*used.values()), frozenset())

    def test_one_list_of_ids_for_all_skies(self) -> None:
        """Every weather is complete on every map, and nothing is guessed: another id or another collection stops the build."""
        names = [*recipes.SCALARS.values(), *recipes.VECTORS.values()]
        world = {"parametercollection": "MPC", "allowedscalarparameters": [{"parametername": name, "id": IDS[name]} for name in names]}
        short = {"parametercollection": "MPC", "allowedscalarparameters": [{"parametername": names[0], "id": IDS[names[0]]}]}
        self.assertEqual(build_pack.ids_of(world, {"DLC": short}), IDS)
        other = {"parametercollection": "MPC", "allowedscalarparameters": [{"parametername": names[0], "id": {"a": "9"}}]}
        for wrong in ({"DLC": {**short, "parametercollection": "another one"}}, {"DLC": other}):
            with self.assertRaises(SystemExit):
                build_pack.ids_of(world, wrong)
        with self.assertRaises(SystemExit):
            build_pack.ids_of(short, {})
        for recipe in recipes.ALL:
            stated = {p["parametername"] for key in ("overridescalarparameters", "overridevectorparameters") for p in build_pack.layer(recipe, IDS, 6730.0).get(key, [])}
            values = recipes.values_of(recipe)
            self.assertEqual(stated, {name for table in (recipes.SCALARS, recipes.VECTORS) for short, name in table.items() if short in values}, recipe.name)

    def test_only_assets_of_the_base_game(self) -> None:
        self.assertTrue(all(path.startswith("Asset'/Game/Common/Weather/") for path in recipes.CLOUDS.values()))


if __name__ == "__main__":
    unittest.main()
