"""The weather file: recipes and the layers made from them, without the game.   python -I tests/test_pack.py"""

import json
import re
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
            ends = [(short, end) for short, value in recipes.all_of(recipe).items() for end in ((value.low, value.high) if isinstance(value, recipes.Swing) else (value,))]
            for short, value in ends:
                name = recipes.SCALARS.get(short) or recipes.VECTORS.get(short) or recipes.PROPERTIES[short][1]
                for number in numbers(value, 3):
                    if name in RANGES:
                        low, high = RANGES[name]
                        low = recipes.OFF if short == "types" else low                  # less than nothing: on purpose, the game cuts it off
                        self.assertTrue(low - 1e-6 <= number <= high + 1e-6, (recipe.name, short, number, low, high))
                    else:
                        self.assertEqual(short, "sun_use_kelvin")

    def test_never_more_falls_than_in_the_heaviest_weather_of_the_game(self) -> None:
        """Rain, snow, dust and pollen are clouds of particles, each with a system of its own. The sum of what falls at one
        moment, each in parts of the most the game itself uses, by day and by night and at both ends of a swing. Its own maximum is Global_BLOODRAIN: rain
        1.0 and sand 1.0 of 1.5, together 1.67 (read from its tables on 2026-12-31)."""
        def parts(value: object, moment: tuple[int, bool]) -> float:
            half, high = moment
            if isinstance(value, recipes.Swing):
                value = value.high if high != value.later else value.low
            return float(value[half] if recipes.is_pair(value) else value)

        for recipe in recipes.ALL:
            values = recipes.all_of(recipe)
            for moment in ((0, False), (0, True), (1, False), (1, True)):
                load = sum(parts(values[name], moment) / RANGES[recipes.SCALARS[name]][1] for name in ("rain", "snow", "sand", "pollen"))
                self.assertLessEqual(load, 1.67, (recipe.name, moment))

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
        """At 5180.1 s the lamp of the sun jumps to the place of the moon and at 6584 s back. What it throws on level ground may fall as fast as it
        likes, but never leap up, on any map: not every sky of the game makes the lamp black for that moment."""
        import math
        for recipe in recipes.ALL:
            layer = build_pack.layer(recipe, IDS, 6730.0)
            power, turn, tilt = (self.curve(layer, name) for name in ("SunLight_Intensity", "_SunlightRotation", "_SunlightZenithOffset"))
            self.assertEqual((bool(turn), bool(tilt)), (bool(power), bool(power)), (recipe.name, "whoever says how bright the lamp is also says where it stands"))
            if not power:
                continue

            def light(at: float) -> float:
                a, b, c = (build_pack._at(points, None, at) for points in (turn, tilt, power))  # noqa: B023 - used at once
                return c * max(0.0, math.sin(math.radians(a)) * math.cos(math.radians(b)))
            for begin, end in ((5080.0, 5240.0), (6525.0, 6600.0)):
                steps = [light(begin + i * 0.1) for i in range(int((end - begin) * 10))]
                self.assertLess(max(b - a for a, b in zip(steps, steps[2:])), 12.0, (recipe.name, begin))
        self.assertFalse(any("sun_colour" in recipe.values for recipe in recipes.ALL))

    def test_the_sun_never_runs_around_the_world(self) -> None:
        """Harmonica counts the degrees of its sun from -355, the cove stands at -208.8 all day."""
        def sky(cycle: str, *points: tuple[float, float]) -> dict:
            keys = [{"keytime": str(at), "overridepropertyparameters": [{"id": "WorldTimeOfDay_SunlightRotation", "data": str(turn)}]} for at, turn in points]
            return {"baselayers": [{"layername": build_pack.UNDER[cycle][0], "keys": keys}]}
        cases = {("ToD_Harmonica", 5730.0 / 6730.0): ((0.0, -355.0), (6544.0, 43.0)), ("ToD_Viola_P", 1.0): ((0.0, -208.8),), ("ToD_Banjo", 1.0): build_pack.low_sun(90.0)}
        recipe = next(recipe for recipe in recipes.ALL if recipe.name == "WTU_GoldenHour")
        for (cycle, stretch), points in cases.items():
            turns = build_pack.whole_turns(cycle, sky(cycle, *points), stretch)
            ours = self.curve(build_pack.layer(recipe, IDS, 6730.0 * stretch, turns=turns), "_SunlightRotation")
            for at in (300, 1500, 2300, 2900, 3600, 5000, 5400, 5970, 6500):
                self.assertLess(abs(build_pack._at(ours, None, at * stretch) - build_pack._at(list(points), None, at * stretch)), 200, (cycle, at))
        self.assertEqual(build_pack.whole_turns("ToD_Banjo", sky("ToD_Banjo", *build_pack.low_sun(90.0)), 1.0), (0.0, 0.0))

    def test_no_large_sun_without_its_dimming(self) -> None:
        """Four maps never state the colour of the disc, so it is left out there. Then the sun keeps its usual size."""
        without = recipes.FRESH - {"disc_colour"}
        for recipe in recipes.ALL:
            for fresh in (recipes.FRESH, without):
                layer = build_pack.layer(recipe, IDS, 6730.0, fresh)
                size = max((value for _at, value in self.curve(layer, "SunLight_LightSourceAngle")), default=0.0)
                size = max([size, *(float(item["data"]) for item in layer["overridepropertyparameters"] if item["id"].endswith("SunLight_LightSourceAngle"))])
                dim = next((max(float(item["data"][part]) for part in "rgb") for item in layer["overridepropertyparameters"] if item["id"].endswith("AtmosphereSunDiskColorScale")), 1.0)
                self.assertTrue(size < 3.0 or dim < 0.12 * (size / 10.0) ** 2, (recipe.name, size, dim))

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

    # --- since 0.17: a low sun, breathing weathers, light in real units
    @staticmethod
    def curve(layer: dict, name: str) -> list[tuple[float, float]]:
        """One value over the day; of a colour the brightest part."""
        found = []
        for key in layer["keys"]:
            for kind in ("overridescalarparameters", "overridevectorparameters", "overridepropertyparameters"):
                for item in key.get(kind, []):
                    if item.get("parametername", item["id"] if isinstance(item["id"], str) else "").endswith(name):
                        data = item.get("defaultvalue", item.get("data"))
                        found.append((float(key["keytime"]), max(float(data[part]) for part in "rgb") if isinstance(data, dict) else float(data)))
        return found

    def test_the_low_sun(self) -> None:
        """It rises and sets like the sun of the game, stands where one can see it in between, never jumps, and leaves the night alone."""
        lows = {recipe.values["sun_low"] for recipe in recipes.ALL if "sun_low" in recipe.values}
        self.assertGreater(len(lows), 8)
        for low in lows:
            turns = build_pack.low_sun(low)
            self.assertEqual([at for at, _turn in turns], sorted({at for at, _turn in turns}))
            self.assertEqual(turns[-8:], build_pack.NIGHTFALL)
            for (at, turn), (then, other) in zip(turns, turns[1:]):
                if (at, then) not in ((5180.0, 5180.1), (6583.9, 6584.0)):                            # there the light becomes the moon, in the dark
                    self.assertLess(abs(other - turn) / (then - at), 0.45, "degrees a second")
            day = [turn for at, turn in turns if 400 < at < 2400 or 2814 <= at < 5000]
            self.assertTrue(all(low - 0.1 <= min(turn, 180 - turn) <= low + 2.1 for turn in day), low)
        for recipe in recipes.ALL:
            layer = build_pack.layer(recipe, IDS, 6730.0)
            if "sun_low" not in recipe.values:
                self.assertIn(self.curve(layer, "_SunlightRotation"), ([], [(at, turn) for at, turn in build_pack.low_sun(90.0)]))

    def test_weathers_breathe_and_never_flicker(self) -> None:
        """Whatever swings: evenly, all in the same time, and what lights the picture by a limited amount. Three changes a second and more can harm
        people with photosensitive epilepsy; at sixty-fold speed it is one in three seconds."""
        moving = [recipe for recipe in recipes.ALL if any(isinstance(value, recipes.Swing) for value in recipe.values.values())]
        self.assertGreater(len(moving), 80)
        self.assertGreater(recipes.BREATH / 60.0, 1.0)
        director = (ROOT / "src" / "weather_time_ultra" / "director.py").read_text(encoding="utf-8")
        fastest = float(re.search(r"^GENTLE_SCRUB = ([\d.]+)", director, re.M)[1]) * 450.0 / recipes.BREATH
        self.assertLess(fastest, 3.0, "changes in a second while rewinding")
        catalog = (ROOT / "src" / "weather_time_ultra" / "catalog.py").read_text(encoding="utf-8")
        named = set(re.search(r'GLIMMERS = frozenset\("WTU_" \+ name for name in """(.*?)"""', catalog, re.S)[1].split())
        lit = {"sky_tint", "fog", "fog_shine", "fog_glow", "aurora", "sun_shafts", "sky_sphere", "halo"}
        self.assertEqual(named, {recipe.name[4:] for recipe in moving if any(short in lit and isinstance(value, recipes.Swing) for short, value in recipe.values.items())})
        light = {"sky_tint", "sun_power", "moon_power", "sky_power", "exposure", "sun_kelvin", "gain", "contrast", "saturation"}
        for recipe in moving:
            for short, value in recipe.values.items():
                if not isinstance(value, recipes.Swing):
                    continue
                self.assertNotIn(short, light - {"sky_tint"}, recipe.name)
                if short == "sky_tint":           # the hue wanders, the brightness hardly
                    for low, high in zip(value.low, value.high) if build_pack.is_pair(value.low) else ((value.low, value.high),):
                        a, b = (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in (low, high))
                        self.assertLess(max(a, b) / min(a, b), 1.75, (recipe.name, low, high))
            layer = build_pack.layer(recipe, IDS, 6730.0)
            self.assertLess(len(layer["keys"]), 110, recipe.name)
            short = next(short for short, value in recipe.values.items() if isinstance(value, recipes.Swing))
            points = self.curve(layer, recipes.SCALARS.get(short) or recipes.VECTORS.get(short) or recipes.PROPERTIES[short][1])
            self.assertGreater(min(b - a for (a, _), (b, _) in zip(points, points[1:])), 4.0)
            self.assertLess(abs(points[0][1] - points[-1][1]), 0.35 * max(value for _at, value in points) + 0.01, "midnight is no jump")

    def test_the_two_ends_of_a_swing_are_reached(self) -> None:
        recipe = next(recipe for recipe in recipes.ALL if recipe.name == "WTU_Sleet")
        layer = build_pack.layer(recipe, IDS, 6730.0)
        rain, snow = self.curve(layer, "Rain_Intensity"), self.curve(layer, "Snow Intensity")
        self.assertEqual({value for _at, value in rain}, {0.35, 0.75})
        self.assertEqual([at for at, _value in rain], [at for at, _value in snow], "the same keys")
        self.assertTrue(all((a == 0.35) == (b == 0.9) for (_x, a), (_y, b) in zip(rain, snow)), "one comes when the other goes")
        slow = build_pack.layer(recipe, IDS, 6730.0, breath=2 * recipes.BREATH)
        self.assertLess(len(slow["keys"]), 0.6 * len(layer["keys"]))

    def test_what_shines_by_day_has_a_weak_sun(self) -> None:
        """Northern lights, stars and glowing fog have the same strength at all times. Beside the sun of an ordinary day (9,000 lux) nobody sees them."""
        for recipe in recipes.NEW:
            values = recipes.values_of(recipe)

            def by_day(short: str, usual: float) -> float:
                value = values.get(short, usual)  # noqa: B023 - used at once
                return max(value[0]) if build_pack.is_pair(value) and isinstance(value[0], tuple) else value[0] if build_pack.is_pair(value) else value
            if by_day("aurora", 0.0) >= 3.0 or by_day("sky_sphere", 0.0) > 5.0 or by_day("fog_shine", 0.0) > 0.0:
                self.assertLessEqual(by_day("sun_power", 9000.0), 3000.0, recipe.name)
                self.assertLess(by_day("moon_power", 1256.0), 0.3 * by_day("sun_power", 9000.0), recipe.name)

    def test_the_drawing_takes_every_weather(self) -> None:
        """pack/look.py: numbers and nothing else for the renderer, and the light of the night is the night's."""
        import math

        import look
        for recipe in recipes.ALL:
            layer = look.curves(build_pack.layer(recipe, IDS, 6730.0))
            for at in (300.0, 2607.0, 5970.0):
                values = look.moment({}, layer, at, recipe.clouds)
                self.assertTrue(all(math.isfinite(part) for value in values.values() for part in (value if isinstance(value, (list, tuple)) else (value,))), recipe.name)
                if "sun_low" in recipe.values:    # in the evening half of the drawing's sky by day, and where the moon stands by night
                    self.assertGreater(values["sun"][2], 0.15 if at != 5970.0 else 0.4, (recipe.name, at))
        self.assertLessEqual(set(recipes.CLOUDS), set(look.COVER))

    def test_every_new_weather_uses_more_than_colours(self) -> None:
        """The glow, the height of the clouds, the second fog, the high air ...: at least three of them, each time others."""
        used = {recipe.name: frozenset(recipes.values_of(recipe)) & recipes.FRESH - frozenset(recipes.CARED) | frozenset(recipe.values) & frozenset(recipes.CARED) for recipe in recipes.NEW}
        self.assertEqual([name for name, fresh in used.items() if len(fresh) < 3 and name.removeprefix("WTU_") in recipes.DEPTH], [])
        self.assertGreater(len(set(used.values())), 60)
        self.assertEqual(recipes.FRESH - frozenset().union(*used.values()), frozenset({"below_on"}), "the switch for the light from below stands in every weather")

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
