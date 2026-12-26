"""Uchen letters and conjuncts drawn on Sora's 1,000-unit grid.

The headline sits just above the Latin x-height, leaving room for upper
vowels. Short bowls stop high to leave space for subjoined forms. The
lower end of each drawing is the join for a following ra, ya, wa or u.
"""

LETTERS = "ཀཁགངཅཆཇཉཏཐདནཔཕབམཙཚཛཝཞཟའཡརལཤསཧཨཊཋཌཎཥ"
HEAD = 620
WIDTH = 680
MIRROR = dict(zip("ཊཋཌཎཥ", "ཏཐདནཤ"))


def _bar(p, left=55, right=625):
    p.rect(left, HEAD - p.h, right, HEAD)


def _flag(p):
    """Tsa phru rising from the right edge of ca, cha and ja."""
    # Move the flag outward as the vowels thicken so i and e clear
    # the upright at ExtraBold.
    x = p.opt(551, 560, 589)
    p.stroke((x, HEAD - p.h / 2), (x, 724), scale=.74)
    p.stroke((x - .37 * p.s, 724), (622, 724, 652, 744, 688, 785), scale=.82)


def _lower_bowl(p, left, y, right, end):
    """The open rising counter shared by ga, ba and the lower ra."""
    p.stroke((left, y), (left + (right-left)*.57, y, right - 96, end + 123, right, end))


def _letter(p, char, end, lower_ra=False):
    """Return the lower join, in the upright coordinate system."""
    if char in MIRROR:
        x, y = _letter(p.fit(sx=-1, dx=WIDTH), MIRROR[char], end)
        return WIDTH - x, y
    t = HEAD - p.h / 2
    s = p.s / 2
    right = 555
    foot = 100
    if char in "ཙཚཛ":
        _flag(p)
        char = dict(zip("ཙཚཛ", "ཅཆཇ"))[char]

    if char == "ཀ":
        _bar(p)
        p.stroke((206, t), (206, 444, 178, 359, 83, 277))
        p.stroke((368, t), (368, 116))
        p.stroke((right, t), (right, end))
        return right, end
    if char == "ཁ":
        # Short left stem, open space beneath it for the subjoined ya.
        _bar(p, 111 - s)
        p.stroke((111, t), (111, 69))
        p.stroke((414, t), (368, 511, 322, 395, 303, 302))
        _lower_bowl(p, 303 - s * .93, 321, right, foot)
        p.stroke((right, t), (right, foot - p.h * .28))
    elif char == "ག":
        _bar(p)
        p.stroke((204, t), (151, 508, 119, 399, 100, 294))
        _lower_bowl(p, 100 - s * .95, 309, 372, 148)
        p.stroke((372, t), (372, 127))
        p.stroke((right, t), (right, end))
        return right, end
    elif char in "ངཇད":
        _bar(p, 75, 568 if char != "ཇ" else 591)
        y = 299 if char != "ཇ" else 247
        p.stroke((210, t), (145, 504, 111, y + 115, 104, y - 18))
        if char == "ཇ":
            p.stroke((135, 421), (505, 421))
        if char == "ད":
            p.stroke((104 - s, y), (453, y, right, y - 41, right, end))
            return right, end
        _lower_bowl(p, 104 - s, y, right, 72)
        return right, 72
    elif char == "ཅ":
        _bar(p, 95, 568)
        p.stroke((360, t), (409, 480, 390, 364, 256, 364),
                 (189, 364, 135, 389, 78, 427))
        p.stroke((94, 416), (185, 234, 286, 141, 399, 141),
                 (494, 141, 567, 198, 567, 283),
                 (567, 372, 496, 423, 407, 423), (337, 423, 319, 364, 250, 364))
        return 399, 117
    elif char == "ཆ":
        _bar(p, 85, 595)
        p.stroke((340, t), (340, 279))
        p.oval(220, 260, 120, 133)
        p.oval(460, 260, 120, 133)
        return 460, 112
    elif char == "ཉ":
        p.stroke((153, 337), (92, 476, 191, 580, 302, 580),
                 (398, 580, 454, 522, 454, 451),
                 (454, 322, 220, 328, 220, 207), (220, 137, 269, 99, 340, 99))
        if end > 0:
            p.stroke((341, 347), (478, 347, 540, 256, 511, 176), (492, 106, 464, 67, 417, 26))
            return 417, 26
        p.stroke((341, 347), (478, 347, 554, 261, 518, 119),
                 (487, 0, 393, end + 90, 293, end))
        return 293, end
    elif char in "ཏཧ":
        _bar(p, 140 - s, 588)
        if char == "ཏ":
            p.stroke((140, t), (140, 210))
            x = 130
        else:
            p.stroke((238, t), (154, 507, 124, 416, 107, 333))
            p.stroke((107 - s, 343), (206, 343, 289, 293, 353, 192))
            x = 238
        # The short form must end on the lower ra's sweep. A gap here is
        # easily hidden by the heavier masters but visible in Thin.
        join = 355 if lower_ra else 405 if end > 0 else 279
        tip = end - 35 if lower_ra else end
        p.stroke((x + 12, 293), (301, 459, 535, 430, 535, 236),
                 (535, 166 if end > 0 else 83, join + 96, tip + (32 if end > 0 else 124), join, tip))
        return join, end
    elif char == "ཐ":
        _bar(p, 120, 621)
        p.stroke((right, t), (right, foot - 20))
        p.stroke((184, t), (120, 489, 160, 378, 297, 378),
                 (416, 384, 491, 429, right, 498))
        p.stroke((409, 403), (286, 352, 162, 297, 106, 193))
        _lower_bowl(p, 99 - s * .7, 208, right, foot)
    elif char in "ནཞ":
        _bar(p, 208 if char == "ཞ" else 68, 607)
        if char == "ཞ":
            p.stroke((234, t), (97, 487, 80, 291, 153, 131))
            p.oval(379, 330, 130, 119, scale=.87)
            p.stroke((486, t), (543, 455, 529, 371, 501, 288))
            p.stroke((435, 433), (544, 376, 570, 170, 570, end))
            return 570, end
        p.oval(252, 319, 156, 149)
        p.stroke((323, t), (389, 502, 408, 402, 408, 319))
        p.stroke((305, 460), (505, 415, right, 124, right, end))
        return right, end
    elif char in "པཕབ":
        _bar(p, 64, 624 if char == "བ" else 289)
        if char != "བ":
            _bar(p, 467, 624)
        p.stroke((193, t), (145, 509, 111, 394, 99, 285))
        _lower_bowl(p, 99 - s, 305, right, foot)
        if char == "ཕ":
            p.stroke((270, 286), (359, 422, 448, 491, right, 538), scale=.88)
        p.stroke((right, t), (right, foot - 21))
    elif char == "མ":
        _bar(p, 64, 389)
        _bar(p, 475, 625)
        p.stroke((right, t), (right, foot - 20))
        p.oval(235, 319, 139, 137)
        p.stroke((283, t), (357, 509, 374, 417, 374, 320))
        p.stroke((287, 446), (440, 380, 466, 215, right, foot))
    elif char in "ཝལའ":
        _bar(p, 176, 595 if char == "འ" else 371)
        if char == "ཝ":
            # On wa the pennant is level with the headline so a vowel
            # clears the right stem, even in a heavy italic.
            p.stroke((551 - s, 549), (608, 549, 632, 555, 662, 584), scale=.8)
        if char == "ལ":
            _bar(p, 468, 625)
        x = 430 if char == "འ" else 305
        p.stroke((198, t), (88, 474, 76, 336, 147, 217))
        if char == "ཝ":
            p.stroke((x, t), (x + 32, 507, x + 34, 455, x + 19, 386))
        else:
            p.stroke((x, t), (x + 77, 472, x + 54, 379, x - 26, 273))
        if char == "ཝ":
            p.stroke((551, 549), (551, foot - 20))
            p.stroke((245, 400), (right, 400))
            p.stroke((327, 407), (266, 320, 237, 279, 224, 211))
            _lower_bowl(p, 224 - s, 221, right, foot)
        elif char == "ལ":
            p.stroke((right, t), (right, foot - 20))
            _lower_bowl(p, 221, 299, right, foot)
        else:
            _lower_bowl(p, 242, 310, right, 75)
            return right, 75
    elif char == "ཟ":
        _bar(p)
        p.stroke((right, t), (right, foot - 21))
        p.stroke((94, 399), (287, 399, 449, 387, right, 322))
        _lower_bowl(p, 71, 218, right, foot)
    elif char == "ཡ":
        _bar(p, 51, 210)
        _bar(p, 273, 402)
        _bar(p, 475, 625)
        p.stroke((right, t), (right, foot - 21))
        p.stroke((145, t), (80, 448, 84, 270, 230, 270),
                 (371, 270, 393, 442, 336, t))
        _lower_bowl(p, 353, 353, right, foot)
    elif char == "ར":
        _bar(p, 82, 581)
        p.stroke((308, t), (355, 508, 365, 381, 322, 265))
        _lower_bowl(p, 71, 339, right, 64)
        return right, 64
    elif char == "ཤ":
        p.oval(376, 431, 190, p.opt(152, 148, 132))
        p.stroke((566, HEAD), (566, end))
        p.stroke((186, 431), (186, 176))
        p.stroke((43, 213), (156, 213, 193, 175, 248, 97))
        return 566, end
    elif char in "སཨ":
        _bar(p, 492, 633)
        p.stroke((right, t), (right, foot - 21))
        if char == "ས":
            _bar(p, 53, 396)
            p.stroke((210, t), (308, 521, 474, 275, right, foot))
            p.stroke((221, t), (144, 475, 116, 434, 93, 356))
            p.stroke((91 - s * .83, 371), (187, 346, 266, 284, 332, 183))
        else:
            _bar(p, 33, 174)
            _bar(p, 240, 420)
            # Open the triangular counter between the diagonals in bold.
            p.stroke((p.opt(302, 313, 339), t), (p.opt(427, 439, 467), 483, 506, 242, right, foot), scale=.88)
            p.stroke((p.opt(310, 300, 282), t), (p.opt(216, 207, 181), 397), scale=.78)
            p.stroke((p.opt(202, 192, 166), 420), (305, 420, 363, 369, 363, 293),
                     (363, 217, 313, 168, 241, 168),
                     (117, 168, 44, 356, 115, t))
    else:
        raise ValueError(char)
    return right, foot


def _subjoined(p, char, x, y):
    """Use distinct subscribed ya, ra, la and wa instead of shrunken bases."""
    if char == "ྱ":
        p.stroke((x, y + 14), (x - 113, y - 109, 308, y - 130, 91, y - 19), scale=.82)
        p.stroke((97, y - 19), (237, y - 331, 364, y - 343, 601, y - 127), scale=.82)
        return 497, y - 206
    if char == "ྲ":
        if x < 430:
            p.stroke((103, y + 3), (296, y + 3, 395, y - 35, 513, y - 131))
            return 513, y - 131
        p.stroke((x, y + 15), (x, y - 209))
        _lower_bowl(p, 84, y - 81, x, y - 183)
        return x, y - 183
    if char == "ྭ":
        p.shape((x + p.s * .42, y + 65), (x + p.s * .42, y - 252),
                (x - 258, y - 97))
        d = p.opt(22, 51, 69)
        p.shape((x - .57*d, y + 65 - 1.76*d), (x - .57*d, y - 252 + 1.76*d),
                (x - 258 + 1.85*d, y - 97), counter=True)
        return x, y - 220
    if char == "ླ":
        child = p.fit(.93, .65, 39, y - HEAD * .65)
        _letter(child, "ལ", -205)
        return 566, y - 342
    raise ValueError(char)


def _u(p, x, y):
    """Sweep the lower vowel back towards the left under the column."""
    join = x
    x = min(524, max(x, 422))
    # Keep the left tip clear of the upper tier as both strokes thicken.
    drop = p.opt(49, 94, 130)
    p.stroke((120, y - drop), (231, y - p.opt(137, 174, 202), x - 130, y - 276, x - 25, y - 276),
             (x + 44, y - 276, x + 90, y - 227, x + 90, y - 166),
             (x + 90, y - 88, x + 12, y - 54, x - 85, y - 98), scale=.87)
    p.stroke((join, y + 12), (x - 23, y - 91), scale=.8)


def draw(p, stack):
    """Compose a stack. Only the crowded tiers narrow, never the whole column."""
    lower_u = stack.endswith("ུ")
    body = stack.removesuffix("ུ")
    prefix = ""
    if len(body) > 1 and body[0] in "རལས" and body[1] not in "ྱྲླྭ":
        prefix = body[0]
        body = chr(ord(body[1]) - 0x50) + body[2:]
    root, subs = body[0], body[1:]
    if prefix == "ར" and root != "ཉ":
        # Short ra has a central stem, not the full standalone lower sweep.
        top = 438
        _bar(p, 107, 453 if root in "ཙཛ" else 494)
        p.stroke((315, HEAD - p.h / 2), (315, top - 15))
    elif prefix:
        top = 305
        _letter(p.fit(.97, .61, 10, HEAD * .39), prefix, -210)
    else:
        top = HEAD

    # Reserve vertical space for each lower tier, leaving the counter of
    # the root as large as possible. Keep joins inside the headline below.
    space = (248 if lower_u else 0) + sum({"ྱ": 265, "ྲ": 215, "ླ": 356, "ྭ": 265}[c] for c in subs)
    # Keep a deeper baseline for a stacked u than for ya on its own.
    room = top + (135 if subs and not lower_u else 215)
    if lower_u and root in "ངཇཉཛ":
        room -= 53
    factor = min(1, room / (520 + space))
    if prefix and not space:
        factor = min(1, room / (750 if root in "ཉཏཧ" else 650))
    sy = factor
    child = p.fit(1, sy, 0, top - HEAD * sy)
    # In small tiers recover some horizontal weight while keeping the white
    # gaps open. A shallower stroke has extra room alongside the next tier.
    child.h *= 1 + (1 - sy) * .32
    child.s *= 1 - (1 - sy) * .36
    end = 100 if space else HEAD - room / sy
    x, y = _letter(child, root, end, lower_ra=subs.startswith("ྲ"))
    for sub in subs:
        x, y = _subjoined(child, sub, x, y)
    if lower_u:
        _u(child, x, y)
    return WIDTH
