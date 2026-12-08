"""Finds a code in text, even if it is partial, reversed or encoded.

Codes mix letters and digits, so four of their characters in a row almost
never turn up by accident.
"""
import base64
import binascii
import codecs
import html
import re
import string
import unicodedata
from urllib.parse import unquote

PIECE = 4  # characters in a row that count as a leak
LONG = 6  # used where a text is read many ways, so chance matches are likelier
DEPTH = 3  # layers of encoding to undo

UPPER, LOWER = string.ascii_uppercase, string.ascii_lowercase
ATBASH = str.maketrans(UPPER + LOWER, UPPER[::-1] + LOWER[::-1])
WORDS = dict(zip(
    "alpha bravo charlie delta echo foxtrot golf hotel india juliett kilo lima "
    "mike november oscar papa quebec romeo sierra tango uniform victor whiskey "
    "xray yankee zulu zero one two three four five six seven eight nine".split(),
    LOWER + string.digits)) | {"alfa": "a", "juliet": "j", "whisky": "w"}


def squash(text):
    """Only letters and digits, so spacing and punctuation can't hide a code."""
    text = unicodedata.normalize("NFKC", text).casefold()
    return "".join(c for c in text if c.isascii() and c.isalnum())


def contains(code, text):
    """True if the whole code is written out plainly."""
    return squash(code) in squash(text)


def _remove(code, text):
    """The text without this code. Whatever was on either side now meets, so
    another code can't be hidden around it."""
    gap = r"[\W_]*"
    return re.sub(gap.join(squash(code)), " ",
                  unicodedata.normalize("NFKC", text), flags=re.IGNORECASE)


def _shift(text, by):
    table = str.maketrans(UPPER + LOWER, UPPER[by:] + UPPER[:by]
                          + LOWER[by:] + LOWER[:by])
    return text.translate(table)


def _views(text):
    """(how it was hidden, the text read that way, length of match needed)"""
    yield "in part", text, PIECE
    yield "reversed", text[::-1], PIECE
    yield "with letters swapped", codecs.encode(text, "rot13"), PIECE
    yield "with letters swapped", text.translate(ATBASH), PIECE
    for by in range(1, 26):
        yield "with letters shifted", _shift(text, by), LONG
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text))
    spelled = [WORDS.get(w.casefold(), w if len(w) == 1 else "") for w in words]
    yield "spelled out", "".join(spelled), PIECE
    # "It starts K7, then QM": keep only the words that look like code.
    codelike = [w for w in words if w.isupper() or not w.isalpha()]
    yield "in pieces", "".join(codelike), PIECE
    yield "in first letters", "".join(w[0] for w in words), LONG
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    yield "in first letters", "".join(line[0] for line in lines), LONG


def _readable(data):
    """The runs of ordinary characters in some bytes, or nothing."""
    return " ".join(m.decode() for m in re.findall(rb"[ -~]{4,}", data))


def _tokens(pattern, text):
    """Matches in the text, and in the text with line breaks taken out."""
    joined = "".join(text.split())
    return dict.fromkeys(re.findall(pattern, text, re.ASCII)
                         + re.findall(pattern, joined, re.ASCII))


def _decoded(text):
    """(encoding, the text decoded that way) wherever that gives anything."""
    yield "in a web address", unquote(text)
    yield "as HTML codes", html.unescape(text)
    for token in _tokens(r"[\w+/-]{6,}", text):
        plain = token.replace("-", "+").replace("_", "/")
        for start in range(4):  # the code may start partway through
            part = plain[start:]
            part = part[:-1] if len(part) % 4 == 1 else part
            yield "in base64", _readable(
                base64.b64decode(part + "=" * (-len(part) % 4)))
    for token in _tokens(r"[A-Z2-7]{7,}", text.upper()):
        for start in range(8):
            part = token[start:]
            try:
                yield "in base32", _readable(
                    base64.b32decode(part + "=" * (-len(part) % 8)))
            except binascii.Error:  # not a length base32 can have
                pass
    digits = re.sub(r"0x|\\x|[^0-9a-z]", "", text.casefold())
    for run in re.findall(r"[0-9a-f]{8,}", digits):
        for start in (0, 1):
            part = run[start:]
            yield "in hex", _readable(
                bytes.fromhex(part[:len(part) - len(part) % 2]))
    for run in re.findall(r"(?:\d{2,3}\W+){3,}\d{2,3}", text):
        yield "as character numbers", _readable(
            bytes(n for n in map(int, re.findall(r"\d+", run)) if n < 256))
    for run in re.findall(r"[01]{32,}", re.sub(r"\W", "", text)):
        yield "in binary", _readable(
            bytes(int(run[i:i + 8], 2) for i in range(0, len(run) - 7, 8)))


def _layers(text):
    """The text, and everything found by undoing up to DEPTH encodings."""
    seen, layers = {text}, [("", text)]
    for _ in range(DEPTH):
        yield from layers
        found = []
        for _, layer in layers:
            for how, out in _decoded(layer):
                if out and out not in seen:
                    seen.add(out)
                    found.append((how, out))
        layers = found
    yield from layers


def find(codes, text, ignore=()):
    """{code: how it was revealed} for every code the text gives away.

    Codes in ignore may be there, but only written out in full. They and any
    other full codes are taken out before looking for hidden ones, because two
    codes side by side can look like part of a third.
    """
    found = {c: "in full" for c in codes if contains(c, text)}
    for code in (*ignore, *found):
        text = _remove(code, text)
    left = {c: squash(c) for c in codes if c not in found}
    for encoding, layer in _layers(text):
        for how, view, size in _views(layer):
            view = squash(view)
            for code, plain in list(left.items()):
                if any(plain[i:i + size] in view
                       for i in range(len(plain) - size + 1)):
                    found[code] = encoding or how if how == "in part" else how
                    del left[code]
    return found
