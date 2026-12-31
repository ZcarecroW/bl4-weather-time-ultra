"""Weather & Time Ultra: weather and time of day for the whole co-op session of Borderlands 4.

Only the host needs the mod. Time and vanilla weathers reach every player through the game itself; the brand-new weathers need the
optional weather file on each PC that should draw them, everybody else sees the closest vanilla weather.
"""

from __future__ import annotations

import time
from typing import Any

import unrealsdk
from mods_base import ButtonOption, EInputEvent, Mod, build_mod, command, deregister_mod, get_ordered_mod_list, get_pc, hook, keybind
from unrealsdk import logging
from unrealsdk.hooks import Type
from unrealsdk.unreal import BoundFunction, UObject, WrappedStruct

from . import canvas, carry_over, leaving, settings
from .director import Director
from .game import in_the_game, weather_files
from .helpers import attempt, failed, guarded, problems
from .story_book import BOOK
from .window import Window

__version__: str
LIVELY, HURRIED, CALM = 0.012, 0.03, 0.047        # seconds between two turns: with the window open or a hand on the clock; while snow comes or goes
#                                                  on the ground; and else. A little less than one, two and three frames at 60 fps: exactly 1/60 would
#                                                  miss every other frame
SELDOM = 0.09                                    # between two looks at the window's key, once the SDK has shown that its keys work


def notice(text: str) -> None:
    if not mod.is_enabled:
        return                                    # no turn will come that takes it away again
    if window.is_open:
        window.say(text)
        return
    pc = get_pc(possibly_loading=True)
    if pc is not None and pc.Pawn is not None:
        canvas.notice(pc, text, 3.5)


director = Director(notice)
window = Window(director, lambda: take_out(), lambda: str(mod.version))


class _Turn:
    next_at = 0.0
    keys_at = 0.0
    keys_every = HURRIED * 0.9                    # every calm turn, every other lively one
    key_was_down = True
    greeted = False
    menu = ""                                     # the language the SDK's menu was translated to
    gone_at = 0.0                                 # the mod has been taken out; at this moment its last words go too
    care_at, care_errors = 0.0, 0                 # see aftercare
    spent, worst, since = 0.0, 0.0, 0.0           # what the mod costs, in seconds


# --- keys: only the window has one by default ----------------------------------------------------------------------------------------
def open_the_window() -> None:
    if _Turn.gone_at:
        return                                    # the last words name what has to be deleted by hand: nothing takes their place
    if director.ready:
        window.open(get_pc(), time.perf_counter(), tuple(bind.key for bind in OPENERS))
    else:
        attempt("language", director.speak)
        notice(director.status())


def _by_the_sdk() -> None:
    """The SDK has noticed the key: so _read_keys is only the net below it from now on. Asking for that key was half of what the mod costs in play."""
    _Turn.keys_every = SELDOM
    open_the_window()


OPENERS = [
    keybind("Open the window", "F2", _by_the_sdk, description="Weather, stories, lottery and time."),
    keybind("Open the window (controller)", None, _by_the_sdk, description="For example Gamepad_Special_Left."),
]


def _wish(action: Any) -> Any:
    """Everything the player asks for happens in the next turn, after the mod has looked at the world."""
    return lambda *_: director.wishes.append(action)


def _reset() -> None:
    """From the SDK's menu: there may be no world to look at first, or the mod is switched off. Then it counts at once, for the next start."""
    director.wishes.append(director.reset) if director.ready else attempt("back to normal", director.reset)


def _rule(question: Any) -> Any:
    """A wish that may push something else aside. A key is no place for a question: the message says what gave way."""
    return _wish(lambda: director.wish(question(director.rules)))


def _step(way: int) -> Any:
    return lambda rules: rules.weather(look) if (look := director.next_look(way)) else None


_keys: dict[str, Any] = {}
_is_down: list[Any] = []                          # the function that knows it, or None when it cannot be had this way


def _key(name: Any) -> Any:
    """The game's word for a key, None for what cannot be one. Belongs to the mod, not to a map: it can be kept."""
    if not isinstance(name, str):
        return None                               # no key is set; or something odd, from a settings file or another mod
    if (word := _keys.get(name)) is None and carry_over.is_key(name):
        word = _keys[name] = unrealsdk.make_struct("Key", KeyName=name)
    return word


def _tried_out(pc: Any) -> Any:
    function = unrealsdk.find_class("PlayerController")._find("IsInputKeyDown")
    BoundFunction(function, pc)(_key("F2"))       # once, before the whole window relies on it
    return function


def _reader(pc: Any) -> Any:
    """Tells whether a key is down. Good for this turn only. Finding the function costs the SDK a walk through 437 fields of the controller, so it is
    done once per game: it belongs to a class of the engine itself, which stays."""
    if not _is_down:
        _is_down.append(attempt("find the question for a key", _tried_out, pc))
    is_down = BoundFunction(_is_down[0], pc) if _is_down[0] is not None else pc.IsInputKeyDown
    return lambda key: (word := _key(key)) is not None and bool(is_down(word))


def _scrub(way: int) -> Any:
    def change(event: EInputEvent) -> None:
        if event == EInputEvent.IE_Pressed:
            director.scrub(way)
        elif event == EInputEvent.IE_Released:
            director.scrub(0)
    return change


SCRUB_KEYS = [
    keybind("Rewind time (hold)", None, _scrub(-1), event_filter=None),
    keybind("Fast forward time (hold)", None, _scrub(1), event_filter=None),
]
KEYS = [
    *OPENERS,
    keybind("Freeze time / let it run", None, _wish(lambda: director.toggle_freeze())),
    *SCRUB_KEYS,
    keybind("Day / night", None, _rule(lambda rules: rules.time(director.other_half()))),
    keybind("Next weather", None, _rule(_step(1))),
    keybind("Previous weather", None, _rule(_step(-1))),
    keybind("Surprise me", None, _rule(lambda rules: rules.surprise())),
    keybind("The game's own weather", None, _rule(lambda rules: rules.free())),
    keybind("Tell a story", None, _rule(lambda rules: rules.story())),
    *(keybind(f"Favourite {place + 1}", None, _rule(lambda rules, place=place: rules.weather(settings.favourite(place)))) for place in range(4)),
    *(keybind(f"Save as favourite {place + 1}", None, _wish(lambda place=place: director.keep_favourite(place))) for place in range(4)),
]
KEY_WORDS = ("open", "open_pad", "freeze", "rewind", "forward", "day_night", "next", "previous", "surprise", "free", "story",
             *["favourite"] * 4, *["keep"] * 4)


# --- the SDK's mod menu --------------------------------------------------------------------------------------------------------------
BUTTONS = {
    "where": ButtonOption("Everything else", description="Everything is in the mod's own window: press its key while you play (F2)."),
    "reset": ButtonOption("Everything back to normal", on_press=lambda *_: _reset()),
    "remove": ButtonOption("Yes, delete everything of this mod", on_press=lambda *_: take_out()),
}


def _call(shown: Any, name: str, about: str | None = None) -> None:
    shown.display_name = shown.description_title = name
    if about is not None:
        shown.description = about


def translate_the_menu() -> None:
    """The names in the SDK's menu in the player's language. The settings file knows the options by their other name, which stays."""
    t = director.t
    for option in (settings.language, settings.messages, settings.ask_first, settings.resume):
        key = settings.SPOKEN[option.identifier]
        _call(option, t(key), t(key + ".about"))
    _call(BUTTONS["where"], t("tab.settings"), t("menu.about"))
    _call(BUTTONS["reset"], t("menu.reset"), t("start.reset.about"))
    _call(BUTTONS["remove"], t("menu.remove"), t("remove.about"))
    for option in mod.options:
        if option.identifier == settings.REMOVE:
            _call(option, t("remove"), t("remove.about"))
    for i, (bind, key) in enumerate(zip(KEYS, KEY_WORDS, strict=True)):
        _call(bind, t("key." + key, (i - len(KEYS)) % 4 + 1) if key in ("favourite", "keep") else t("key." + key))


# --- taking the mod out ----------------------------------------------------------------------------------------------------------------
def take_out() -> None:
    """Everything goes: first what the mod changed in the game, then its files. The last words stay a moment, then the mod is gone."""
    if _Turn.gone_at:
        return
    _Turn.gone_at = time.perf_counter() + 12.0
    attempt("close the window", window.close)
    attempt("leave the game as it was", director.leave, time.perf_counter())
    settings_file, mod.settings_file = mod.settings_file, None       # from here on nobody writes it again
    files = leaving.traces(settings_file, __file__, weather_files())
    left = leaving.delete(files)
    for file in files:
        logging.info(f"[wtu] {'STILL THERE, please delete it after closing the game' if file in left else 'deleted'}: {in_the_game(file)}")
    names = [file.name for file in left] + ([folder] if (folder := leaving.unpacked(__file__)) else [])
    text = director.t("gone.but", ", ".join(names)) if names else director.t("gone")
    logging.info(f"[wtu] {text}")
    pc = get_pc(possibly_loading=True)
    if mod.is_enabled and pc is not None and pc.Pawn is not None:
        attempt("the last words", canvas.notice, pc, text, 11.0)
    else:
        _say_goodbye()                            # switched off: no turn will come any more


def _say_goodbye() -> None:
    attempt("clear the notice", canvas.clear_notice)
    deregister_mod(mod)


# --- "it does not work": what the mod knows about itself ------------------------------------------------------------------------------
def rivals() -> dict[str, list[str]]:
    """Other enabled mods that use the same keys: the usual reason why a key seems dead."""
    ours = {bind.key for bind in KEYS if bind.key}
    found: dict[str, list[str]] = {}
    for other in get_ordered_mod_list():
        if other is mod or not other.is_enabled:
            continue
        for bind in other.keybinds:
            if bind.key in ours:
                found.setdefault(str(bind.key), []).append(str(other.name))
    return found


def report() -> list[str]:
    world, clock = director.world, director.clock
    where = f"{'host' if world.host else 'guest: only the host controls weather and time'}, {director.world.guests} guests"
    now = attempt("read the clock", lambda: world.time)
    lines = [
        f"Weather & Time Ultra {mod.version}, {'on' if mod.is_enabled else 'SWITCHED OFF in the mod menu'}",
        f"key for the window: {', '.join(str(bind.key) for bind in OPENERS if bind.key) or 'none'}",
        f"world: {where if director.ready or world.sky else 'none yet (title screen, loading, or no body)'}",
        f"sky: {world.sky or '-'}, here: {director.place[1] or '-'}, base sky: {world.base or 'the own one'}",
        f"clock: {clock.mode}, time {f'{now:.4f}' if now is not None else '-'}, frozen at {clock.frozen_at}",
        f"weather: {director.status()}",
        f"stories: {len(settings.told_stories())} of {len(BOOK)} may begin by themselves, {'on' if settings.stories_on.value else 'switched off'}",
        f"quiet stretches: {'on' if settings.quiet_on.value else 'off'}, now {director.lull or '-'}",
        f"weather file: {'not found' if not director.file else 'OF ANOTHER VERSION, please copy the one of this version over it' if director.old_file else 'found'}",
        f"friends without it: {attempt('ask what friends see', director.for_friends, otherwise='-')}",
        f"ground: {attempt('look at the ground', director.ground_says, otherwise='-')}",
        f"language: {director.t.language} (the game: {director.game_language}, setting: {settings.language.value})",
        f"cost: {1000 * _Turn.spent / max(time.perf_counter() - _Turn.since, 1.0):.2f} ms of each second, {1000 * _Turn.worst:.1f} ms in "
        "the worst frame",
    ]
    lines += [f"settings taken over: {line}" for line in mod.carried]
    lines += [f"file of this mod: {in_the_game(file)}" for file in leaving.traces(mod.settings_file, __file__, weather_files())]
    for region in attempt("read the regions", world.regions, otherwise=[]):
        slot = director.keeper.slots.get(region.key)
        lines.append(f"  {region.base}: shows {region.shown or '-'}, asked for {slot.asked if slot is not None and slot.asked else '-'}")
    if world.lent and not mod.is_enabled:
        lines.append(f"  {len(world.lent)} regions are not loaded now: they get their own sky back as soon as they are")
    lines += [f"key {key} is also used by: {', '.join(names)}" for key, names in attempt("compare keys", rivals, otherwise={}).items()]
    lines += [f"not shown by the game, so not asked for at the moment: {layer} ({sky})" for sky, layer in sorted(director.keeper.refused)]
    lines += [f"PROBLEM {text}" for text in problems.values()] or ["no problems so far"]
    return lines


@command("wtu", description="Weather & Time Ultra: shows what the mod sees and what went wrong.")
def show_report(_args: Any) -> None:
    for line in report():
        logging.info(f"[wtu] {line}")


def greet() -> None:
    """Once per game start in the log, once ever on the screen."""
    _Turn.greeted = True
    for line in report():
        logging.info(f"[wtu] {line}")
    key = next((bind.key for bind in OPENERS if bind.key), None)
    if key and not settings.greeted.value:
        settings.greeted.value = True
        settings.greeted.save()
        notice(director.t("say.hello", key))
    elif director.old_file and settings.messages.value != settings.MESSAGES[-1]:                       # only the mod was updated, not the file beside it
        notice(f"{director.t('file')}: {director.t('file.old')}")


# --- the turn ------------------------------------------------------------------------------------------------------------------------
def _read_keys(pc: Any, now: float) -> None:
    """The SDK's keys can fail (its detour comes late, another mod swallows them), so the window's key is read here as well."""
    if window.is_open:
        return
    _Turn.keys_at = now + _Turn.keys_every
    down = any(map(_reader(pc), [bind.key for bind in OPENERS]))
    if down and not _Turn.key_was_down and not pc.bShowMouseCursor:
        open_the_window()
    _Turn.key_was_down = down


@hook("/Script/Engine.CameraModifier:BlueprintModifyCamera", Type.POST)
def every_frame(_obj: UObject, _args: WrappedStruct, _ret: Any, _func: BoundFunction) -> None:
    now = time.perf_counter()                     # the hook runs three to six times per frame: nothing before this line
    if now >= _Turn.next_at:
        _Turn.next_at = now + (LIVELY if window.is_open or director.clock.scrub else HURRIED if director.hurries else CALM)
        _whole_turn(now)


@guarded
def _whole_turn(now: float) -> None:
    if _Turn.gone_at:
        attempt("light", director.world.light, now)       # the world still gets the light of the time it was given back to
        if now > _Turn.gone_at:
            _say_goodbye()
        return
    try:
        _turn(now)
    finally:
        spent = time.perf_counter() - now
        _Turn.spent, _Turn.worst = _Turn.spent + spent, max(_Turn.worst, spent)


def _turn(now: float) -> None:
    canvas.notice_tick()
    if director.clock.scrub and not window.is_open:
        pc = get_pc(possibly_loading=True)
        if pc is None or not any(map(_reader(pc), [bind.key for bind in SCRUB_KEYS])):
            director.scrub(0)                     # a menu that opened meanwhile swallowed the release of the key
    director.tick(now)
    if director.ready and _Turn.menu != director.t.language:
        _Turn.menu = director.t.language
        attempt("translate the menu", translate_the_menu)
    if director.ready and not _Turn.greeted and "mod" in globals():  # at a launch this runs while build_mod() is still at work
        attempt("greet", greet)
    if window.waits_for_a_body and (pc := director.world.player) is not None:                        # also as a guest: he may have been host a moment ago
        attempt("give the game its input back", window.body_is_back, pc)
    if not window.is_open and now < _Turn.keys_at or (pc := director.world.player) is None and (pc := get_pc(possibly_loading=True)) is None:
        return                                    # nothing more to do in most turns
    attempt("keys", _read_keys, pc, now)
    if window.is_open:
        window.tick(pc, now, _reader(pc))
        _Turn.key_was_down = True                 # the key that closes the window does not open it again


@hook("/Script/Engine.CameraModifier:BlueprintModifyCamera", Type.POST, hook_identifier="wtu_aftercare")
def aftercare(_obj: UObject, _args: WrappedStruct, _ret: Any, _func: BoundFunction) -> None:
    """Only while the mod is off, only when a region was not loaded at that moment or the game has refused a call, once a second, and until everything is
    given back or the map is left. No hook of the mod itself, because those end with it."""
    now = time.perf_counter()
    if now >= _Turn.care_at:
        _Turn.care_at = now + 1.0
        done = attempt("give back what was left", director.pay)
        _Turn.care_errors += done is None
        if done or _Turn.care_errors >= 10:
            aftercare.disable()


def on_enable() -> None:
    aftercare.disable()                           # from here on the mod looks after it itself
    _Turn.greeted = False
    _Turn.spent, _Turn.worst, _Turn.since = 0.0, 0.0, time.perf_counter()
    director.start()


def on_disable() -> None:
    attempt("close the window", window.close)
    if not _Turn.gone_at:
        attempt("clear the notice", canvas.clear_notice)
        director.stop()
    if director.owes:
        _Turn.care_errors = 0
        aftercare.enable()


class OwnMod(Mod):
    """The SDK's mod, only with safer saving. A class, because the SDK saves for the first time while it loads the mod."""

    damaged = False
    switched_off = False                          # by the player, says a file that only we could read
    carried: tuple[str, ...] = ()                 # what had to be done with the settings of an older version

    def save_settings(self) -> None:
        """Never raises: else a wish would be carried out by half when the file cannot be written."""
        attempt("save the settings", settings.save_in_one_piece, self, super().save_settings)

    def load_settings(self) -> None:
        """First the settings of an older version become those of this one (carry_over.py). And the SDK stops at the first impossible value, and the
        whole mod with it."""
        said, values = attempt("carry the settings over", carry_over.carry_over, self.settings_file, self.options, [bind.identifier for bind in self.keybinds],
                               otherwise=((), None))
        self.carried = tuple(said)
        for line in said:
            logging.info(f"[wtu] settings: {line}")
        try:
            super().load_settings()
        except Exception as error:  # noqa: BLE001 - the rest keeps its defaults
            failed("read the settings", error)
            self.damaged = True
        if values is None:
            return
        for _path, option in carry_over.leaves(self.options):                  # the file could not be written, so the SDK has read the old one
            option.value = values["options"].get(option.identifier, option.default_value)
        for bind in self.keybinds:
            bind.key = values.get("keybinds", {}).get(bind.identifier, bind.key)
        self.switched_off = values.get("enabled") is False
        if values.get("enabled") and not self.is_enabled:
            self.enable()


mod = build_mod(cls=OwnMod, options=settings.groups(BUTTONS), keybinds=KEYS, hooks=[every_frame], commands=[show_report], on_enable=on_enable,
                on_disable=on_disable)

# New mods start switched off, and "nothing happens" is the most frequent complaint about mods for this game. Whoever puts the file into
# the folder wants it: so it is on at the very first start, and when the settings are damaged. Else they decide, that is, the player.
if not mod.is_enabled and mod.settings_file is not None and not mod.switched_off and (mod.damaged or not settings.readable(mod.settings_file)):
    mod.enable()
