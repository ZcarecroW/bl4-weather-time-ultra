"""What the window shows: its frame, its six pages, the question. Measures in units of a 1920x1080 screen.

The rule for every page: each button says in the column on the right what it does, who sees it and what else it would change. Nobody
should need a manual."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from . import letters, presets, wonders
from . import settings as s
from .canvas import BOLD, DESIGN_H, DESIGN_W, Part
from .catalog import GROUPS, HALL, LOOKS, OPEN_CLIMATES, WORLD, Look, Shown, resolve
from .daytime import MOMENTS, clock_text, fraction_of, hour_of, hour_text, is_night
from .lottery import MOST
from .stories import THEMES, Story
from .story_book import BOOK
from .words import LANGUAGES

if TYPE_CHECKING:
    from .director import Director
    from .rules import Question
    from .updates import Updates

Rgb = tuple[float, float, float]
About = Callable[[], tuple[str, str]]             # gives title and text of the column on the right
X, Y, WIDTH, HEIGHT = 130.0, 40.0, 1660.0, 1000.0
PAD = 24.0
TABS = ("start", "weather", "stories", "lottery", "time", "settings")
BAR_X, BAR_W = X + 200, 790.0                     # the time bar
CX, CY, CW = X + 262, Y + 122, 1010.0             # the page
HX, HW = X + 1296, 340.0                          # the column on the right
HELP_ROOM = HW - 36
BOTTOM = Y + HEIGHT - 60                          # below it the status line
SKIES = BOTTOM - 110                              # the colours of a weather, at the lower end of the column on the right
PANEL, FIELD, FIELD_HOT = (0.035, 0.05, 0.075), (0.10, 0.14, 0.19), (0.19, 0.26, 0.34)
COLUMN = (0.06, 0.085, 0.12)
AMBER, AMBER_HOT, INK = (0.95, 0.66, 0.16), (1.0, 0.78, 0.34), (0.05, 0.04, 0.02)
WHITE, GREY = (0.93, 0.95, 0.97), (0.62, 0.68, 0.74)
EVERYONE, FILE, DLC = (0.20, 0.78, 0.68), (0.66, 0.44, 0.98), (0.45, 0.62, 0.95)
THEME_TINT = {"nature": (0.36, 0.76, 0.38), "dread": (0.80, 0.24, 0.22), "cosmic": (0.50, 0.46, 0.98), "madness": (0.98, 0.48, 0.80)}
SPEEDS = (0, 0.1, 0.25, 0.5, 1, 2, 4, 8, 15, 30, 60)
LENGTHS = (1, 2, 5, 10, 15, 20, 30, 45, 60, 120)
READ_FIRST = 1.0                                  # seconds between the two clicks that take the mod out


class Pages:
    """The part of the window that draws. ``_button``, ``_label``, ``_lines`` and ``_box`` are its bricks (window.py)."""
    d: Director
    tab: str
    region: str
    group: str
    theme: str
    tickets_of: str
    updates: Updates

    # --- words ----------------------------------------------------------------------------------------------------------------------
    def _about(self, key: str, title: str = "", more: Callable[[], str] | str = "", question: Callable[[], Question | None] | None = None) -> About:
        """The explanation of one button: its own text, what is special here, and what else the click would change."""
        def tell() -> tuple[str, str]:
            t = self.d.t
            parts = [t(key) if key else "", more() if callable(more) else more]
            if question is not None and (asked := question()) is not None and asked.changes:
                parts.append("\n".join((t("help.changes") + ":", *(change.text for change in asked.changes))))
            return title or (t(key.removesuffix(".about")) if key else ""), "\n\n".join(part for part in parts if part)
        return tell

    def _about_page(self) -> tuple[str, str]:
        return self.d.t("tab." + self.tab), self.d.t(f"tab.{self.tab}.about") + "\n\n" + self.d.t("help.keys")

    def _open(self, name: str, value: Any) -> Callable[[], None]:
        """Shows another page, group or theme."""
        return lambda: setattr(self, name, value)

    # --- things that occur on several pages -----------------------------------------------------------------------------------------------
    def _switch(self, x: float, y: float, w: float, key: str, option: Any, question: Callable[[bool], Question] | None = None, h: float = 40) -> None:
        on = bool(option.value)
        wish = (lambda: question(not on)) if question is not None else None
        act = (lambda: self.ask(wish())) if wish is not None else (lambda: s.put(option, not on))
        self._button(x, y, w, h, f"{self.d.t(key)}: {self.d.t('on' if on else 'off')}", act, self._about(key + ".about", question=wish), on=on)

    def _stepper(self, x: float, y: float, w: float, key: str, option: Any, values: Any, show: Callable[[float], str] = lambda v: f"{v:g}",
                 about: str = "", put: Callable[[Any], None] | None = None, idle: bool = False) -> None:
        """A label, minus, the value, plus. Values that would not go together with another one are not offered at all. ``idle``: it counts
        for nothing at the moment."""
        now, put = s.number(option), put or (lambda value: s.put(option, value))
        lower, higher = ([v for v in values if v < now - 1e-6], [v for v in values if v > now + 1e-6]) if not idle else ([], [])
        tell = self._about(about or key + ".about", self.d.t(key))
        self._button(x, y, w - 176, 38, self.d.t(key), None, tell, size=16, fill=PANEL, faint=idle)
        self._button(x + w - 172, y, 40, 38, "-", (lambda: put(max(lower))) if lower else None, tell, faint=not lower)
        self._button(x + w - 128, y, 84, 38, show(now), None, tell, size=16, faint=idle)
        self._button(x + w - 40, y, 40, 38, "+", (lambda: put(min(higher))) if higher else None, tell, faint=not higher)

    def _chips(self, y: float, names: list[tuple[str, str, Rgb | None]], chosen: str, field: str, about: Callable[[str], About], dots: frozenset[str] = frozenset()) -> None:
        """A row of buttons that choose what stands below. (name, words, stripe)"""
        w = (CW + 6) / len(names)
        for i, (name, words, stripe) in enumerate(names):
            self._button(CX + i * w, y, w - 6, 44, words, self._open(field, name), about(name), on=name == chosen, size=16, stripe=stripe,
                         tail=8 if name in dots else 0)
            if name in dots:
                self._box(CX + (i + 1) * w - 17, y + 5, 7, 7, INK if name == chosen else AMBER, 4)

    def _waits(self, tab: str, y: float) -> float:
        """What is on and yet does nothing now, and the button that ends this."""
        for text, words, act in self.d.rules.waits(tab):
            self._box(CX, y, CW, 46, (0.20, 0.15, 0.05))
            self._box(CX, y, 5, 46, AMBER, 3)
            room = CW - (270 if act is not None else 36)
            lines = letters.wrap(text, room, 14)
            self._text(CX + 18, y + (46 - letters.height(lines, 14)) / 2, room, 44, lines, 14, AMBER)
            if act is not None:
                self._button(CX + CW - 236, y + 5, 230, 36, words, lambda act=act: self.ask(asked) if (asked := act()) is not None else None,
                             lambda text=text, words=words: (words, text), size=15)
            y += 52
        return y

    # --- the frame -------------------------------------------------------------------------------------------------------------------
    def _frame(self) -> None:
        d, t = self.d, self.d.t
        self._box(X, Y, WIDTH, HEIGHT, (*PANEL, 0.96), 1)
        self._time_bar()
        for i, tab in enumerate(TABS):
            self._button(X + PAD, CY + i * 88, 216, 80, t("tab." + tab), self._open("tab", tab), self._about(f"tab.{tab}.about"), on=tab == self.tab,
                         size=20, sub=t(f"tab.{tab}.sub"))
        self._box(HX, CY, HW, BOTTOM - CY, COLUMN)
        self._label(HX + 18, CY + 14, HELP_ROOM, t("help.title"), 13)
        self._live["help_title"] = self._text(HX + 18, CY + 36, HELP_ROOM, 60, "", 20, AMBER, BOLD)
        self._live["help"] = self._text(HX + 18, CY + 100, HELP_ROOM, SKIES - CY - 110, "", 16, WHITE)
        for half in range(2):                     # two small skies: the weather below the mouse, by day and by night
            x = HX + 18 + half * (HELP_ROOM / 2 + 3)
            self._live[f"sky{half}"] = self._label(x, SKIES, HELP_ROOM / 2 - 3, "", 13)
            for band in range(3):
                self._live[f"sky{half}{band}"] = self._box(x, SKIES + 22 + band * 24, HELP_ROOM / 2 - 3, 24, COLUMN, 3)
        self._live["status"] = self._label(X + PAD, BOTTOM + 18, WIDTH - 2 * PAD, d.status(), 18, AMBER)

    def _time_bar(self) -> None:
        d, t = self.d, self.d.t
        now = d.world.time if d.ready else None
        self._live["clock"] = self._text(X + PAD, Y + 18, 160, 60, clock_text(now) if now is not None else "--:--", 42, AMBER, BOLD)
        for half in range(48):
            night = is_night(fraction_of(half / 2 + 0.25))
            light = 0.0 if night else math.sin(math.pi * (half / 2 + 0.25 - 5.4) / 14.9)
            tint = (0.07, 0.09, 0.20) if night else (0.28 + 0.42 * light, 0.26 + 0.42 * light, 0.34 + 0.38 * light)
            self._box(BAR_X + half * BAR_W / 48, Y + 26, BAR_W / 48 - 1, 36, tint)
        for hour in range(0, 25, 3):
            self._label(BAR_X - 16 + hour / 24 * BAR_W, Y + 66, 60, f"{hour:02d}:00", 13)
        self._live["slider"] = self._add(Part("Slider", 7, BAR_X, Y + 20, BAR_W, 48, size=24))        # the marker shows the time
        self._live["marker"] = self._box(BAR_X + (hour_of(now) / 24.0 * BAR_W - 3 if now is not None else 0), Y + 20, 6, 48, AMBER, 6)
        frozen, x = bool(s.freeze.value), BAR_X + BAR_W + 26
        self._button(x, Y + 22, 206, 44, t("frozen" if frozen else "freeze"), d.toggle_freeze, self._about("freeze.about", t("freeze")), on=frozen)
        self._button(x + 214, Y + 22, 126, 44, "<<  " + t("rewind"), None, self._about("rewind.about"), hold=-1, size=15)
        self._button(x + 348, Y + 22, 126, 44, t("forward") + "  >>", None, self._about("forward.about"), hold=1, size=15)
        self._button(x + 482, Y + 22, 114, 44, t("close"), self.close, self._about("close.about"), size=15)

    # --- start -----------------------------------------------------------------------------------------------------------------------
    def _page_start(self) -> None:
        d, t, rules = self.d, self.d.t, self.d.rules
        self._label(CX, CY, CW, t("start.question"), 24, WHITE, BOLD)
        hour, frozen = d.other_half(), bool(s.freeze.value)
        half = "start.night" if hour > 12 else "start.day"
        tiles: list[tuple[str, str, Callable[[], None], About]] = [
            (t(half), t(half + ".sub"), lambda: self.ask(rules.time(hour)), self._about("start.jump.about", t(half), question=lambda: rules.time(hour))),
            (t("start.run" if frozen else "freeze"), t("start.run.sub" if frozen else "start.freeze.sub"), d.toggle_freeze, self._about("freeze.about", t("freeze"))),
            (t("start.reset"), t("start.reset.sub"), d.reset, self._about("start.reset.about")),
            (t("start.surprise"), t("start.surprise.sub"), lambda: self.ask(rules.surprise()), self._about("start.surprise.about")),
            (t("start.story"), t("start.story.sub"), lambda: self.ask(rules.story()), self._about("start.story.about")),
            (t("loop.sunset"), " - ".join(hour_text(hour) for hour in presets.LOOPS["sunset"][:2]), lambda: self.ask(rules.loop("sunset")),
             self._about("clock.loop.about", t("loop.sunset"), question=lambda: rules.loop("sunset"))),
        ]
        for i, (title, sub, act, about) in enumerate(tiles):
            self._button(CX + i % 3 * 340, CY + 44 + i // 3 * 92, 330, 84, title, act, about, size=20, sub=sub)
        y = CY + 250
        self._label(CX, y, CW, t("start.who"), 20, WHITE, BOLD)
        weather, clock = d.who_weather(), d.who_time()
        goes = {"who.story": "stories", "who.choice": "weather", "who.lottery": "lottery", "who.game": "weather", "who.freeze": "time", "who.clock": "time"}
        for column, (key, rows, deciding) in enumerate((("who.weather", weather, d.deciding()), ("who.time", clock, d.deciding_time()))):
            x = CX + column * 510
            self._label(x, y + 34, 500, t(key), 15, AMBER)
            for i, (who, what) in enumerate(rows):
                self._button(x, y + 60 + i * 46, 500, 41, f"{i + 1}.  {t(who)}:  {what}", self._open("tab", goes[who]), self._about("start.who.about", t("start.who")),
                             on=i == deciding, size=16)
        y += 270
        self._label(CX, y, CW, t("fav.title"), 20, WHITE, BOLD)
        for place in range(4):
            look, x = s.favourite(place), CX + place * 254
            self._button(x, y + 36, 246, 46, d.name(look), lambda look=look: self.ask(rules.weather(look)), self._about_look(LOOKS[look]), size=17,
                         stripe=self._stripe(LOOKS[look], self._shown(look)))
            self._button(x, y + 86, 246, 34, t("fav.keep"), lambda place=place: d.keep_favourite(place), self._about("fav.about", t("fav.title")), size=14)
        self._waits("stories", y + 144)

    # --- weather -------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def _stripe(look: Look, shown: Shown | None = None) -> Rgb:
        """``shown``: what it is at this place. On one map even rain comes out of the weather file."""
        return FILE if look.needs_file or shown is not None and shown.layer.startswith("WTU_") else DLC if look.group == "dlc" else EVERYONE

    def _shown(self, look: str) -> Shown | None:
        """What this look is where the host stands."""
        return resolve(look, self.d.place[0], self.d.climate, bool(s.world_logic.value), self.d.file)

    def _here(self) -> tuple[str, str]:
        return (WORLD, self.region) if self.region else (self.d.place[0], self.d.climate)

    def _about_look(self, look: Look, climate: str = "") -> About:
        """What it looks like, who sees it, what it becomes at this place, and what would have to give way."""
        d, t = self.d, self.d.t

        def more() -> str:
            sky, here = (WORLD, climate) if climate else (d.place[0], d.climate)
            shown = resolve(look.name, sky, here, bool(s.world_logic.value), d.file)
            free = resolve(look.name, sky, here, False, d.file)
            seen = t("seen.dlc") if look.group == "dlc" else t("seen.all")
            if look.needs_file or shown is not None and shown.layer.startswith("WTU_"):
                plain = shown.plain if shown is not None and shown.plain else ""
                seen = t("seen.file", d.layer_name(plain))
            parts = [f"{t('help.seen')}: {seen}"] if shown is not None or look.needs_file else []          # nobody sees what is not there
            note = ""
            if look.base and sky != WORLD:
                note = t("here.world")
            elif shown is None:
                note = t("here.hall" if here == HALL and s.world_logic.value else "here.nothing")
            elif look.needs_file and not d.file:
                note = t("here.file", d.shown_name(shown))
            elif shown.look != look.name:
                by_logic = free is not None and free.look == look.name
                note = t("here.logic" if by_logic else "here.other", d.shown_name(shown))
            if note:
                parts.append(f"{t('help.here')}: {note}")
            if look.hour is not None:
                parts.append(f"{t('help.time')}: {t('here.hour', hour_text(look.hour))}")
            elif best := wonders.best(look.name):
                parts.append(f"{t('help.time')}: {t('here.by_' + best)}")
            return "\n\n".join(parts)
        return self._coloured(look.name, self._about(f"look.{look.name}.about", d.name(look.name), more, lambda: d.rules.weather(look.name, climate)))

    @staticmethod
    def _coloured(look: str, about: About) -> About:
        """The column on the right also shows the colours of this weather."""
        about.look = look  # type: ignore[attr-defined]
        return about

    def _page_weather(self) -> None:
        d, t, rules = self.d, self.d.t, self.d.rules
        self._label(CX, CY + 9, 108, t("where"), 16, WHITE)
        own = s.region_looks()
        for i, climate in enumerate(("", *OPEN_CLIMATES)):
            x = CX + 114 + i * 132
            self._button(x, CY, 126, 38, d.region_name(climate) if climate else t("everywhere"), self._open("region", climate),
                         self._about("where.about", t("where")), on=climate == self.region, size=14)
            if climate in own:
                self._box(x + 112, CY + 5, 8, 8, INK if climate == self.region else AMBER, 4)
        self._switch(CX + 782, CY, 228, "logic", s.world_logic, rules.logic, 38)
        self._button(CX, CY + 46, 502, 38, t("free"), lambda: self.ask(rules.free()), self._about("free.about", question=rules.free), size=16,
                     on=not d.ruling and d.mode != "hold")
        self._button(CX + 508, CY + 46, 502, 38, t("start.surprise"), lambda: self.ask(rules.surprise()), self._about("start.surprise.about"), size=16)
        self._chips(CY + 96, [(group, t("group." + group), None) for group in GROUPS], self.group, "group", lambda group: self._about(f"group.{group}.about"))
        self._label(CX, CY + 146, CW, t(f"group.{self.group}.about"), 15)
        sky, climate = self._here()
        ruling = {d.ruling} if d.mode != "hold" else {own.get(self.region, d.look)} if self.region else {*own.values(), d.look}
        looks = [look for look in LOOKS.values() if look.group == self.group]
        for i, look in enumerate(looks):
            shown = resolve(look.name, sky, climate, bool(s.world_logic.value), d.file)
            here = shown is not None and shown.look == look.name and (d.file or not look.needs_file)
            self._button(CX + i % 4 * 254, CY + 176 + i // 4 * 42, 246, 37, d.name(look.name), lambda name=look.name: self.ask(rules.weather(name, self.region)),
                         self._about_look(look, self.region), on=look.name in ruling, size=16, stripe=self._stripe(look, shown), faint=not here)

    # --- stories -------------------------------------------------------------------------------------------------------------------
    def _about_story(self, story: Story) -> About:
        t = self.d.t

        def more() -> str:
            parts = [t("stories.again") + (" " + t("stories.moves") if story.moves_time else "")]
            if story.name not in s.told_stories():
                parts.append(t("stories.silent"))
            elif story.hours is not None:
                parts.append(t("stories.only", *(hour_text(hour) for hour in story.hours)))
            if self.d.no_sky_for_stories:
                parts.append(f"{t('help.here')}: {self.d.no_sky()}")
            return "\n\n".join(parts)
        return self._about(f"story.{story.name}.say", self.d.title(story.name), more, lambda: self.d.rules.story(story.name))

    def _page_stories(self) -> None:
        d, t, rules = self.d, self.d.t, self.d.rules
        self._switch(CX, CY, 330, "stories.on", s.stories_on, rules.stories)
        self._switch(CX + 340, CY, 330, "stories.rest", s.quiet_on, rules.quiet)
        self._switch(CX + 680, CY, 330, "stories.clock", s.story_clock)
        self._stepper(CX, CY + 46, 500, "stories.stay", s.stay, (0.5, 1, 2, 3, 4, 5, 7, 10, 15), lambda v: f"{v:g} min")
        self._stepper(CX + 510, CY + 46, 500, "stories.quiet", s.quiet, (1, 3, 5, 8, 12, 17, 25, 35, 50, 70, 90), lambda v: f"{v:g} min",
                      idle=not s.quiet_on.value)
        self._button(CX, CY + 92, 500, 40, t("stories.now"), lambda: self.ask(rules.story()), self._about("start.story.about", t("stories.now")))
        self._button(CX + 510, CY + 92, 500, 40, t("stories.end"), d.end_story if d.teller.telling else None, self._about("stories.end.about"),
                     faint=not d.teller.telling)
        told = s.told_stories()
        allowed = frozenset(BOOK[name].theme for name in told)
        self._chips(CY + 144, [(theme, t("theme." + theme), THEME_TINT[theme]) for theme in THEMES], self.theme, "theme",
                    lambda theme: self._about(f"theme.{theme}.about"), allowed)
        self._lines(CX, CY + 193, 470, t(f"theme.{self.theme}.about"), 14)
        theme, on = self.theme, bool(s.themes[self.theme].value)
        shown = [story for story in BOOK.values() if story.theme == theme]
        many = sum(story.name in told for story in shown)
        state = t("off") if not on else t("on") if many == len(shown) else f"{many}\xa0/\xa0{len(shown)}"
        self._button(CX + 480, CY + 193, 250, 44, f"{t('stories.kind')}: {state}", lambda: self.ask(rules.theme(theme, not on)),
                     self._about("stories.kind.about", question=lambda: rules.theme(theme, not on)), on=on, size=15)
        for x, key, all_of_them in ((CX + 740, "stories.all", True), (CX + 880, "stories.none", False)):
            self._button(x, CY + 193, 130, 44, t(key), lambda every=all_of_them: self.ask(rules.singles(theme, every)), self._about(key + ".about"), size=15)
        for i, story in enumerate(shown):
            x, y, name, may = CX + i % 4 * 254, CY + 250 + i // 4 * 45, story.name, story.name in told
            self._button(x, y, 204, 40, d.title(name), lambda name=name: self.ask(rules.story(name)), self._about_story(story), on=d.teller.story is story,
                         size=16, stripe=THEME_TINT[theme], faint=not may)
            self._tick(x + 206, y, 40, 40, f"{d.title(name)}: {t('on' if may else 'off')}", may, lambda name=name, may=may: self.ask(rules.single(name, not may)),
                       self._about("stories.single.about", d.title(name), question=lambda name=name, may=may: rules.single(name, not may)))
        self._waits("stories", CY + 255 + math.ceil(len(shown) / 4) * 45)

    # --- lottery -------------------------------------------------------------------------------------------------------------------
    def _page_lottery(self) -> None:
        d, t, rules = self.d, self.d.t, self.d.rules
        self._switch(CX, CY, 330, "lottery.on", s.lottery_on, rules.lottery)
        self._button(CX + 340, CY, 330, 40, t("lottery.draw"), lambda: self.ask(rules.draw()), self._about("lottery.draw.about", question=rules.draw))
        self._switch(CX + 680, CY, 330, "lottery.order", s.lottery_order)
        low, high = s.number(s.lottery_from), s.number(s.lottery_to)
        self._stepper(CX, CY + 48, 500, "lottery.from", s.lottery_from, [v for v in LENGTHS if v <= high], about="lottery.range.about")
        self._stepper(CX + 510, CY + 48, 500, "lottery.to", s.lottery_to, [v for v in LENGTHS if v >= low], about="lottery.range.about")
        tickets = s.ticket_counts()
        some = frozenset(LOOKS[name].group for name, count in tickets.items() if count)
        self._chips(CY + 100, [("mixes", t("lottery.mixes"), None), *((group, t("group." + group), None) for group in GROUPS)], self.tickets_of, "tickets_of",
                    lambda name: self._about("lottery.mixes.about" if name == "mixes" else f"group.{name}.about"), some)
        if self.tickets_of == "mixes":
            taken = presets.mix_of(tickets)
            for i, name in enumerate(presets.MIXES):
                self._button(CX + i % 3 * 340, CY + 158 + i // 3 * 92, 330, 84, t("mix." + name), lambda name=name: self.ask(rules.mix(name)),
                             self._about(f"mix.{name}.about", question=lambda name=name: rules.mix(name)), on=name == taken, size=18, sub=t(f"mix.{name}.about"))
            self._waits("lottery", CY + 158 + math.ceil(len(presets.MIXES) / 3) * 92 + 8)
            return

        def change(name: str, by: int) -> Callable[[], None]:
            changed = {**tickets, name: min(MOST, max(0, tickets.get(name, 0) + by))}
            return lambda: self.ask(rules.tickets({key: count for key, count in changed.items() if count}))       # the order is the playlist

        looks, total = [look for look in LOOKS.values() if look.group == self.tickets_of], sum(tickets.values()) or 1
        for i, look in enumerate(looks):
            x, y, count = CX + i % 4 * 254, CY + 156 + i // 4 * 38, tickets.get(look.name, 0)
            about = self._coloured(look.name, self._about("lottery.ticket.about", d.name(look.name), t(f"look.{look.name}.about")))
            self._button(x, y, 142, 34, d.name(look.name), None, about, size=14, stripe=self._stripe(look), faint=not count)
            self._button(x + 144, y, 28, 34, "-", change(look.name, -1) if count else None, about, faint=not count)
            self._button(x + 174, y, 42, 34, f"{count / total:.0%}", None, about, size=14, faint=not count)
            self._button(x + 218, y, 28, 34, "+", change(look.name, 1) if count < MOST else None, about, faint=count >= MOST)
        self._waits("lottery", CY + 164 + math.ceil(len(looks) / 4) * 38)

    # --- time ----------------------------------------------------------------------------------------------------------------------
    def _page_time(self) -> None:
        d, t, rules = self.d, self.d.t, self.d.rules
        self._label(CX, CY, CW, t("time.go"), 18, WHITE, BOLD)
        for i, (name, hour) in enumerate(MOMENTS.items()):
            self._button(CX + i % 6 * 169.5, CY + 30 + i // 6 * 46, 162, 41, t("moment." + name), lambda hour=hour: self.ask(rules.time(hour)),
                         self._about("time.go.about", f"{t('moment.' + name)}, {hour_text(hour)}", question=lambda hour=hour: rules.time(hour)), size=15,
                         note=hour_text(hour))
        y, mode = CY + 182, s.clock_mode()
        self._label(CX, y, CW, t("clock"), 18, WHITE, BOLD)
        for i, name in enumerate(s.CLOCKS.values()):
            self._button(CX + i * 254, y + 30, 246, 44, t("clock." + name), lambda name=name: self.ask(rules.clock(name)),
                         self._about(f"clock.{name}.about", question=lambda name=name: rules.clock(name)), on=name == mode)
        y = self._lines(CX, y + 82, CW, t(f"clock.{mode}.about"), 15) + 10
        times = [h / 2 for h in range(49)]
        speed = lambda v: f"{v:g}x"  # noqa: E731
        top = y
        if mode == "speed":
            self._stepper(CX, y, 500, "time.day_speed", s.day_speed, SPEEDS, speed, "time.speed.about")
            self._stepper(CX + 510, y, 500, "time.night_speed", s.night_speed, SPEEDS, speed, "time.speed.about")
            top = y + 44
        elif mode == "loop":
            start, end = s.number(s.loop_from), s.number(s.loop_to)
            self._stepper(CX, y, 500, "time.loop_from", s.loop_from, [h for h in times if h % 24 != end % 24], hour_text, "time.loop.about")
            self._stepper(CX + 510, y, 500, "time.loop_to", s.loop_to, [h for h in times if h % 24 != start % 24], hour_text, "time.loop.about")
            self._stepper(CX, y + 44, 500, "time.loop_speed", s.loop_speed, SPEEDS[1:], speed, "time.speed.about")
            top = y + 88
        y = max(top + 8, CY + 330)
        self._label(CX, y, CW, t("time.loops"), 16, WHITE, BOLD)
        for i, (name, (start, end, _speed)) in enumerate(presets.LOOPS.items()):
            on = mode == "loop" and presets.LOOPS[name] == (s.number(s.loop_from), s.number(s.loop_to), s.number(s.loop_speed))
            self._button(CX + i % 3 * 340, y + 26 + i // 3 * 44, 330, 39, t("loop." + name), lambda name=name: self.ask(rules.loop(name)),
                         self._about("clock.loop.about", t("loop." + name), f"{hour_text(start)} - {hour_text(end)}", lambda name=name: rules.loop(name)),
                         on=on, size=16, note=f"{hour_text(start)} - {hour_text(end)}")
        y += 26 + 3 * 44 + 10
        self._label(CX, y + 9, 210, t("skip"), 18, WHITE, BOLD)
        for i, part in enumerate(s.SKIPS.values()):
            self._button(CX + 216 + i * 266, y, 260, 40, t("skip." + part), lambda part=part: self.ask(rules.skip(part)),
                         self._about("skip.about", t("skip"), question=lambda part=part: rules.skip(part)), on=part == s.skip_part())
        self._switch(CX, y + 52, 500, "carry", s.carry)
        self._stepper(CX + 510, y + 52, 500, "scrub", s.scrub, (0.25, 0.5, 1, 1.5, 2, 3, 4, 6))
        self._waits("time", y + 102)

    # --- settings ------------------------------------------------------------------------------------------------------------------
    def _page_settings(self) -> None:
        d, t = self.d, self.d.t
        self._label(CX, CY, CW, t("language"), 18, WHITE, BOLD)
        choices = [(s.AUTO, t("language.auto", LANGUAGES[d.game_language].partition(" (")[0])), *((name, name) for name in LANGUAGES.values())]
        for i, (value, words) in enumerate(choices):
            self._button(CX + i % 5 * 203, CY + 30 + i // 5 * 44, 197, 39, words, lambda value=value: self._speak(value), self._about("language.about"),
                         on=s.language.value == value, size=15)
        y = CY + 180
        self._label(CX, y, CW, t("messages"), 18, WHITE, BOLD)
        for i, (value, key) in enumerate(zip(s.MESSAGES, ("own", "story", "none"), strict=True)):
            self._button(CX + i * 340, y + 30, 330, 40, t("messages." + key), lambda value=value: s.put(s.messages, value), self._about("messages.about"),
                         on=s.messages.value == value)
        y += 94
        self._switch(CX, y, 500, "ask", s.ask_first)
        self._switch(CX + 510, y, 500, "resume", s.resume)
        self._stepper(CX, y + 52, 500, "fade", s.fade, (2, 5, 10, 20, 30, 45, 60, 90, 120))
        self._stepper(CX + 510, y + 52, 500, "minutes", s.minutes, (0, 5, 10, 15, 30, 45, 60, 90, 120, 180), lambda v: f"{v:g}" if v else t("minutes.always"),
                      put=d.keep_for)
        self._stepper(CX, y + 104, 500, "settle", s.settle, (0, 15, 30, 45, 60, 90, 120, 180), lambda v: f"{v:g}" if v else t("settle.never"))
        y += 168
        self._label(CX, y, CW, t("file"), 18, WHITE, BOLD)
        about = "file.old.about" if d.file and d.old_file else "file.about"
        self._button(CX, y + 30, CW, 40, t(d.file_says), None, self._about(about), size=16, stripe=EVERYONE if d.file and not d.old_file else AMBER)
        y = self._lines(CX, y + 80, CW, t(about), 15) + 12
        self._switch(CX, y, 500, "similar", s.similar)
        self._switch(CX + 510, y, 500, "veil", s.veil)
        y = self._updates(y + 56) + 16
        self._button(CX, y, 500, 44, t("remove.sure" if self._sure else "remove"), self._remove, self._about("remove.about"), on=self._sure)
        self._lines(CX, y + 54, CW, t("remove.about"), 15)

    def _updates(self, y: float) -> float:
        t, news = self.d.t, self.updates
        asking, newer = news.state == "asking", news.state == "newer"
        self._button(CX, y, 500, 44, t("update.asking" if asking else "update"), None if asking else self._ask_for_updates, self._about("update.about"), faint=asking)
        self._button(CX + 510, y, 500, 44, t("update.page"), news.open_the_page, self._about("update.page.about"), on=newer)
        words = t("update." + news.state, news.found, news.own()) if news.state in ("newest", "newer", "failed") else t("update.own", news.own())
        return self._lines(CX, y + 54, CW, words, 15, AMBER if newer else GREY)

    def _speak(self, value: str) -> None:
        s.put(s.language, value)
        self.d.speak()

    def _remove(self) -> None:
        """Nothing brings the settings back: a double click is no second thought."""
        if self._asked and self._used_at - self._sure_at >= READ_FIRST:
            self.take_out()
            return
        if not self._asked:
            self._sure_at = self._used_at
        self._sure = True

    # --- the question ---------------------------------------------------------------------------------------------------------------
    def _page_question(self, question: Question) -> None:
        """Lies above everything else until it is answered."""
        t, w = self.d.t, 940.0
        x, room = X + (WIDTH - w) / 2, w - 80
        title = letters.wrap(t("ask.title", question.title), room, 24)
        lines = [letters.wrap(change.text, room - 24, 18) for change in question.changes]
        third = question.other is not None
        h = letters.height(title, 24) + sum(letters.height(line, 18) + 10 for line in lines) + (274 if third else 222)
        y = Y + (HEIGHT - h) / 2
        self._add(Part("Button", 0, 0, 0, DESIGN_W, DESIGN_H))                # drawn boxes let the mouse through: this one catches it
        self._box(X, Y, WIDTH, HEIGHT, (0.0, 0.0, 0.0, 0.72), 1)
        self._box(x, y, w, h, COLUMN, 1)
        self._box(x, y, w, 6, AMBER)
        y += 34
        self._text(x + 40, y, room, letters.height(title, 24), title, 24, WHITE, BOLD)
        y += letters.height(title, 24) + 14
        self._label(x + 40, y, room, t("ask.list"), 16)
        y += 32
        for line in lines:
            self._box(x + 40, y + 9, 8, 8, AMBER)
            self._text(x + 64, y, room - 24, letters.height(line, 18), line, 18, WHITE)
            y += letters.height(line, 18) + 10
        y += 14
        self._button(x + 40, y, room / 2 - 5, 50, t("ask.yes"), lambda: self.decide("yes"), on=True, size=18)
        self._button(x + 45 + room / 2, y, room / 2 - 5, 50, t("ask.no"), lambda: self.decide("no"), size=18)
        y += 58
        if question.other is not None:
            self._button(x + 40, y, room, 44, question.other[0], lambda: self.decide("other"), size=17)
            y += 52
        self._button(x + 40, y, room, 36, t("ask.always"), lambda: self.decide("always"), size=15, fill=PANEL)
