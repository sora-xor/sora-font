"""Supplementary Japanese forms, drawn on the same grid as the modern kana.

See the Unicode Kana Supplement, Kana Extended-A and Small Kana Extension
charts for the readings and character assignments.
"""

SMALL = dict(zip("𛄲𛅐𛅑𛅒𛅕𛅤𛅥𛅦𛅧", "こゐゑをコヰヱヲン", strict=True))
CHARS = "𛀀𛀁" + "".join(map(chr, range(0x1B11F, 0x1B129))) + "".join(SMALL)


def draw(d, char):
    fit, opt, stroke = d.fit, d.opt, d.stroke
    dense = fit(opt(1, .95, .9), opt(.95, .86, .74))
    if char == "𛀀":  # archaic katakana e
        stroke((321, 750), (733, 635))
        a, b = .5 * d.s / d.factor, .5 * d.h
        d.shape((137, 437 - b), (137, 437 + b), (769 + .7 * a, 523 + b),
                (769 + a, 523 - .55 * b), (607 + a, 193 - .42 * b, 213 + .5 * a, 26 - .86 * b),
                (213 - .5 * a, 26 + .86 * b), (607 - a, 193 + .42 * b, 769 - 1.7 * a, 523 - 1.16 * b))
    elif char == "𛀁":  # archaic hiragana ye
        stroke((168, 752), (340, 652, 336, 560, 169, 473), scale=dense)
        stroke((183, 492), (183, 17), scale=dense)
        stroke((181, 29), (273, 355, 493, 571, 697, 571),
               (916, 571, 735, 343, 527, 108), scale=dense)
        stroke((fit(504, 475), 117), (664, 150, 793, 146, 903, 114), scale=dense)
    elif char == "𛄟":  # archaic hiragana wu
        stroke((172, 687), (111, 359, 153, 94), scale=dense)
        stroke((418, 692), (854, 692), scale=dense)
        stroke((345, 418), (906, 418), scale=dense)
        stroke((672, 695), (672, 358), (672, 142, 614, 73, 402, 11), scale=dense)
    elif char == "𛄠":  # yi
        stroke((442, 734), (442, 260))
        stroke((167, 46), (407, 297, 852, 491))
    elif char == "𛄡":  # ye
        stroke((778, 718), (554, 467, 111, 326))
        stroke((512, 481), (512, 67))
        stroke((119, 61), (881, 61))
    elif char in "𛄢𛄧":  # wu and alternate ne
        if char == "𛄢":
            stroke((154, 668), (846, 668))
            top = 668
        else:
            a, b = .44 * d.s / d.factor, .42 * d.h
            d.shape((180, 651 - b), (180, 651 + b), (789 + .5 * a, 651 + b),
                    (789 + .7 * a, 651 - .52 * b), (516 + .56 * a, 460 - .79 * b),
                    (516 - .56 * a, 460 + .79 * b), (789 - 2.4 * a, 651 - b))
            top = 499
        stroke((103, 381), (897, 381))
        stroke((510, top), (510, 151), (510, 44, 395, 44), (293, 44))
    elif char == "𛄣":  # koto
        stroke((222, 679), (725, 679), scale=dense)
        stroke((638, 681), (327, 647, 280, 465, 429, 343), scale=dense)
        stroke((832, 503), (480, 389, 183, 302, 183, 182),
               (183, 56, 356, 42, 520, 42), (701, 42, 833, 65), scale=dense)
    elif char in "𛄤𛄥":  # toki and tote
        stroke((fit(166, 151), 734), (fit(166, 151), 0), scale=dense)
        if char == "𛄤":
            stroke((348, 502), (860, 589), scale=dense)
            stroke((326, 230), (901, 323), scale=dense)
            stroke((516, 733), (695, 4), scale=dense)
        else:
            stroke((389, 665), (853, 665), scale=dense)
            stroke((315, 439), (901, 439), scale=dense)
            stroke((653, 440), (653, 203, 574, 95, 410, 21), scale=dense)
    elif char == "𛄦":  # yori, with two open uprights
        x = fit(453, 423)
        for y in (145, 385, 625):
            stroke((107, y), (x, y), scale=dense)
        d.rect(x - .5 * dense * d.s / d.factor, 145 - dense * d.h / 2,
               x + .5 * dense * d.s / d.factor, 625 + dense * d.h / 2)
        stroke((fit(649, 656), 638), (fit(649, 656), 206), scale=dense)
        stroke((866, 722), (866, 24), scale=dense)
    elif char == "𛄨":  # alternate wi
        stroke((147, 552), (854, 552), scale=dense)
        stroke((94, 308), (906, 308), scale=dense)
        stroke((382, 738), (382, 355), (382, 149, 243, 82, 114, 32), scale=dense)
        stroke((695, 738), (695, 0), scale=dense)
    else:
        return False
    return True
