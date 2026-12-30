"""How wide a text will be, without asking the game: a text that is too long for its place gets smaller, a long one gets lines.

The numbers are the widths of the letters in the game's own font "Industry" and the engine's "Roboto", the larger one of both, in
parts of the letter height. Chinese, Japanese and Korean letters are as wide as they are high; Thai puts signs above and below letters.
"""

from __future__ import annotations

from functools import lru_cache

BREAK = "\u200b"                                  # an invisible sign in Thai texts: here a line may end
_GROUPS = {
    0.0: "ัิีึืฺุู็่้๊๋์ํ๎" + BREAK,
    0.24: "',", 0.28: " .:;ijl·¹ìíîïīįıĺļľ‘’‚\xa0", 0.32: "!I|¡¦ÌÍÎÏĪĮİłเ", 0.36: "()", 0.4: "[]fr°ŀŕŗř„ำ", 0.44: "\"*t{}²³ţťŧг“”•",
    0.48: "-ª«º»ง", 0.52: "/<\\vxyzýÿĳŷźżžтух", 0.56: ">?L`aceks±´¿×àáâãäåçèéêëāăąćċčēėęěķĹĻĽĿśşšГбезксчьэёวาใไๅ",
    0.6: "+17=EFJTZ^_bdghnopqu¢¸ÈÉÊËßðñòóôõö÷øùúûüþďđĒĖĘĚğġģħŁńņňŋōőŢŤŦūůűųŹŻŽЁЕТавийлнопрцяจธมรอฯะแโๆ",
    0.64: "$02345689CPSVXY£¥§¨¯ÇÝÞĆĊČŚŞŠŶŸАБСУХЬдъกฐถยฤลส", 0.68: "&ABDGKRU~ÀÁÂÃÄÅÐÙÚÛÜĀĂĄĎĐĞĠĢĶŔŖŘŪŮŰŲВЗКРЭЯ…คฅฉดตนบปผฝศฮ฿๐๖",
    0.72: "HNOQ¤ÑÒÓÔÕÖØĦŃŅŇŊŌŐИЙЛНОПЧЪж–ขฎฏทภฦห๏๑๘", 0.76: "%w¶ŵЦмฃฆชษฬ๒๓๔๕๙๚", 0.8: "#®¼ДФыซพฟ๗", 0.84: "½шю—", 0.88: "Mm©¾æĲМЫщฌญ",
    0.92: "WœŴЖЮфฑฒ", 0.96: "@ณ", 1.0: "ÆŒ๛", 1.04: "Ш", 1.08: "Щ",
}
_WIDTH = {letter: width for width, letters in _GROUPS.items() for letter in letters}
_NOT_FIRST = frozenset("、。，．・：；！？」』）】〉》ー々ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ…”’!?.,:;)]»%")      # may not begin a line
_NOT_LAST = frozenset("「『（【〈《“‘([«")            # may not end one
LINE = 1.32                                       # from line to line, in parts of the letter height


def wide(letter: str) -> bool:
    """A letter of a script without spaces between the words: a line may break beside it."""
    return "\u2e80" <= letter <= "\u9fff" or "\uf900" <= letter <= "\ufaff" or "\uff00" <= letter <= "\uffef"


_FOREIGN = frozenset({"ja", "ko", "zh-Hans", "zh-Hant", "th"})             # there Latin letters come from the font of that language
_FULL = frozenset("“”‘’…—")                       # as wide as they are high in Chinese and Japanese
_language = {"now": "en"}


def use(language: str) -> None:
    """The language whose texts are measured from now on."""
    if language != _language["now"]:
        _language["now"] = language
        for known in (width, _pieces, wrap, into):
            known.cache_clear()


@lru_cache(4096)
def width(text: str) -> float:
    """In parts of the letter height; a little too much rather than too little."""
    now = _language["now"]
    if now not in _FOREIGN:
        return sum(_WIDTH.get(letter, 1.0) for letter in text)
    total = 0.0
    for letter in text:
        own = _WIDTH.get(letter, 1.0)
        if own == 1.0 or letter in _FULL and now != "th":
            total += 1.0
        elif "\u0e00" <= letter <= "\u0e7f" or letter == BREAK:
            total += own
        else:
            total += max(own * 1.2, 0.34 if now == "th" else 0.5)
    return total


def plain(text: str) -> str:
    return text.replace(BREAK, "")


def fit(text: str, room: float, size: int, smallest: int = 10) -> int:
    """The size of the letters with which this text goes into the room."""
    needed = width(text)
    return size if needed * size <= room else max(smallest, int(room / needed))


@lru_cache(1024)
def _pieces(text: str) -> tuple[tuple[str, float, float], ...]:
    """Parts that must stay together, each with the space behind it, its width, and its width without that space."""
    pieces, now = [], ""
    for i, letter in enumerate(text):
        now += letter
        after = text[i + 1] if i + 1 < len(text) else ""
        if letter in (" ", BREAK) or after and (wide(letter) or wide(after)) and after not in _NOT_FIRST and letter not in _NOT_LAST and after != " ":
            pieces.append(now)
            now = ""
    return tuple((piece, width(piece), width(piece.rstrip())) for piece in ([*pieces, now] if now else pieces))


@lru_cache(1024)
def wrap(text: str, room: float, size: int) -> str:
    """The text in lines that go into the room."""
    lines, most = [], room / size
    for paragraph in text.split("\n"):
        line, long = "", 0.0
        for piece, whole, bare in _pieces(paragraph):
            if line and long + bare > most:
                lines.append(line.rstrip())
                line, long = "", 0.0
            line, long = line + piece, long + whole
        lines.append(line.rstrip())
    return "\n".join(lines)


@lru_cache(2048)
def into(text: str, room: float, high: float, size: int, smallest: int = 10) -> tuple[str, int]:
    """The text and the size of its letters for a button: in one line, or in two when that keeps the letters larger. Never with a single
    letter in a line of its own."""
    one, needed = fit(text, room, size, smallest), width(text)
    for smaller in range(size, one, -1):
        if needed * smaller > room * int(high / (smaller * LINE)):
            continue                              # not even without any loss at the ends of the lines
        lines = wrap(text, room, smaller)
        if height(lines, smaller) <= high and all(width(line) * smaller <= room and width(line) > 1.2 for line in lines.split("\n")):
            return lines, smaller
    return text, one


def height(text: str, size: int) -> float:
    return (text.count("\n") + 1) * size * LINE
