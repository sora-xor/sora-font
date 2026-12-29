"""Repair wrapped CVT references in the expanded family's static TrueTypes."""


def widen_cvt_references(font):
    """Expand the four script-index vectors in ttfautohint 0.6.1's prep.

    The control value table spans more than 256 entries. These LOOPCALL
    operands are in descending CVT order and use byte pushes, so a later
    block can wrap into the first scripts' alignment zones. Change just
    those pushes to words, retaining every glyph's hint program.
    """
    size = len(font["cvt "].values)
    if size <= 256:
        return
    program = font["prep"].program
    code = list(program.getAssembly())
    functions = []
    for start, op in enumerate(code):
        if not op.startswith("NPUSHB"):
            continue
        end = next(i for i in range(start + 1, len(code)) if not code[i].isdigit())
        if not code[end].startswith("LOOPCALL"):
            raise ValueError("Unexpected TrueType prep instruction after CVT vector")
        func = int(code[end - 1])
        functions.append(func)
        stride = 1 if func == 0 else 2
        if end - start - 3 != stride * int(code[end - 2]):
            raise ValueError("Unexpected CVT vector length")
        # Read from the bottom of the stack. Function 0's zero entries
        # skip scripts with no alignment zone. The other three pushes
        # contain alternating CVT indices and counts.
        last = -1
        for index in range(end - 2 - stride, start, -stride):
            value = int(code[index])
            if not value and func == 0:
                continue
            if value < last:
                value += 256
                code[index] = str(value)
                code[start] = op.replace("NPUSHB", "NPUSHW")
            if not last < value < size:
                raise ValueError(f"Invalid CVT index {value} for function {func}")
            last = value
    if functions != [0, 10, 10, 14]:
        raise ValueError(f"Review unexpected ttfautohint prep layout {functions}")
    program.fromAssembly(code)
