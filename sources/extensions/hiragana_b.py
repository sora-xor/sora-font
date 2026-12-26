"""Hiragana from な to ん, drawn on Sora's upright master grid."""


def _side(d):
    """The bowed left stem of に, は and ほ, with its clipped inward foot."""
    if d.half:
        # The kick would run into the bowl, so let the stem itself turn in.
        d.stroke((171, 718), (123, 475, 107, 268, 153, 12), scale=.82)
        return
    x, r = 137, d.s * .46
    d.shape((x + 46 - r, 718), (x - 6 - r, 455, x - r, 295),
            (x + 5 - r, 145, x + 32 - r, 12), (x + 32 + r, 12),
            (x + r + 87, 191), (x + 88, 208), (x + r + 8, 105 + .8 * r),
            (x + r, 184, x + r, 295), (x + r, 493, x + 46 + r, 718))


def _loop(d, x, top, left, right, high, scale):
    """Vertical to oval to diagonal. Leave a clear exit above the baseline."""
    low = d.opt(15, 33, 49)
    mid, center = (low + high) / 2, (left + x) / 2
    dx, dy = (x - left) * .29, (high - low) * .29
    d.stroke((x, top), (x, mid),
             (x, mid - dy, center + dx, low, center, low),
             (center - dx, low, left, mid - dy, left, mid),
             (left, mid + dy, center - dx, high, center, high),
             (center + dx, high, right - 136, 214, right, 88), scale=scale)


def _shoulder(d, left, tip, tangent, scale):
    """Match a clipped upper corner to the descending stroke's outer edge."""
    x, y = tip
    dx, dy = x - tangent[0], y - tangent[1]
    length = ((dx * d.factor) ** 2 + dy ** 2) ** .5
    width = (d.h + (d.s - d.h) * (dy / length) ** 2) * scale / 2
    a, b = dy * width / length / d.factor, dx * d.factor * width / length
    r = d.h * scale / 2
    return [(left, y + r), (x, y + r), (x + a, y - b)], a, b, r


def _turn(d, left, right, end, scale):
    """Flat top turning sharply back into the diagonal of る, ろ and ゑ."""
    top, a, b, r = _shoulder(d, left, (right, 682), end, scale)
    slope = (right - end[0]) / (682 - end[1])
    d.shape(*top, (end[0] + a, end[1] - b), (end[0] - a, end[1] + b),
            (right - a - slope * (r + b), 682 - r), (left, 682 - r))


def _hook(d, left, tip, tangent, scale):
    """Short top strokes that turn into curves in ひ, み and ゐ."""
    top, a, _, r = _shoulder(d, left, tip, tangent, scale)
    x, y = tip
    d.shape(*top, (x - a, y - r), (left, y - r))


def draw(d, char: str) -> bool:
    fit, opt = d.fit, d.opt
    # Close crossings need less ink, especially in the narrow bold.
    normal = fit(opt(1, .96, .92), opt(1, .96, .89))
    close = fit(opt(.98, .91, .84), opt(.95, .83, .72))
    dense = fit(opt(.96, .88, .76), opt(.92, .78, .64))

    if char == "な":
        d.stroke((97, 551), (341, 551, 531, 576), scale=normal)
        d.stroke((351, 741), (314, 516, 242, 300, fit(116, 137), fit(146, 224)), scale=normal)
        d.stroke((662, 614), (780, 552, fit(898, 861), 461), scale=close)
        _loop(d, fit(634, 653), 427, fit(331, 343), fit(897, 874), 252, close)
    elif char == "に":
        _side(d)
        d.stroke((fit(432, 395), 596), (663, 606, 858, 600))
        d.stroke((444, 288), (421, 238, 415, 209, 415, 176),
                 (415, 97, 478, 66, 610, 66), (712, 66, 790, 73, 883, 91), scale=normal)
    elif char in "ぬめ":
        # The diagonal cuts across the left bowl, stopping inside it for ぬ.
        is_nu = char == "ぬ"
        x, end = (541, (339, 180)) if is_nu else (580, (484, 135))
        bowl = fit(842, 855)
        start = fit(162, 156)
        d.stroke((start, 646), (204, 448, 257, 286, *end), scale=dense if is_nu else close)
        finish = [
            (bowl, 137, 771, 42, 646, 42), (580, 42, 541, 81, 541, 147),
            (541, 212, 583, 252, 656, 252), (731, 252, 825, 190, fit(910, 889), 89),
        ] if is_nu else [(bowl, 183, 735, 63, 523, 31)]
        d.stroke((x, 739), (x - 46, 349, 325, 71, 216, 71),
                 (151, 71, 111, 129, 111, 220), (111, 437, 309, 567, 531, 567),
                 (728, 567, bowl, 466, bowl, 305), *finish, scale=dense if is_nu else close)
    elif char in "ねれわ":
        # All three use the same left join and a stem that reaches the baseline.
        x = fit(303, 309)
        d.stroke((x, 740), (x, -3), scale=close)
        d.stroke((97, 552), (x, 574), scale=close)
        d.stroke((x, 570), (fit(93, 132), 169), scale=close)
        if char == "れ":
            d.stroke((x, 384), (415, 515, 546, 600, 650, 600),
                     (734, 600, 771, 554, 754, 469), (704, 209),
                     (684, 107, 715, 64, 772, 64), (813, 64, 854, 88, fit(902, 875), 134), scale=close)
        elif char == "ね":
            d.stroke((x, 384), (411, 513, 531, 588, 636, 588),
                     (766, 588, 825, 502, 825, 330), (825, 133, 765, 41, 626, 41),
                     (539, 41, 482, 80, 482, 146), (482, 209, 533, 253, 616, 253),
                     (709, 253, 835, 188, fit(915, 891), 88), scale=dense)
        else:
            d.stroke((x, 384), (389, 473, 518, 537, 631, 537),
                     (777, 537, 864, 462, 864, 332), (864, 172, 744, 75, 516, 46), scale=normal)
    elif char == "の":
        left, right = fit(113, 139), fit(873, 852)
        d.stroke((529, 691), (494, 429, 379, 106, 255, 106),
                 (184, 106, left, 199, left, 321), (left, 546, 268, 691, 510, 691),
                 (736, 691, right, 567, right, 368), (right, 181, 754, 68, 524, 39), scale=fit(normal, close))
    elif char in "はほ":
        _side(d)
        x = fit(681, 707)
        if char == "ほ":
            d.stroke((382, 684), (650, 684, 855, 701), scale=close)
            d.stroke((362, 452), (636, 452, 875, 472), scale=close)
            _loop(d, x, 692, fit(391, 397), fit(904, 878), 239, close)
        else:
            d.stroke((360, 521), (643, 521, 875, 547), scale=close)
            _loop(d, x, 726, fit(391, 397), fit(904, 878), 246, close)
    elif char == "ひ":
        _hook(d, 99, (398, 643), (246, 507), normal)
        d.stroke((398, 643), (246, 507, 178, 365, 178, 249),
                 (178, 107, 258, 34, 407, 34), (611, 34, 705, 173, 705, 445),
                 (705, 540, 695, 629, 677, 704), scale=normal)
        d.stroke((677, 704), (719, 528, 790, 401, fit(909, 858), 308), scale=normal)
    elif char == "ふ":
        # A clipped corner makes a single coherent elbow at heavy weights.
        a, b = d.s * fit(.25, .66) * close, d.h * fit(.44, .35) * close
        c = d.s * fit(.6, 1.08) * close
        d.shape((337 - a, 710 - b), (337 + a, 710 + b),
                (489 + a, 666 + b, 636 + c * .64, 588 + b * .56),
                (636 + c * .64, 588 - b * .56), (503 + a, 486 - b),
                (503 - a, 486 + b), (636 - c, 588), (489 - a, 666 - b, 337 - a, 710 - b))
        d.stroke((365, 408), (514, 291, 594, 224, 594, 148),
                 (594, 48, 514, 20, 308, 66), scale=fit(normal, close))
        d.stroke((fit(302, 266), 283), (225, 173, fit(90, 126), 104), scale=fit(normal, close))
        d.stroke((721, 361), (826, 241, fit(893, 862), 90), scale=fit(normal, close))
    elif char == "へ":
        d.stroke((fit(76, 137), 287), (239, 406, 306, 601, 383, 601),
                 (469, 601, 648, 312, fit(924, 863), 110), scale=fit(1, .91))
    elif char == "ま":
        x = fit(554, 576)
        d.stroke((171, 580), (519, 580, 825, 606), scale=close)
        d.stroke((171, 407), (566, 407, 825, 427), scale=close)
        _loop(d, x, 743, fit(205, 169), 860, 229, close)
    elif char == "み":
        _hook(d, 202, (565, 684), (480, 455), close)
        d.stroke((565, 684), (480, 455, 413, 82, 241, 82),
                 (168, 82, 117, 124, 117, 196), (117, 325, 249, 409, 420, 409),
                 (591, 409, 756, 343, fit(909, 883), 231), scale=close)
        d.stroke((802, 516), (779, 255, 721, 129, 522, 20), scale=close)
    elif char == "む":
        x = fit(353, 389)
        d.stroke((107, 594), (570, 594), scale=close)
        d.stroke((x, 745), (x, 323), (x, 242, 301, 194, 231, 194),
                 (166, 194, 121, 243, 121, 323), (121, 406, 168, 464, 239, 464),
                 (312, 464, x, 414, x, 323), (x, 159),
                 (x, 65, 417, 40, 571, 40), (772, 40, 850, 82, 850, 195),
                 (850, 234, 846, 268, 834, 310), scale=dense)
        d.stroke((677, 631), (790, 559, fit(905, 862), 423), scale=fit(normal, close))
    elif char == "も":
        d.stroke((132, 564), (322, 528, 640, 545), scale=close)
        d.stroke((111, 323), (305, 282, 621, 300), scale=close)
        d.stroke((405, 742), (382, 600, 330, 322, 330, 216),
                 (330, 87, 407, 38, 555, 38), (751, 38, 855, 112, 855, 251),
                 (855, 324, 831, 381, 778, 454), scale=normal)
    elif char == "や":
        d.stroke((fit(76, 105), 378), (410, 505, 558, 558, 692, 558),
                 (819, 558, 874, 507, 874, 421), (874, 278, 746, 226, 548, 277), scale=close)
        d.stroke((196, 673), (325, 437, 431, 183, 475, 1), scale=normal)
        d.stroke((420, 757), (537, 669), scale=close)
    elif char == "ゆ":
        d.stroke((161, 669), (125, 450, 107, 284, 161, 129), scale=normal)
        d.stroke((147, 196), (147, 409, 350, 606, 588, 606),
                 (786, 606, 882, 527, 882, 378), (882, 237, 781, 151, 608, 151),
                 (456, 151, 398, 187, fit(310, 356), 282), scale=close)
        d.stroke((547, 735), (619, 320, 571, 141, 382, 11), scale=close)
    elif char == "よ":
        x = fit(523, 538)
        d.stroke((x, 507), (847, 526), scale=normal)
        _loop(d, x, 737, fit(166, 129), 878, 267, normal)
    elif char == "ら":
        d.stroke((304, 709), (416, 680, 571, 647, 704, 631), scale=normal)
        d.stroke((250, 554), (191, 196), scale=normal)
        d.stroke((196, 215), (276, 348, 434, 417, 598, 417),
                 (749, 417, 836, 356, 836, 251), (836, 79, 655, 11, 289, 52), scale=normal)
    elif char == "り":
        d.stroke((285, 727), (240, 481, 245, 319, 260, 208), scale=normal)
        d.stroke((256, 249), (256, 469, 413, 670, 550, 670),
                 (679, 670, 756, 556, 756, 366), (756, 174, 656, 69, 350, 24))
    elif char in "るろ":
        scale = dense if char == "る" else normal
        _turn(d, 216, 714, (119, 240), scale)
        finish = [
            (862, 117, 745, 41, 556, 41), (420, 41, 325, 73, 325, 146),
            (325, 206, 377, 248, 451, 248), (550, 248, 613, 182, 630, 48),
        ] if char == "る" else [(862, 91, 653, 11, 315, 52)]
        d.stroke((119, 240), (302, 376, 431, 430, 582, 430),
                 (757, 430, 862, 366, 862, 252), *finish, scale=scale)
    elif char == "ゐ":
        _hook(d, 202, (533, 684), (468, 478), dense)
        d.stroke((533, 684), (468, 478, 335, 97, 230, 97),
                 (158, 97, 118, 146, 118, 215), (118, 373, 301, 516, 561, 516),
                 (755, 516, 861, 414, 861, 273), (861, 123, 752, 40, 647, 40),
                 (563, 40, 498, 74, 498, 144), (498, 206, 538, 248, 607, 248),
                 (695, 248, 744, 177, 761, 74), scale=dense)
    elif char == "ゑ":
        _turn(d, 219, 694, (125, 430), dense)
        d.stroke((125, 430), (359, 534, 443, 548, 591, 548),
                 (740, 548, 818, 513, 818, 430), (818, 360, 717, 305, 553, 305),
                 (407, 305, 331, 340, 331, 397), (331, 437, 379, 462, 458, 462),
                 (540, 462, 589, 433, 589, 389), (589, 302, 271, 248, 118, 40), scale=dense)
        d.stroke((187, 119), (290, 237, 474, 221, 506, 36), scale=dense)
        d.stroke((506, 36), (548, 227, 776, 287, 901, 40), scale=dense)
    elif char == "を":
        d.stroke((152, 591), (469, 591, 807, 617), scale=close)
        d.stroke((434, 746), (377, 520, 281, 397, 137, 275), scale=close)
        d.stroke((206, 338), (303, 425, 361, 455, 449, 455),
                 (588, 455, 607, 370, 607, 172), scale=close)
        d.stroke((889, 471), (496, 334, 317, 247, 317, 153),
                 (317, 42, 469, 14, 837, 60), scale=close)
    elif char == "ん":
        left = fit(109, 144)
        d.stroke((487, 721), (left, 28), scale=fit(1, .9))
        d.stroke((left + (487 - left) * .22, 180), (290, 352, 360, 405, 457, 405),
                 (529, 405, 564, 364, 564, 277), (564, 178),
                 (564, 76, 595, 38, 676, 38), (778, 38, 831, 116, fit(893, 856), 287), scale=normal)
    else:
        return False
    return True
