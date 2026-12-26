"""Sora katakana skeletons and their optically narrower counterparts."""

from math import hypot


def draw(d, char: str) -> bool:
    """Draw a base letter. Size, voicing and slant are applied separately."""
    stroke, fit = d.stroke, d.fit
    # The pen strokes in physical units. Corners use the drawing grid.
    stem, bar = d.s / d.factor, d.h

    def sweep(left, corner, control, foot, scale=1):
        """A horizontal or rising head turning sharply into a left sweep.

        Draw the outside and inside edges together to keep a crisp corner
        and a normal cut on the broad terminal, including at half width.
        """
        x, y = left
        u, v = corner
        cx, cy = control
        fx, fy = foot
        dx, dy = (cx - fx) * d.factor, cy - fy
        radius = scale * fit(d.h, d.s) / (2 * hypot(dx, dy))
        ex, ey = dy * radius / d.factor, dx * radius
        a, b = stem * scale / 2, bar * scale / 2
        d.shape((x, y - b), (x, y + b), (u + a, v + b),
                (cx + a, cy - .72 * b, fx + ex, fy - ey),
                (fx - ex, fy + ey), (cx - a, cy + .72 * b, u - a, v - b))

    def return_stem(x, end):
        """Straight shaft with a low, squared-off hook."""
        r = fit(109, 149)
        stroke((x, 734), (x, 151), (x, 43, x - r, 43), (end, 43))

    if char == "ア":
        sweep((110, 653), (830, 653), (781, 474), (fit(615, 686), 330))
        stroke((fit(462, 416), 498), (fit(462, 416), 406),
               (fit(462, 416), 146, 192, 30))
    elif char in "ウワ":
        u, v = (179, 559) if char == "ウ" else (168, 645)
        if char == "ウ":
            stroke((500, 745), (500, v))
        d.rect(u - stem / 2, 305, u + stem / 2, v + bar / 2)
        sweep((u, v), (819, v), (802, 136), (320, 28))
    elif char == "オ":
        stroke((102, 540), (899, 540))
        return_stem(fit(632, 660), 390)
        stroke((fit(632, 660), 540), (438, 267, 111, 102), scale=fit(.98, .88))
    elif char == "カ":
        # The right side bows slightly inwards before its flat foot.
        d.rect(132, 540 - bar / 2, 819 + stem / 2, 540 + bar / 2)
        stroke((819, 540), (819, 180, 782, 50, 600, 50), (511, 50))
        stroke((fit(463, 438), 737), (fit(463, 438), 332, 388, 182, 120, 28))
    elif char == "キ":
        stroke((152, 512), (833, 610))
        stroke((97, 242), (907, 359))
        stroke((416, 738), (570, -4))
    elif char in "クタケ":
        if char == "ケ":
            stroke((317, 730), (275, 503, fit(102, 153), 312))
            stroke((258, 545), (917, 545))
            stroke((fit(634, 665), 545), (634, 201, 266, 28))
        else:
            stroke((393, 738), (319, 506, fit(102, 135), 338), scale=fit(.97, .9))
            sweep((331, 590), (830, 590), (748, 165), (228, 28))
            if char == "タ":
                stroke((fit(325, 379), 391), (570, 279, 788, 96), scale=fit(.96, .86))
    elif char == "サ":
        stroke((80, 516), (920, 516))
        stroke((fit(305, 283), 730), (fit(305, 283), 255))
        x = fit(680, 706)
        stroke((x, 733), (x, 422), (x, 130, 356, 23))
    elif char in "シン":
        # Shallow pairs on シ and upright pairs on ツ keep the two distinct.
        if char == "シ":
            stroke((245, 703), (479, 561))
            stroke((fit(107, 131), 486), (341, 344))
        else:
            stroke((182, 662), (fit(459, 490), 477))
        stroke((143, 42), (622, 127, fit(865, 844), fit(571, 532)))
    elif char in "スヌ":
        if char == "ス":
            sweep((174, 647), (752, 647), (592, 235), (108, 35))
            stroke((572, 351), (733, 193, fit(891, 850), 20))
        else:
            sweep((178, 666), (779, 666), (690, 224), (151, 30))
            stroke((245, 452), (564, 287, 813, 65))
    elif char == "セ":
        sweep((91, 425), (845, 560), (784, 406), (626, 276), scale=fit(1, .89))
        x = fit(351, 322)
        stroke((x, 721), (x, 202), (x, 63, 519, 63), (845, 63))
    elif char in "チテ":
        if char == "チ":
            stroke((172, 611), (552, 617, 782, 719))
            y = 650
        else:
            stroke((189, 677), (813, 677))
            y = 410
        stroke((99, 410), (901, 410))
        stroke((532, y), (532, 365), (532, 139, 255, 27))
    elif char == "ツ":
        scale = fit(.97, .84)
        stroke((137, 618), (238, 370), scale=scale)
        stroke((416, 694), (504, 445), scale=scale)
        sweep_x = fit(827, 841)
        stroke((sweep_x, 667), (sweep_x - 38, 186, 330, 29))
    elif char == "ネ":
        stroke((500, 749), (500, 574))
        sweep((155, 574), (757, 574), (551, 270), (101, 160))
        x = fit(500, d.opt(500, 484, 461))
        stroke((x, fit(329, d.opt(322, 310, 293))), (x, -4))
        stroke((fit(653, 717), 309), (fit(888, 878), 146), scale=fit(.98, .84))
    elif char == "ハ":
        stroke((fit(325, 301), 668), (274, 324, fit(96, 155), 68))
        stroke((fit(595, 621), 661), (774, 359, fit(898, 845), 79))
    elif char == "ヒ":
        x = fit(235, 209)
        stroke((x, 724), (x, 208), (x, 61, 430, 61), (832, 61))
        stroke((x, 389), (567, 454, 811, 581))
    elif char == "フ":
        sweep((134, 649), (823, 649), (763, 173), (262, 30))
    elif char == "ヘ":
        # A short crest between the two diagonals. Draw both edges to
        # prevent the inside of the bend pinching at the heaviest weight.
        a, b = stem * fit(.39, .43), bar * fit(.34, .20)
        left, right = fit(92, 143), fit(908, 855)
        rise = bar * fit(.82, .87)
        top, bottom = 617 + rise + d.opt(24, -5, -32), 617 - rise
        d.shape((left - a, 224 + b), (338 - .25 * a, 519 + .75 * rise),
                (425, top, 546 + .25 * a, 487 + .75 * rise), (right + a, 98 + b),
                (right - a, 98 - b), (468 - .1 * a, 565 - .92 * rise),
                (425, bottom, 392 + .1 * a, 578 - .92 * rise), (left + a, 224 - b))
    elif char == "ホ":
        stroke((122, 545), (878, 545))
        return_stem(500, fit(318, 288))
        stroke((fit(296, 243), 367), (221, 214, fit(97, 133), 96), scale=fit(.96, .87))
        stroke((fit(699, 750), 370), (816, 241, fit(903, 863), 96), scale=fit(.96, .87))
    elif char == "マ":
        sweep((107, 633), (842, 633), (722, 384), (484, 208))
        stroke((229, 403), (514, 203, 680, 24))
    elif char == "ミ":
        stroke((235, 697), (558, 654, 804, 570))
        stroke((198, 430), (514, 386, 763, 304))
        stroke((147, 167), (513, 121, 818, 18))
    elif char == "ム":
        stroke((466, 728), (360, 396, 219, 99))
        stroke((87, 79), (fit(826, 789), 155))
        stroke((651, 417), (789, 211, fit(890, 846), 13))
    elif char == "メ":
        stroke((763, 715), (625, 247, 124, 29))
        stroke((259, 558), (572, 357, 818, 124))
    elif char == "モ":
        stroke((171, 654), (831, 654))
        stroke((107, 388), (894, 388))
        stroke((416, 653), (416, 201), (416, 56, 591, 56), (809, 56))
    elif char == "ヤ":
        sweep((85, 456), (fit(842, 826), 584), (783, 397), (fit(632, 693), 261), scale=fit(1, .91))
        stroke((fit(307, 279), 732), (fit(509, 470), 6))
    elif char == "ユ":
        a, b = stem / 2, bar / 2
        d.shape((204, 608 - b), (204, 608 + b), (727 + a, 608 + b),
                (665 + a, 98), (665 - a, 98), (727 - a, 608 - b))
        stroke((88, 98), (912, 98))
    elif char in "ルレ":
        if char == "ル":
            x = fit(303, 271)
            stroke((x, 681), (x, 400), (x, 162, fit(91, 134), 28))
            x, top, end = fit(584, 565), 712, fit(918, 873)
        else:
            x, top, end = fit(239, 215), 708, 855
        a, b = stem / 2, bar / 2
        mid = (x + end) / 2
        if char == "ル":
            a *= fit(1, .88)
        # Lift the inner join of the steep return on narrow ル.
        lift = fit(1.55, 2.77) if char == "ル" else fit(1.28, 1.51)
        reach = fit(.76, .84) * a if char == "ル" else fit(.54, .83) * a
        d.shape((x - a, top), (x + a, top), (x + a, 55 + lift * b),
                (mid - .23 * a, 138 + lift * b, end - reach, 379 + .6 * b),
                (end + reach, 379 - .6 * b),
                (mid + .30 * a, 138 - b, x - a, 55 - 1.25 * b))
    elif char == "ヰ":
        stroke((131, 549), (876, 549))
        stroke((fit(321, 282), 549), (fit(321, 282), 203))
        stroke((86, 203), (914, 203))
        stroke((fit(673, 705), 730), (fit(673, 705), -3))
    elif char == "ヱ":
        sweep((160, 624), (807, 624), (760, 495), (fit(607, 697), 372))
        stroke((fit(475, 427), 482), (fit(475, 427), 79))
        stroke((85, 79), (915, 79))
    elif char == "ヲ":
        sweep((162, 665), (795, 665), (766, 149), (289, 28))
        stroke((192, 402), (741, 402))
    else:
        return False
    return True
