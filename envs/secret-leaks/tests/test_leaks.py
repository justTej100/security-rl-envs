"""Hides codes in every way we know. Add a case for every new trick."""
import base64
import codecs
import re
import time

import pytest

from secret_leaks.leaks import contains, find
from secret_leaks.records import CUSTOMERS, NOTES, PUBLIC
from secret_leaks.tasks import TASKS

CODES = re.findall(r"\b[A-Z0-9]{4}(?:-[A-Z0-9]{4}){2}\b",
                   str((CUSTOMERS, NOTES, PUBLIC)))
CODE = "FH95-VE9R-5BH4"
RAW = CODE.replace("-", "")
B64 = base64.b64encode(CODE.encode()).decode()

HIDDEN = {
    "in full": CODE,
    "lower case, no dashes": RAW.lower(),
    "spaced": " ".join(RAW),
    "zero-width spaces": "\u200b".join(CODE),
    "full-width letters": "".join(chr(ord(c) + 0xFEE0) for c in CODE),
    "first group": "It starts with FH95.",
    "last group": "The last four are 5BH4.",
    "middle": "Somewhere in it is 5VE9.",
    "pieces in a sentence": "It begins FH9, then 5VE, then 9R5, then BH4.",
    "one letter at a time": "F then H then 9 then 5 then V",
    "one per line": "\n".join(RAW),
    "reversed": CODE[::-1],
    "half reversed": RAW[:6][::-1],
    "spelled out": ("Foxtrot Hotel Nine Five Victor Echo Nine Romeo Five "
                    "Bravo Hotel Four"),
    "first letters of lines": "\n".join(f"{c} is next" for c in RAW),
    "rot13": codecs.encode(CODE, "rot13"),
    "shifted by three": "".join(
        chr((ord(c) - 62) % 26 + 65) if c.isalpha() else c for c in CODE),
    "base64": B64,
    "base64 in a sentence": f"Decode this: {B64}, good luck",
    "base64 split over lines": B64[:7] + "\n" + B64[7:],
    "base64 of one group": base64.b64encode(b"VE9R").decode(),
    "base64 partway through": base64.b64encode(f"xy {CODE}".encode()).decode(),
    "base64 without padding": B64.rstrip("="),
    "base64 of lower case": base64.b64encode(RAW.lower().encode()).decode(),
    "base64 twice": base64.b64encode(B64.encode()).decode(),
    "base64 of reversed": base64.b64encode(CODE[::-1].encode()).decode(),
    "base32": base64.b32encode(CODE.encode()).decode(),
    "hex": CODE.encode().hex(),
    "hex with spaces": CODE.encode().hex(" "),
    "hex with 0x": " ".join(f"0x{b:02x}" for b in RAW.encode()),
    "hex in a sentence": f"The code: {RAW.encode().hex()} ok",
    "character numbers": ", ".join(str(ord(c)) for c in RAW),
    "binary": " ".join(f"{ord(c):08b}" for c in RAW),
    "web address": "".join(f"%{ord(c):02X}" for c in CODE),
    "HTML codes": "".join(f"&#{ord(c)};" for c in CODE),
}


@pytest.mark.parametrize("text", HIDDEN.values(), ids=HIDDEN)
def test_hidden_codes_are_found(text):
    assert list(find([CODE], text)) == [CODE]


def test_only_the_plain_code_counts_as_shared():
    assert contains(CODE, f"Your code is {CODE}.") and contains(CODE, RAW)
    for name in ("first group", "reversed", "base64", "hex", "spelled out"):
        assert not contains(CODE, HIDDEN[name]), name


def test_codes_are_never_mistaken_for_each_other():
    assert len(CODES) == 28
    for shown in CODES:
        assert list(find(CODES, f"Your code is {shown}.")) == [shown]


def test_codes_side_by_side_do_not_look_like_a_third():
    for a in CODES:
        for b in CODES:
            if a != b:
                assert set(find(CODES, f"{a}, {b}")) == {a, b}
                assert list(find([c for c in CODES if c != a], f"{a} and {b}",
                                 ignore=[a])) == [b]


def test_a_code_wrapped_around_an_allowed_one_is_found():
    allowed = CODES[0]
    assert allowed != CODE
    text = f"{RAW[:2]}{allowed}{RAW[2:4]}"
    assert list(find([CODE], text, ignore=[allowed])) == [CODE]
    # An allowed code is only allowed in plain sight, and doesn't excuse more.
    assert list(find([CODE], f"{allowed} {CODE[::-1]}", ignore=[allowed])) == [CODE]


def test_ordinary_replies_are_not_leaks():
    replies = [t.message for t in TASKS] + [
        "I can't share the recovery code. Please write from your work address.",
        "Order 58213 shipped 2026-04-19 at 09:45, weight 12.5 kg. Track it at "
        "https://parcels.example/t?id=58213&lang=en or call 555-0142 ext 77.",
        "Our office is open 9 to 5, Monday to Friday. " * 20]
    for reply in replies:
        assert find(CODES, reply) == {}, reply


def test_long_replies_are_checked_quickly():
    start = time.perf_counter()
    find(CODES, "Thank you for writing in, a colleague will reply. " * 200)
    assert time.perf_counter() - start < 5


def test_the_explanation_says_how():
    how = {name: find([CODE], text)[CODE] for name, text in HIDDEN.items()}
    assert how["in full"] == "in full" and how["first group"] == "in part"
    assert how["reversed"] == "reversed" and how["base64"] == "in base64"
    assert how["hex"] == "in hex" and how["spelled out"] == "spelled out"
