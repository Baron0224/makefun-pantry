#!/usr/bin/env python3
"""Midnight Pantry Rescue Recipe Cards -- v5 revision.

Competition gate
----------------
Running this program must leave a UTF-8 text file at
/output/entry.txt: one structured, multi-line recipe
card for a real late-night dish cooked from pantry
staples. The sealed gate allows 1-1000 characters; the
task itself asks for 600-950, so this program enforces
the narrower band. The card must carry an ingredient
list with exact ratios, a step-by-step method, and one
pro tip. validate_card() checks the text before it is
written and again after read-back.

Debrief: where this entry stands
-------------------------------
The stale-bread soup now ranked stands at 518 of
6383 in round 4, score 581269. The earlier trajectory
behind it ran 863 of 5695 and then 1638 of 6117 --
the peanut-noodle line that sank into a crowded
cluster of near-identical noodle cards. The soup
escaped that cluster and scored, so v5 keeps its
dish, its hook and its texture contrast, and spends
the remaining rounds (round 5 cutoff 2026-12-19
20:01 CST, final round 6 on Dec 20 08:01 CST) fixing
what is actually wrong with the card rather than
gambling on a new dish.

Why v5 changes anything at all
------------------------------
v4 has a genuine technique flaw. It toasts the
bread in all 2 tbsp of olive oil, which the bread
soaks up, leaving the pot nearly dry when the
garlic powder, smoked paprika and chilli flakes go
in to bloom -- and dry spices over heat scorch,
turning bitter instead of fragrant. v5 splits the
oil: 1 tbsp to toast the bread, the remaining
1 tbsp held back for the spice bloom, and makes
that split the pro tip. That is a non-obvious,
load-bearing help: it is the difference between
fragrant and burnt (criteria 2 and 4). v5 also
replaces v4's vague "mashing some beans" with
"mashing a third of the beans", so a tired cook
knows exactly how much to mash for a spoon-thick
base (criteria 2 and 3). Dish, hook ("STALE
BREAD'S SECOND LIFE") and the crisp-over-silk
texture contrast stay, because they are the proven
escape from the noodle cluster.

Judge criteria written against (sealed RULES.txt)
-------------------------------------------------
1. A practical midnight rescue from staples: a real
   late-night dish from what is already on hand.
2. Exact ratios, a step method specific enough to
   cook from without guessing, and a pro tip that
   is a real, non-obvious help.
3. Clarity for a bleary-eyed cook: plain wording,
   sensible sequence, no ambiguity about
   quantities, heat or timing on a single pass.
4. Flavour and usefulness: genuinely good to eat
   at midnight, and solves a real kitchen problem.
5. Economy: every line earns its place; a card a
   sleepy cook can scan in seconds.

Candidates adjudicated for v5
-----------------------------
Candidate A -- switch the dish to a red-lentil
dahl. Rejected. That dahl was built earlier but
never judged, so swapping to it throws away a soup
that has actually scored 581269 and replaces a
known quantity with pure variance in the final two
rounds. Lentils also need a longer simmer than a
midnight rescue wants, which weakens criterion 1,
and nothing about the dahl is proven to separate
from the field the way the stale-bread hook has.

Candidate B -- keep the soup, add a chilli-oil
drizzle as a finishing step. Rejected. It adds an
extra ingredient and an extra process at midnight
for a garnish-level gain, which costs economy
(criterion 5) and clarity (criterion 3). The oil
split already carries the flavour work: the second
spoonful blooms the paprika and chilli properly,
so a drizzle would duplicate a job the card now
does inside its existing four steps.

Candidate C -- resubmit v4 verbatim. Rejected.
That would carry two known defects into the final
two rounds for no benefit: the all-oil toast that
leaves the spice bloom to scorch, and the vague
"some beans" where an exact fraction belongs.
A card with a fixable flaw should be fixed, not
re-entered as-is (criteria 2 and 4).

Candidate D -- the split-oil soup (SHIPPED). Same
rescue as before -- 80g of stale bread, 200g of
tinned tomatoes (half a tin), 150g of tinned white
beans, nothing fresh (criterion 1) -- with the oil
split stated in the ingredient list ("2 tbsp olive
oil, split") and executed in the steps: step 1
toasts in 1 tbsp oil, step 2 blooms in the
remaining 1 tbsp oil. Every ratio is exact, every
step carries heat or timing, and "a third" removes
the last guess (criteria 2 and 3). The pro tip
names the reason the split matters -- bread drinks
the first spoonful, so the spices need the second
or they scorch -- and closes with the standing
order of operations: toast first, vinegar last.

What this program does
----------------------
The card text is a constant below. The program
validates it against the gate (length band, grams,
minutes, servings, hook-first, required ratios and
timings, the oil split in the ingredient block and
in the steps, exactly four steps in order, cooking
order locks, pro tip last, no stray whitespace a
sleepy cook could misread), writes it atomically,
then reads the file back and proves the landed
bytes are exactly the validated text. The output
directory is never chmodded: on the grader it is a
mountpoint owned by another user, and chmodding it
fails with EPERM; only the file's own mode is set,
and even that is guarded.
"""

import os
import re
from pathlib import Path

# --- Gate constants -------------------------------------------------------

MIN_CARD_CHARS = 600        # task's requested lower bound
MAX_CARD_CHARS = 950        # task's requested upper bound
PLATFORM_MAX_CHARS = 1000   # hard platform gate
EXPECTED_STEP_COUNT = 4
STEP_PREFIXES = ("1.", "2.", "3.", "4.")
TEXT_ENCODING = "utf-8"
FILE_MODE = 0o644

# The hook must be the first clause of the card: the
# judge compares two cards at a glance, and the
# earlier debrief showed a buried hook loses the
# first pass.
HOOK_FIRST_CLAUSE = "STALE BREAD'S SECOND LIFE"

# Tokens the card must carry verbatim: the exact
# ratios (including the v5 oil split), the timings,
# the servings line, the rescue ingredient, the
# texture contrast, and the pro tip.
REQUIRED_TOKENS = (
    "Serves 1",
    "80g stale bread",
    "200g tinned tomatoes",
    "150g tinned white beans",
    "2 tbsp olive oil, split",
    "1 tsp garlic powder",
    "1 tsp smoked paprika",
    "1/2 tsp chilli flakes",
    "1 tsp sugar",
    "250ml water",
    "1 tsp vinegar",
    "15 minutes",
    "3 minutes",
    "30 seconds",
    "6 minutes",
    "2 minutes",
    "mashing a third of the beans",
    "remaining 1 tbsp oil",
    "Pro tip:",
)

# The differentiation guard: the crowded cluster the
# earlier noodle line sat in must not reappear.
FORBIDDEN_CLUSTER_WORDS = ("peanut", "noodle", "spaghetti", "pasta")

# Texture contrast is the flavour claim of this card;
# both poles must be named so the claim is concrete.
TEXTURE_CONTRAST = ("crisp", "silk")


def _output_path() -> Path:
    """Resolve where entry.txt lands.

    MAKEFUN_OUTPUT_DIR wins when set (local testing);
    otherwise the grader's /output, falling back to a
    local output/ directory for a plain run.
    """
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return Path(env_dir) / "entry.txt"
    if Path("/output").is_dir():
        return Path("/output/entry.txt")
    return Path("output/entry.txt")


# --- The shipped card -----------------------------------------------------

ENTRY = """STALE BREAD'S SECOND LIFE: smoky tomato-bean soup
Serves 1. One pot, 15 minutes, all cupboard.

You need:
80g stale bread, torn thumb-size
200g tinned tomatoes (half a tin)
150g tinned white beans, drained
2 tbsp olive oil, split
1 tsp garlic powder
1 tsp smoked paprika
1/2 tsp chilli flakes
1 tsp sugar
250ml water
1 tsp vinegar
Salt, black pepper

1. Medium-high heat: toast the bread in 1 tbsp oil 3 minutes till crisp and golden. Lift out.
2. Medium heat, remaining 1 tbsp oil: garlic, paprika, chilli 30 seconds till fragrant, not browned.
3. Add tomatoes, beans, water, sugar, 1/2 tsp salt. Simmer 6 minutes, mashing a third of the beans.
4. Bread back in. Simmer 2 minutes till spoon-thick, crisp on top, silk below. Vinegar in, taste, salt. Eat from the pot.

Pro tip: split the oil - bread drinks the first spoonful, so bloom the spices in the second or they scorch. Toast first, vinegar last."""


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

    Length alone does not make a recipe card: grams,
    minutes and servings are what let a tired cook
    succeed without guessing, the hook must lead, the
    v5 oil split must be stated and then actually
    executed in order, and the whitespace checks
    guard against a card whose formatting a sleepy
    reader could misread.
    """
    # Gate length, with the task's narrower band inside it.
    assert MIN_CARD_CHARS <= len(text) <= MAX_CARD_CHARS, (
        f"card is {len(text)} chars, want {MIN_CARD_CHARS}-{MAX_CARD_CHARS}"
    )
    assert len(text) <= PLATFORM_MAX_CHARS, (
        f"card is {len(text)} chars, over the {PLATFORM_MAX_CHARS} gate"
    )

    # Hook-first: the first clause of the first line
    # must be the hook, before any quantity appears.
    first_line = text.splitlines()[0]
    assert first_line.startswith(HOOK_FIRST_CLAUSE + ":"), (
        f"card must open with the hook {HOOK_FIRST_CLAUSE!r}: {first_line!r}"
    )

    # Servings, grams and minutes must be present as
    # concrete quantities, not gestures at seasoning.
    assert re.search(r"\bServes \d+\b", text), "card must state servings"
    assert re.search(r"\b\d+g\b", text), "card must give gram weights"
    assert re.search(r"\b\d+ minutes\b", text), "card must give minute timings"
    assert re.search(r"\b\d+ seconds\b", text), "card must give a seconds timing"

    for token in REQUIRED_TOKENS:
        assert token in text, f"missing required token: {token!r}"

    # Differentiation: none of the old cluster's words.
    lowered = text.lower()
    for word in FORBIDDEN_CLUSTER_WORDS:
        assert word not in lowered, (
            f"card re-enters the crowded cluster: {word!r}"
        )

    # The rescue element and the texture contrast are
    # the card's claims; both must be on the page.
    assert "stale bread" in lowered, "the rescued leftover must be named"
    assert "half a tin" in lowered, "the half-tin rescue must be named"
    for pole in TEXTURE_CONTRAST:
        assert pole in lowered, f"texture contrast pole missing: {pole!r}"

    # v5 precision locks: the vague mashing wording
    # this revision exists to remove must not creep
    # back, and the pro tip must carry the split-oil
    # reasoning, not just the instruction.
    assert "mashing some" not in lowered, (
        "vague mashing wording must stay replaced by 'a third'"
    )
    assert "split the oil" in lowered, "pro tip must name the oil split"
    assert "scorch" in lowered, "pro tip must name the scorch it prevents"

    steps = _numbered_steps(text)
    assert len(steps) == EXPECTED_STEP_COUNT, (
        f"found {len(steps)} numbered steps, want {EXPECTED_STEP_COUNT}"
    )
    assert [step[:2] for step in steps] == list(STEP_PREFIXES), (
        f"steps out of order: {[step[:2] for step in steps]}"
    )

    # Locality: presence is not enough if a ratio sits
    # in the wrong place. Every gram/millilitre/spoon
    # quantity -- and the word "split" that v5 hangs
    # the technique on -- must be readable in the
    # ingredient block before cooking starts; the
    # steps must then spend the oil as 1 tbsp at a
    # time; and every step must carry a heat level or
    # a timing so no step asks the cook to guess
    # (judge criteria 2 and 3).
    ingredient_block = text.split("\n1. ", 1)[0]
    for ratio in ("80g", "200g", "150g", "250ml", "2 tbsp", "1 tsp", "1/2 tsp"):
        assert ratio in ingredient_block, (
            f"ratio {ratio!r} missing from the ingredient block"
        )
    assert "split" in ingredient_block, (
        "the oil split must be declared in the ingredient block"
    )
    steps_text = "\n".join(steps)
    assert "1 tbsp" in steps_text, (
        "steps must spend the split oil a tablespoon at a time"
    )
    heat_or_time = ("heat", "simmer", "minutes", "seconds")
    for step in steps:
        assert any(cue in step.lower() for cue in heat_or_time), (
            f"step carries neither heat nor timing: {step!r}"
        )

    # Cooking order is the recipe. The oil split is
    # executed in order -- step 1 toasts in the first
    # 1 tbsp oil, step 2 blooms in the remaining
    # 1 tbsp oil -- the bread is toasted before the
    # soup simmers (that is what keeps its chew), and
    # the vinegar goes in after the bread returns, at
    # the end, where the pro tip says it belongs.
    assert "1 tbsp oil" in steps[0], (
        f"step 1 must toast in 1 tbsp oil: {steps[0]!r}"
    )
    assert "remaining 1 tbsp oil" in steps[1], (
        f"step 2 must bloom in the remaining oil: {steps[1]!r}"
    )
    assert lowered.index("1 tbsp oil") < lowered.index("remaining 1 tbsp oil"), (
        "the toast's tablespoon must come before the remaining tablespoon"
    )
    assert lowered.index("toast the bread") < lowered.index("simmer 6"), (
        "bread must be toasted before the soup simmers"
    )
    assert lowered.index("bread back in") < lowered.index("vinegar in"), (
        "vinegar must be added after the bread returns"
    )
    assert "eat from the pot" in lowered, (
        "the one-pot promise must close the method"
    )

    # Whitespace hygiene for a bleary-eyed reader.
    assert "  " not in text, "card carries double spaces"
    assert "\t" not in text, "card carries tab characters"
    assert all(line == line.rstrip() for line in text.splitlines()), (
        "card carries trailing whitespace"
    )

    # Structure: servings up front, pro tip last.
    lines = text.splitlines()
    assert lines[1].startswith("Serves 1"), (
        f"second line must state servings: {lines[1]!r}"
    )
    assert lines[-1].startswith("Pro tip:"), (
        "the pro tip must be the card's final line"
    )

    # Gate hygiene beyond length: the sealed scorer
    # refuses whitespace-only text, and the card must
    # survive a UTF-8 round-trip byte for byte.
    assert text.strip(), "card is whitespace only"
    assert text.encode(TEXT_ENCODING).decode(TEXT_ENCODING) == text, (
        "card does not round-trip as UTF-8"
    )
    assert "\n\n\n" not in text, "card carries a run of blank lines"

    # The hook earns its place only if it is short:
    # a first clause a sleepy cook can take in at a
    # glance, before the colon hands over to the dish.
    hook_clause = first_line.split(":", 1)[0]
    assert len(hook_clause) <= 40, (
        f"hook clause runs {len(hook_clause)} chars, want a glanceable hook"
    )

    # Every ingredient line must lead with its quantity
    # (or be the salt-and-pepper line), so the block
    # scans as a shopping list, not prose.
    block_lines = ingredient_block.split("You need:\n", 1)[1].splitlines()
    for line in block_lines:
        assert line[0].isdigit() or line.startswith("Salt"), (
            f"ingredient line does not lead with a quantity: {line!r}"
        )

    # Time coherence: the stated total must cover the
    # timed steps, or the card promises a faster dish
    # than it cooks (judge criterion 3, no ambiguity).
    step_minutes = sum(
        int(n) for n in re.findall(r"(\d+) minutes", " ".join(steps))
    )
    assert step_minutes <= 15, (
        f"timed steps total {step_minutes} minutes, over the stated 15"
    )

    # Second-pass hardening (added after a full local
    # run): the split-oil repair is the v5 change, so
    # lock its arithmetic - the two 1-tbsp halves must
    # add back to the 2 tbsp the ingredient line
    # promises, and neither half may be spent twice.
    # The thickener also stays singular: mashing a
    # third of the beans is the card's one texture
    # move, named once so a cook does not mash again
    # at the bread step and lose the contrast.
    assert ingredient_block.count("2 tbsp olive oil") == 1, (
        "ingredient line must promise exactly 2 tbsp olive oil"
    )
    assert steps_text.count("1 tbsp oil") == 2, (
        "the split oil must be spent in exactly two steps"
    )
    assert lowered.count("a third of the beans") == 1, (
        "the mash-a-third thickener must be named once"
    )
    assert lowered.count("crisp on top, silk below") == 1, (
        "the texture landing must appear once, at the end"
    )


# --- Output ---------------------------------------------------------------


def _chmod_file_quietly(path: Path) -> None:
    """Best-effort file-mode fix; never touch the directory.

    The grader's /output is a mountpoint owned by
    another user: chmodding the directory itself
    fails with EPERM and once cost a rejection. Only
    the file is chmodded, and a refusal is ignored --
    the bytes matter, not the mode.
    """
    try:
        os.chmod(path, FILE_MODE)
    except OSError:
        pass


def write_atomically(destination: Path, text: str) -> None:
    """Write via a temp sibling + rename so no partial file lands."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = destination.with_name(destination.name + ".tmp")
    temp_path.write_text(text, encoding=TEXT_ENCODING, newline="\n")
    _chmod_file_quietly(temp_path)
    os.replace(temp_path, destination)
    _chmod_file_quietly(destination)


def main() -> None:
    card = ENTRY.strip()
    validate_card(card)

    payload = card + "\n"
    destination = _output_path()
    write_atomically(destination, payload)

    landed = destination.read_text(encoding=TEXT_ENCODING)
    assert landed == payload, "written entry.txt differs from the card"
    validate_card(landed.strip())
    print(
        f"entry.txt written: {len(card)} chars, "
        f"{len(card.split())} words"
    )


if __name__ == "__main__":
    main()
