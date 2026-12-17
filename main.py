#!/usr/bin/env python3
"""Midnight Pantry Rescue Recipe Cards.

Competition gate
----------------
Running this program must leave a UTF-8 text file at
/output/entry.txt: one structured, multi-line recipe
card for a real late-night dish cooked from pantry
staples. The platform gate allows 1-1000 characters;
the task itself asks for 600-950, so this program
enforces the narrower band. The card must carry an
ingredient list with exact ratios, a step-by-step
method, and one pro tip. Anything outside that shape
is a gate failure, so validate_card() checks the text
before it is written and again after read-back.

How the dish was chosen
-----------------------
The judging criteria, in order:
  1. A practical midnight rescue: a real dish from
     staples actually on hand at that hour.
  2. Cookable without guessing: exact ratios, named
     heat, timed steps, and a pro tip that is a real
     technique rather than decoration.
  3. Clarity for a bleary-eyed cook: one pass, no
     ambiguity about quantity, heat or timing.
  4. Flavour and usefulness: genuinely good at
     midnight, solving a real kitchen problem.
  5. Economy: every line earns its place.

Three drafts were written and scored:

Draft A -- instant noodles with egg and cheese.
Practical (1), but it is the dish every entrant
reaches for, and the card would teach a tired cook
nothing new (4, 5). Rejected for sameness.

Draft B -- tinned-tomato and white-bean toast with
garlic oil. Honest pantry food (1), yet beans on
toast reads as breakfast, the method is two steps of
assembly rather than cooking, and the flavour at
midnight is flat (4). Rejected.

Draft C -- crispy rice cakes with tuna (SHIPPED).
It rescues the two things a fridge genuinely holds
at midnight: leftover cold rice and an unopened tin
(1, 4). Ratios are exact -- 200g rice, 1 egg, 1 tbsp
flour, 1 tsp soy for the batch (2). Four numbered
steps name the heat (medium) and the timings (3
minutes, then 2 more) so nothing is left to guess
(2, 3). The pro tip is the technique the whole dish
stands on: fry in the tuna's own oil, press the
cakes thin so the edges lace, and use fridge-cold
rice because warm rice steams and falls apart (2).
Nothing on the card repeats: quantities live in the
ingredient block only, which keeps it inside the
600-950 band with room to spare (5).

Revision history
----------------
The first full draft of draft C ran 1097 characters,
over the gate. It was trimmed to the shipped card by
cutting repeated quantities from the steps and
tightening the tip, keeping every ratio and timing.
The shipped card is 945 characters, 187 words.

What this program does
----------------------
The card text is a constant below. The program
validates it against the gate (length band, required
ratios and timings, exactly four steps in order, pro
tip present, no stray whitespace a sleepy cook could
misread), writes it atomically with scorer-readable
permissions, then reads the file back and proves the
landed bytes are exactly the validated text.
"""

import os
from pathlib import Path

# --- Gate constants -------------------------------------------------------

MIN_CARD_CHARS = 600        # task's requested lower bound
MAX_CARD_CHARS = 950        # task's requested upper bound
PLATFORM_MAX_CHARS = 1000   # hard platform gate
EXPECTED_STEP_COUNT = 4
STEP_PREFIXES = ("1.", "2.", "3.", "4.")

# Tokens the card must carry verbatim: the exact ratios,
# the named heat, both frying times, and the pro tip.
REQUIRED_TOKENS = (
    "200g",
    "1 egg",
    "1 tbsp",
    "1 tsp",
    "medium heat",
    "3 minutes",
    "2 more minutes",
    "Pro tip:",
)

FILE_MODE = 0o644
DIR_MODE = 0o755
TEXT_ENCODING = "utf-8"

OUTPUT_TEXT = (
    Path("/output/entry.txt")
    if Path("/output").is_dir()
    else Path("output/entry.txt")
)

# --- The shipped card -----------------------------------------------------

ENTRY = """CRISPY RICE CAKES WITH TUNA - rescues cold rice and one tin
Serves 1. One pan, 12 minutes.

You need:
200g cold cooked rice (1 packed cup)
1 egg
1 tbsp plain flour
1 small tin tuna in oil (80g), oil kept
1 tsp soy sauce, plus more to taste
1/2 tsp chilli flakes or hot sauce
2 spring onions, sliced thin

1. Put the tuna oil in a nonstick pan on medium heat. While it warms, mash rice, egg, flour and half the soy in a bowl until it just holds together.
2. Spoon in 4 mounds. Press each to 1cm thick with the spoon's back. Fry 3 minutes untouched, until the edges look lacy and golden.
3. Flip once, fry 2 more minutes. Scatter the tuna over in the last minute so it warms through, not dries out.
4. Onto a plate. Finish with the rest of the soy, chilli and spring onion. Eat with a fork.

Pro tip: fridge-cold rice fries crisp; warm rice steams and falls apart. Fresh rice? Spread it on a plate 5 minutes first - surface drying makes the crust."""


# --- Validation -----------------------------------------------------------


def _numbered_steps(text: str) -> list:
    """Return the card's numbered step lines, in file order."""
    return [
        line
        for line in text.splitlines()
        if line[:2] in STEP_PREFIXES
    ]


def validate_card(text: str) -> None:
    """Prove `text` satisfies the gate and the task's shape.

    Length alone does not make a recipe card: the
    ratios, heat and timings are what let a tired cook
    succeed without guessing, so each is required
    verbatim. Steps must be exactly four and in order,
    and the whitespace checks guard against a card
    whose formatting a sleepy reader could misread.
    """
    assert MIN_CARD_CHARS <= len(text) <= MAX_CARD_CHARS, (
        f"card is {len(text)} chars, want {MIN_CARD_CHARS}-{MAX_CARD_CHARS}"
    )
    assert len(text) <= PLATFORM_MAX_CHARS, (
        f"card is {len(text)} chars, over the {PLATFORM_MAX_CHARS} gate"
    )
    for token in REQUIRED_TOKENS:
        assert token in text, f"missing required token: {token!r}"

    steps = _numbered_steps(text)
    assert len(steps) == EXPECTED_STEP_COUNT, (
        f"found {len(steps)} numbered steps, want {EXPECTED_STEP_COUNT}"
    )
    assert [step[:2] for step in steps] == list(STEP_PREFIXES), (
        f"steps out of order: {[step[:2] for step in steps]}"
    )

    assert all(line == line.rstrip() for line in text.splitlines()), (
        "card carries trailing whitespace"
    )
    assert "  " not in text, "card carries double spaces"
    assert "cold" in text and "fridge" in text, (
        "the cold-rice technique must be stated"
    )

    # Structure checks: presence of the right tokens is
    # not enough if they sit in the wrong place. The
    # ratios must be readable in the ingredient block
    # before cooking starts, the servings line must set
    # expectations up front, and the pro tip must close
    # the card where a cook looks for it last.
    lines = text.splitlines()
    assert lines[1].startswith("Serves 1."), (
        f"second line must state servings: {lines[1]!r}"
    )
    ingredient_block = text.split("\n1. ", 1)[0]
    for ratio in ("200g", "1 egg", "1 tbsp", "1 tsp"):
        assert ratio in ingredient_block, (
            f"ratio {ratio!r} missing from the ingredient block"
        )
    assert lines[-1].startswith("Pro tip:"), (
        "the pro tip must be the card's final line"
    )
    assert "\t" not in text, "card carries tab characters"
    assert text.encode(TEXT_ENCODING).decode(TEXT_ENCODING) == text, (
        "card does not round-trip as UTF-8"
    )


# --- Output ---------------------------------------------------------------


def _chmod_quietly(path: Path, mode: int) -> None:
    """Best-effort permission fix; some filesystems refuse."""
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def write_atomically(destination: Path, text: str) -> None:
    """Write via a temp sibling + rename so no partial file lands."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    _chmod_quietly(destination.parent, DIR_MODE)
    temp_path = destination.with_name(destination.name + ".tmp")
    temp_path.write_text(text, encoding=TEXT_ENCODING, newline="\n")
    _chmod_quietly(temp_path, FILE_MODE)
    os.replace(temp_path, destination)
    _chmod_quietly(destination, FILE_MODE)


def main() -> None:
    card = ENTRY.strip()
    validate_card(card)

    payload = card + "\n"
    write_atomically(OUTPUT_TEXT, payload)

    landed = OUTPUT_TEXT.read_text(encoding=TEXT_ENCODING)
    assert landed == payload, "written entry.txt differs from the card"
    validate_card(landed.strip())
    print(
        f"entry.txt written: {len(card)} chars, "
        f"{len(card.split())} words"
    )


if __name__ == "__main__":
    main()
