"""Compare Sora's NA dot placement against the original in-word layout."""

from check import require


def compare_na_dot(before, after, text, weight, label):
    """Check all columns, allowing only NA's lower dot to move.

    Both callers provide the cluster first and the four position columns
    last. The source comparison also checks glyph IDs. The earlier release
    uses different IDs.
    """
    if "န့" not in text:
        require(before == after, f"{label}: unexpected layout change")
        return 0
    require(len(before) == len(after), f"{label}: changed glyph count")
    # Shaping can reorder marks or form ligatures earlier in a word. Locate
    # each dot by its NA cluster and its position immediately after the base.
    dots = {i + 1 for i, row in enumerate(before[:-1]) if text.startswith("န့", row[0])
            and row[-4] > 0 and before[i + 1][0] == row[0] and before[i + 1][-4] == 0}
    require(len(dots) == text.count("န့"), f"{label}: unexpected NA cluster")
    # In variable fonts the base and mark anchors are rounded separately.
    depth = 176 + (weight - 400) * (40 / 300 if weight < 400 else 24 / 400)
    for i, (old, new) in enumerate(zip(before, after, strict=True)):
        if i in dots:
            require(old[:-2] == new[:-2] and old[-2] - new[-2] == 48
                    and abs(old[-1] - new[-1] - depth) <= 1, f"{label}: unexpected dot shift {old} -> {new}")
        else:
            require(old == new, f"{label}: changed glyph {i} around the dot")
    return len(dots)
