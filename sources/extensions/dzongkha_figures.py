"""Geometric Tibetan figures, shads and opening ornaments for Sora."""

DIGITS = "༠༡༢༣༤༥༦༧༨༩"
CHARS = DIGITS + "༼༽༄༅༆༈༉༊࿐࿑༒࿒࿓࿔༶྾྿་༌།༎༏༐༑༔༴"


def _digit(p, c):
    # Set the short figures high, keeping zero round and the long tails
    # of one, three, five, eight and nine near the same lower alignment.
    if c == "༠":
        p.oval(338, 412, 193, 187)
    elif c == "༡":
        p.rect(223 - p.s/2, 630 - p.h, 502 + p.s/2, 630)
        p.stroke((223, 607), (223, 498, 185, 393, 119, 332))
        p.stroke((502, 604), (502, 345, 392, 181, 129, 96))
    elif c == "༢":
        p.stroke((104, 473), (152, 554, 234, 604, 328, 604),
                 (418, 604, 472, 553, 472, 480), (472, 386, 366, 298, 236, 298))
        p.stroke((147, 284), (313, 333, 455, 264, 576, 115))
    elif c == "༣":
        p.stroke((98, 492), (162, 568, 229, 612, 321, 612),
                 (402, 612, 445, 574, 445, 521), (445, 459, 398, 422, 306, 422))
        p.stroke((186, 359), (228, 406, 275, 422, 339, 422),
                 (417, 422, 464, 382, 464, 322), (464, 260, 412, 218, 314, 218))
        p.stroke((142, 201), (313, 251, 450, 194, 569, 60))
    elif c == "༤":
        # An angular joint opens out into two parallel sweeps.
        h = p.h / 2
        p.shape((112 - 1.4*h, 468 + .35*h), (290 + .35*h, 580 + 1.4*h),
                (364 + .3*h, 453 + h, 439, 408 + h, 595, 408 + h),
                (595, 408 - h), (439, 408 - h, 364 - .3*h, 453 - h, 290 - .35*h, 580 - 1.4*h),
                (112 + 1.4*h, 468 - .35*h),
                (206 + h, 286 + h, 337, 202 + h, 615, 202 + h),
                (615, 202 - h), (337, 202 - h, 206 - h, 286 - h, 112 - 1.4*h, 468 + .35*h))
    elif c == "༥":
        p.rect(164 - p.s/2, 306 - p.h/2, 164 + p.s/2, 630)
        p.rect(164, 306 - p.h/2, 421, 306 + p.h/2)
        p.stroke((410, 630), (410, 379, 393, 258, 514, 89))
    elif c == "༦":
        p.stroke((126, 621), (126, 322, 204, 179, 371, 179),
                 (463, 179, 512, 232, 512, 305), (512, 385, 433, 433, 293, 433))
        p.stroke((293 + p.s/2, 433), (326 + p.s/2, 526, 442, 612, 559, 612))
    elif c == "༧":
        p.stroke((139, 352), (117, 384, 108, 410, 108, 443),
                 (108, 535, 154, 582, 229, 582), (300, 582, 347, 530, 347, 458),
                 (347, 379, 306, 317, 226, 254))
        p.stroke((252, 259), (291, 222, 332, 209, 389, 209),
                 (505, 209, 567, 302, 567, 426), (567, 502, 549, 558, 506, 618))
    elif c == "༨":
        h = p.h / 2
        p.shape((433 - .75*h, 618 + .75*h), (433 + .75*h, 618 - .75*h),
                (128 + 1.4*h, 338 + h),
                (345 + h, 329 + h, 489 + h, 228 + h, 568 + h, 73 + .5*h),
                (568 - h, 73 - .5*h),
                (489 - h, 228 - h, 345 - h, 329 - h, 128 - .75*h, 338 - h),
                (128 - .75*h, 338 + .9*h))
    elif c == "༩":
        p.stroke((190, 84), (173, 147, 160, 253, 160, 352),
                 (160, 525, 234, 609, 345, 609), (426, 609, 480, 556, 480, 476),
                 (480, 390, 409, 296, 285, 296))
        # The return stroke starts just inside the bowl. Coincident square
        # ends otherwise create a duplicate vertical edge in the variable.
        p.stroke((291, 296), (390, 296, 451, 286, 565, 340))


def _tsheg(p, x, top, scale=1):
    # A flat head and short bevels distinguish the tsheg from a middle dot.
    r = p.opt(45, 73, 90) * scale
    p.shape((x - r, top), (x + r, top), (x + .57*r, top - 1.6*r),
            (x - .57*r, top - 1.6*r))


def _shad(p, x, top):
    width = p.s / 2
    head = width + p.opt(28, 34, 32)
    p.shape((x - head, top), (x + head, top), (x + width, top - 95),
            (x + width, -205), (x - width, -205), (x - width, top - 95))


def _yig_mgo(p, c):
    # Match each initial curl to the closing spiral at the same height.
    closing = c in "༅࿔"
    doubled = c not in "࿓࿔"
    x = 302 if closing else 700
    y = 435 if doubled else 392
    # Draw each continuous sweep in one contour, including its curl.
    start = (64, y - 55) if closing else (58, y + 295)
    entry = (91, y - 145, 175, y - 179, x, y - 179) if closing else (300, y + 221, 404, y - 179, x, y - 179)
    p.stroke(start, entry, (x + 125, y - 179, x + 204, y - 105, x + 204, y + 8),
             (x + 204, y + 120, x + 135, y + 187, x + 34, y + 187),
             (x - 41, y + 187, x - 92, y + 145, x - 92, y + 79),
             (x - 92, y + 19, x - 38, y - 11, x + 59, y + 7), scale=.84)
    if doubled:
        start = (67, 195) if closing else (58, 537)
        entry = (98, 112, 175, 80, x, 80) if closing else (281, 458, 398, 80, x, 80)
        p.stroke(start, entry, (x + 99, 80, x + 170, 124, x + 219, 195), scale=.84)
    if c == "༆":
        _shad(p, x, -13)
    return x + 300


def _scroll(p, c):
    x = {"༉": 64, "༊": 271, "࿐": 163, "࿑": 64}[c]
    y = {"࿐": 437, "࿑": 671}.get(c, 570)
    p.stroke((x, y - 119), (x + 89, y - 28, x + 154, y, x + 231, y),
             (x + 320, y, x + 366, y - 45, x + 366, y - 111),
             (x + 366, y - 163, x + 341, y - 201, x + 289, y - 228), scale=.85)
    for dy in (0, 177):
        p.stroke((x + 64, y - 271 - dy),
                 (x + 201, y - 155 - dy, x + 355, y - 202 - dy, x + 473, y - 371 - dy),
                 scale=.85)
    if c == "༊":
        p.stroke((x + 447, 740), (358, 859, 88, 680, 88, 330),
                 (88, -23, 410, -257, 799, -79), scale=.85)
    elif c == "࿐":
        p.stroke((55, 561), (193, 745, 461, 750, 702, 582),
                 (952, 408, 1159, 398, 1365, 537))
        return 1424
    elif c == "࿑":
        p.stroke((x + 47, 43), (x + 137, 135, x + 299, 113, x + 299, 25),
                 (x + 299, -20, x + 245, -58, x + 173, -62), scale=.77)
        p.stroke((x + 173 + .33*p.s, -50), (x + 183, -147, x + 299, -185, x + 426, -201), scale=.77)
    return x + 551


def _knot(p, x, y):
    p.stroke((x - 152, y - 63), (x - 152, y + 88, x + 27, y + 144, x - 13, y - 60),
             (x + 108, y - 70, x + 152, y - 20, x + 152, y + 89), scale=.66)


def draw(p, char):
    if char in DIGITS:
        _digit(p, char)
        return 676
    if char in "༄༅༆࿓࿔":
        return _yig_mgo(p, char)
    if char in "༉༊࿐࿑":
        return _scroll(p, char)
    if char in "༼༽":
        def x(a):
            return a if char == "༼" else 655 - a
        r = p.s / 2
        h = p.h / 2
        p.shape((x(559 - r), 864),
                (x(559 - r), 670 + h, x(340 - r), 797 + h, x(340 - r), 534 + h),
                (x(46 - r), 478 + h, x(378 - r), -184 + h, x(66), -184 + h),
                (x(66), -184 - h),
                (x(378 + r), -184 - h, x(46 + r), 478 - h, x(340 + r), 534 - h),
                (x(340 + r), 797 - h, x(559 + r), 670 - h, x(559 + r), 864))
        return 655
    if char in "་༌࿒":
        _tsheg(p, 129, 630)
        if char == "࿒":
            _tsheg(p, 129, 330)
        return 258
    if char in "།༎༏༐༑":
        dots = {"།": 0, "༎": 0, "༏": 1, "༐": 2, "༑": 2}[char]
        x = 236 if char == "༑" else 143
        if char == "༑":
            _tsheg(p, x - 110, 630)
            _tsheg(p, x + 110, 630)
        elif dots:
            _tsheg(p, x, 630)
        if dots == 2:
            _tsheg(p, x, 431)
        _shad(p, x, 630 - 199*dots)
        if char == "༎":
            _shad(p, x + 252, 630)
            return 2*x + 252
        return 2*x
    if char == "༴":
        _tsheg(p, 182, 630)
        for y in (395, 180):
            p.stroke((65, y), (188, y, 262, y - 65, 297, y - 143))
        return 393
    if char == "༔":
        for y in (550, 78):
            p.oval(212, y, 114, 114, scale=.81)
        p.rect(64, 314 - .39*p.h, 360, 314 + .39*p.h)
        return 424
    if char in "༶྾྿":
        if char != "༶":
            p.stroke((82, 33), (682, 633))
            p.stroke((82, 633), (682, 33))
        if char != "྾":
            for x, y in ((382, 587), (636, 333), (382, 79), (128, 333)):
                p.disc(x, y, p.opt(35, 58, 79))
        return 764
    if char == "༈":
        _knot(p, 271, 560)
        for y in (364, 175):
            for sign in (1, -1):
                p.stroke((271 + 204*sign, y), (271 + 113*sign, y, 271 + 18*sign,
                                               y - 51, 271, y - 144), scale=.85)
        p.rect(271 - p.s/2, -205, 271 + p.s/2, 61)
        return 542
    if char == "༒":
        p.oval(632, 777, 76, 95, scale=.64)
        p.stroke((458, 684), (501, 563, 763, 563, 806, 684), scale=.72)
        for x in (434, 566, 698, 830):
            _tsheg(p, x, 510, .58)
        for x in (58, 933):
            p.rect(x, 465 - p.h/2, x + 273, 465 + p.h/2)
        _knot(p, 632, 271)
        _shad(p, 632, 104)
        return 1264
    raise ValueError(f"Unknown Tibetan figure or mark {char}")
