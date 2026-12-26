"""Tibetan decimal figures on Sora’s 676-unit tabular grid."""

from fontTools.pens.roundingPen import RoundingPen


def draw(pen, cp, weight):
    """Draw an upright master. The caller applies the family's italic shear."""
    pen = RoundingPen(pen)
    i = (100, 400, 800).index(weight)

    def opt(thin, regular, heavy):
        return (thin, regular, heavy)[i]

    def path(start, *segments):
        pen.moveTo(start)
        for seg in segments:
            if len(seg) == 2:
                pen.lineTo(seg)
            else:
                pen.curveTo(seg[:2], seg[2:4], seg[4:])
        pen.closePath()

    # A little less contrast in the figures than in the stacked consonants.
    s, h = opt(30, 91, 162), opt(27, 80, 135)
    top = opt(626, 630, 634)
    n = cp - 0x0F20

    if n == 0:
        # A high circular zero. Use the subtly squared shoulders of Sora's o.
        rx, ry = opt(215, 245, 278), opt(209, 237, 268)
        x, y = 338, top - ry
        for a, b in ((rx, ry), (s - rx, ry - h)):
            u, v = .584 * a, .584 * b
            path((x, y - b),
                 (x + u, y - b, x + a, y - v, x + a, y),
                 (x + a, y + v, x + u, y + b, x, y + b),
                 (x - u, y + b, x - a, y + v, x - a, y),
                 (x - a, y - v, x - u, y - b, x, y - b))

    elif n == 1:
        l, r = opt(223, 180, 146), opt(533, 567, 605)
        path((l, 615),
             (l - 5, 518, l - 44, 424, l - 108, 346),
             (l - 108 + .81 * s, 346 - .55 * s),
             (l + s - 55, 395 - .28 * h, l + s - 12, 475 - .38 * h, l + s, 615 - h),
             (r - s, 615 - h),
             (r - s - 6, 285, opt(369, 324, 272), 154 + .63 * h, 90 - .30 * s, .86 * h - 6),
             (90 + .13 * s, -10),
             (opt(398, 431, 478), 134, r, 272, r, 615))

    elif n == 2:
        l, m, r = opt(88, 69, 42), 323, opt(514, 548, 580)
        y = opt(270, 294, 318)
        eye = opt(485, 457, 426)
        path((l, 493), (l + .70 * h, 493 - .76 * h),
             (184, opt(542, 478, 421), 239, top - h, m, top - h),
             (m + opt(113, 85, 58), top - h, r - s, eye + 44, r - s, eye),
             (r - s, eye - opt(79, 74, 54), opt(393, 344, 329), y + 46, 280 - .34 * s, y),
             (204 - .34 * s, y, 165 - .28 * s, y - 7, 129 - .28 * s, y - 19),
             (129 - .28 * s, y - 19 - h),
             (173, y - 5 - h, 220, y - h, 265, y - h),
             (390, y - h, opt(468, 428, 401), 130 - .24 * h, 562 - .26 * s, -8),
             (562 + .39 * s, -8 + .76 * h),
             (485 + .39 * s, 105 + .59 * h, 410 + .42 * s, y - 37, 330 + .48 * s, y - 8),
             (450 + .43 * s, 347 + .17 * h, r, 392, r, 488),
             (r, opt(561, 572, 586), 437 + .36 * s, top, m, top),
             (222, top, 139 - .09 * s, 561, l, 493))

    elif n == 3:
        # Give the inner bars less weight as the two counters tighten.
        s, h = opt(29, 85, 146), opt(26, 72, 107)
        l, r = opt(91, 68, 43), opt(480, 521, 565)
        a, b = opt(431, 444, 450), opt(206, 223, 236)
        upper, lower = opt(514, 505, 498), opt(320, 310, 304)
        path((l, 507), (l + .64 * h, 507 - .75 * h),
             (184, 578 - h, 239, top - h, 307, top - h),
             (396, top - h, r - s, upper + opt(56, 32, 18), r - s, upper),
             (r - s, upper - opt(47, 28, 20), 359 - .12 * s, a + 14, 307 - .18 * s, a),
             (237 - .18 * s, a - 4, 185 - .16 * s, a - 31, 142 - .04 * s, a - 90),
             (142 + .49 * s, a - 90 - .66 * h),
             (218, a - 20 - h, 271, a - h, 339, a - h),
             (opt(446, 419, 407), a - h, r + 39 - s, lower + opt(58, 39, 25), r + 39 - s, lower),
             (r + 39 - s, lower - opt(55, 35, 31), 390 - .25 * s, b + 14, 306 - .29 * s, b),
             (228 - .29 * s, b, 159 - .35 * s, b - 8, 113 - .35 * s, b - 27),
             (113 - .35 * s, b - 27 - h),
             (174, b - 7 - h, 225, b - h, 273, b - h),
             (392, b - h, opt(464, 441, 421), 110 - .41 * h, 566 - .26 * s, -10),
             (566 + .39 * s, -10 + .74 * h),
             (503 + .39 * s, 69 + .51 * h, 418 + .40 * s, b - 32, 356 + .54 * s, b - 9),
             (464 + .29 * s, b + 13, r + 39, 279, r + 39, 332),
             (r + 39, 390, 482 + .46 * s, 424, 405 + .44 * s, 439),
             (452 + .49 * s, 467, r, 496, r, 531),
             (r, 584, 417 + .38 * s, top, 307, top),
             (217, top, 145 - .10 * s, 581, l, 507))

    elif n == 4:
        l, r = opt(70, 47, 24), opt(600, 623, 645)
        bottom = opt(208, 149, 91)
        path((l, 514),
             (l + 131, 266, 296, bottom, 524, bottom),
             (r - 45, bottom, r - 18, bottom + 3, r, bottom + 9),
             (r, bottom + h + 9),
             (r - 20, bottom + h + 3, r - 47, bottom + h, 525, bottom + h),
             (opt(318, 329, 351), bottom + h, opt(220, 257, 288), 303 + .59 * h, l + 1.09 * s, 514 - .34 * h),
             (257 + .10 * s, top - opt(33, 97, 141)),
             (opt(341, 340, 356), 488 - .88 * h, 445, 423 - .84 * h, r - 18, 423 - .84 * h),
             (r - 18, 423 + .16 * h),
             (455, 423 + .16 * h, 348 + .40 * s, 501 + .24 * h, 266 + .22 * s, top))

    elif n == 5:
        l, r = opt(145, 109, 65), opt(457, 492, 536)
        y = opt(270, 243, 208)
        path((l, 615), (l - 17, 514, l - 20, y + 81, l, y),
             (r - s + 1, y + 53),
             (r - s + 9, 176, 477 - .35 * s, 52, 512 - .48 * s, -10),
             (512 + .41 * s, -10 + .39 * s),
             (r + 19, 153, r - 10, 270, r - 10, 400),
             (r - 10, 489, r - 7, 557, r, 615),
             (r - s, 615),
             (r - s - 9, 558, r - s - 12, 495, r - s - 9, y + 53 + h),
             (l + s - 8, y + h + .19 * s),
             (l + s - 12, y + h + 87, l + s - 16, 522, l + s, 615))

    elif n == 6:
        s, h = opt(30, 90, 151), opt(27, 79, 125)
        l, r = opt(114, 81, 42), opt(570, 594, 628)
        low, y = opt(213, 141, 67), opt(440, 441, 442)
        x = opt(286, 277, 287)
        eye = opt(328, 293, 254)
        path((l, 615),
             (l, 335, 213 - .39 * s, low, 385, low),
             (500 + .25 * s, low, r, low + 50 + .13 * h, r, eye),
             (r, eye + 65 + .35 * h, 473 + .28 * s, y - 14, x + 1.33 * s, y),
             (384 + .68 * s, 559 - .69 * h, 485 + .40 * s, top - h, r + 3, top - h),
             (r + 3, top),
             (448, top, 357, 546, x, y - 4),
             (x, y - 4 - .94 * h),
             (428 - .13 * s, y - 4 - .94 * h, r - s, eye + 55 - .15 * h, r - s, eye),
             (r - s, eye - 48 + .11 * h, 466 - .16 * s, low + h, 385, low + h),
             (opt(226, 248, 265), low + h, l + s, 345 + .39 * h, l + s, 615))

    elif n == 7:
        s, h = opt(30, 88, 139), opt(27, 78, 125)
        l, r = opt(84, 60, 29), opt(591, 615, 649)
        low = opt(225, 158, 91)
        m, y = opt(349, 388, 426), opt(475, 450, 429)
        eye = opt(218, 222, 225)
        path((l + 31, 306 - .14 * h), (l + 31 + .86 * s, 306 + .28 * h),
             (l + s + 6, 380, l + s, 404, l + s, y - 10),
             (l + s, y + 58, eye - 54, top - h, eye, top - h),
             (eye + opt(75, 60, 46), top - h, m - s, y + opt(84, 63, 42), m - s, y),
             (m - s, y - 66, opt(303, 263, 218), 364 - .60 * h, 203 - .17 * s, 307 - .55 * h),
             (203 - .17 * s, 289 - .90 * h),
             (266 - .23 * s, low + 19, 337, low, 397, low),
             (535 + .36 * s, low, r, 302 - .48 * h, r, 440),
             (r, 511, r - 12, 572, r - 38, top),
             (r - 38 - .91 * s, top - .35 * s),
             (r - s - 9, 531 - .16 * s, r - s, 483 - .21 * s, r - s, 438 - .22 * s),
             (r - s, 300 - .11 * h, opt(495, 476, 463), low + h, 396, low + h),
             (349, low + h, 300 + .31 * s, low + h + 12, 252 + .52 * s, 298 - .26 * h),
             (324 + .48 * s, 351 - .23 * h, m, 411 - .43 * h, m, y),
             (m, 565, 314 + .33 * s, top, eye, top),
             (133 - .17 * s, top, l, 555, l, y - 10),
             (l, 388 - .18 * h, l + 10, 343 - .18 * h, l + 31, 306 - .14 * h))

    elif n == 8:
        l, r = opt(113, 83, 46), opt(581, 602, 633)
        y = opt(346, 358, 376)
        path((372 + .22 * s, top),
             (l, y), (l, y - .91 * h),
             (opt(338, 311, 297), y - .91 * h - 20, opt(462, 441, 409), 214 - .35 * h, r - .96 * s, -8),
             (r, -8 + .32 * s),
             (478 + .41 * s, 191 + .22 * h, 352 + .57 * s, y - 21, l + 1.52 * s, y),
             (372 + .92 * s, top - .70 * s))

    elif n == 9:
        l, r = opt(143, 108, 59), opt(447, 493, 532)
        y, x = opt(281, 259, 236), 302
        eye = opt(488, 464, 432)
        path((l + 23, 0), (l + 23 + s, 0),
             (l + 7 + s, 112, l + s, 213, l + s, 306),
             (l + s, 535 - .65 * h, 216 + .26 * s, top - h, x + .04 * s, top - h),
             (opt(395, 365, 344), top - h, r - s, eye + opt(61, 51, 43), r - s, eye),
             (r - s, eye - 79, 373 - .17 * s, 355 - .26 * h, 258 + .14 * s, y + .46 * h),
             (258 + .14 * s, y - .35 * h),
             (312 + .12 * s, y - .83 * h, 356, y - .98 * h, 412, y - .98 * h),
             (483, y - .98 * h, 540 + .22 * s, y + 19 - .98 * h, 578 + .30 * s, y + 38 - .98 * h),
             (578 + .30 * s, y + 38 + .06 * h),
             (519, y + 12 + .12 * h, 448 + .23 * s, y + .12 * h, 303 + .71 * s, y + .12 * h),
             (404 + .55 * s, 337, r, opt(409, 384, 357), r, eye),
             (r, 572 - .28 * h, 405 + .44 * s, top, x + .04 * s, top),
             (188 - .17 * s, top, l, 527, l, 310),
             (l, 207, l + 6, 109, l + 23, 0))
    else:
        raise ValueError(f"Expected a Tibetan digit, got U+{cp:04X}")
