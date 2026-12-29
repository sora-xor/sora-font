"""Sora Manchu. All drawings use the vertical reading direction."""

from ufoLib2.objects import Component

from . import manchu_ali_gali
from .manchu_pen import Pen


def head(p, y):
    """Initial tooth, with the square cut of the Latin i and a rounded elbow."""
    p.stroke((156, y - 213), (156, y - 124), (156, y - 48, 108, y, 32, y), (-302, y))
    p.stroke((-114, y), (-44, y, 0, y + 44, 0, y + 126))


def tail(p, y, kind='plain'):
    """Final a, a bent alternate and the short final hook."""
    if kind in ('turned', 'hook'):
        p.stroke((-p.stem / 2, y), (6, y))
        end = (-282, y + 296, -316, y + 142, -493, y + 142) if kind == 'turned' else (-248, y + 296)
        p.stroke((0, y - 9), (0, y + 145), (0, y + 242, -58, y + 296, -154, y + 296), end)
        return
    p.spine(y, y + 114)
    p.stroke((-283, y + 322), (-283, y + 182, -184, y + 114, -44, y + 114),
             (p.stem / 2, y + 114))
    p.stroke((-283 - p.stem / 2, y + 322), (-18, y + 322, 225, y + 358, 452, y + 482))


def vowel_return(p, y, *, after_dz=False):
    """Leftward endings in the palace syllabary, Berlin images 47–49."""
    # In e, ba, ke and loanword Ha the stroke leaves the spine and falls
    # nearly to its left tip. In dzi the neck is longer and the tip closer.
    bottom = y + 296
    reach = 358 if after_dz else 443
    p.stroke((-p.stem / 2, y), (6, y))
    p.stroke((0, y - 9), (0, y + (98 if after_dz else 62)),
             (0, y + 216, -reach * .54, bottom, -reach, bottom),
             (-reach - 45, bottom, -reach - 78, bottom - 18, -reach - 105, bottom - 55))


def loop(p, y, *, lower=False):
    """The D-shaped counter on the left of the spine."""
    p.stroke((0 if lower else 10, y), (-98, y), (-218, y, -288, y + 67, -288, y + 175),
             (-288, y + 283, -218, y + 350, -98, y + 350), (10, y + 350))


def arch(p, y, width=288, depth=394):
    # Carry the ends through the axis. Edge-to-edge caps leave coincident
    # segments at the seam with a tooth, loop or hook in the variable font.
    p.stroke((-9, y), (.63 * width, y, width, y + .19 * depth, width, y + depth/2),
             (width, y + .81 * depth, .63 * width, y + depth, -9, y + depth))


def marked_k(p, top):
    """The marked bow has two points, clear of the left edge of the vowel."""
    p.dot(-514, top + 42)
    p.dot(-514, top + 304)


def velar_head(p, top, loan, first):
    """Cross the loanword initials as in Qingwen qimeng, scans 16 and 17."""
    if loan and first:
        # Both arms project above the bow. The lower right tip overlaps
        # the entry of the arch even in the thin master.
        p.stroke((-379, top - 304), (-282, top - 187, -115, top - 28, 10, top))
        p.stroke((-388, top + 71), (-16, top - 325))
    elif loan:
        p.stroke((-379, top), (8, top))
        p.stroke((-391, top + 222), (-269, top + 88, -139, top, 0, top))
    else:
        p.stroke((-334, top + 139), (-224, top + 50, -127, top, 0, top))


def velar_bow(p, c, top, first, depth=None, *, rounded=False):
    """Keep the mark beside the shoulder in both bare and joined initials."""
    ring = c in 'ᡥᡭ'
    width = 214 if ring else 270
    loan_h = first and c == 'ᡭ'
    if loan_h and rounded:
        # Leave room for the upright of the vowel loop in heavy ho.
        width += (0, 0, 10)[p.index]
    arch(p, top, width, 382 if depth is None else depth)
    if ring:
        y = top + (202 if depth is None else depth / 2)
        if loan_h:
            # Keep the ring close to the bow as in the printed ha and ho.
            # Its outside edge must also stay within the line at ExtraBold.
            p.ring((416, 462, 483)[p.index], y, max_radius=120)
        else:
            p.ring(462, y)
    elif c in 'ᡤᡬ':
        p.dot(468, top + (181 if depth is None else depth / 2))


def diagonal(p, y):
    p.stroke((16, y), (-122, y + 32, -262, y + 86, -402, y + 165))


def vowel(p, c, first, last, alt):
    # A head is shared by the initial vowels. The isolate of a vowel
    # combines it with the ending, while consonants show their onset.
    y = -14
    if first and c != 'ᡟ' and alt not in ('particle', 'turned'):
        head(p, 0)
        y = 114
        if not last and (c == 'ᡝ' or alt == 'single'):
            p.join(y, 292)
            return 292
    if c in 'ᠠᡝ':
        dot = c == 'ᡝ' and not first and alt not in ('plain', 'turned')
        if last:
            turned = alt in ('turned', 'single', 'dottedTurn') or (first and c == 'ᡝ')
            if turned:
                vowel_return(p, y)
            else:
                tail(p, y)
        else:
            p.stroke((-284, y + 150), (0, y + 150))
            if alt == 'double':
                p.stroke((-284, y + 418), (0, y + 418))
            p.join(y, y + (552 if alt == 'double' else 286))
        if dot:
            p.dot(232, y + 148)
        return y + (552 if alt == 'double' else 286)
    if c == 'ᡟ':
        if last:
            # In sy the lower arm of the fork must clear the final sweep
            # (1712, I.16 and II.11, 28). Allow for the heavier crossbars.
            p.stroke((0, 159), (336, 12))
            p.stroke((0, 159), (336, 306))
            p.spine(y, y + 212)
            tail(p, y + 196)
        else:
            p.stroke((0, 133), (300, 13))
            p.stroke((0, 133), (300, 248))
            p.join(y, 421)
            p.stroke((-286, 133), (0, 133))
        return 421
    if c == 'ᡳ':
        if alt == 'particle':
            # The detached genitive i is a single arch, without the
            # vertical shoulder of the short i that follows dz.
            p.stroke((-399, 121), (-244, 35, -117, 0, 0, 0))
            arch(p, 0, 258, 349)
        elif last and alt == 'short':
            vowel_return(p, y, after_dz=True)
        elif last:
            p.spine(y, y + 148)
            p.stroke((-394, y + 284), (-260, y + 196, -138, y + 148, 0, y + 148))
            arch(p, y + 148, 289, 354)
        else:
            if alt in ('double', 'tooth'):
                if alt == 'double':
                    diagonal(p, y + 114)
                else:
                    p.stroke((-284, y + 114), (0, y + 114))
                p.spine(y, y + 322)
                y += 310
            diagonal(p, y + 114)
            p.join(y, y + 401)
        return y + 401

    # o, u and ū. The long ending opens on the right. The dot on u
    # retreats from that curve and the extended ū gets its own hook.
    top = y + 132
    long = last and c != 'ᡡ' and alt not in ('short', 'shortPlain') and not first
    if alt == 'tooth':
        p.stroke((-284, top), (0, top))
        top += 283
    loop(p, top)
    if long:
        arch(p, top, 283, 552)
    if c == 'ᡠ' and alt not in ('plain', 'shortPlain'):
        p.dot(473 if long else 232, top + 160)
    if c == 'ᡡ':
        if last:
            p.spine(y, top + 350)
            tail(p, top + 350, 'hook')
        else:
            diagonal(p, top + 522)
            p.join(y, top + 820)
        return top + 820
    if last:
        p.spine(y, top + 350 + p.bar / 2)
    else:
        p.join(y, top + 468)
    return top + 468


def nasal(p, c, first, last, alt):
    if c == 'ᠨ':
        if first:
            head(p, 0)
            p.join(114, 241)
            if alt != 'plain':
                p.dot(-481, 0)
            return 241
        if last:
            tail(p, -14)
        else:
            p.join(-14, 286)
            p.stroke((-284, 143), (0, 143))
        if alt == 'dot':
            p.dot(-469, 143)
        return 286
    ng_head(p, last)
    if last:
        # Qingwen qimeng I.26–27 and III.10: the final ng sweeps left
        # and rises only at its tip. Keep the diagonal above it clear.
        p.stroke((0, 529), (0, 736, -225, 838, -404, 838),
                 (-458, 838, -492, 826, -523, 796))
    else:
        arch(p, 383, 256, 350)
        p.join(733 - p.bar / 2, 853)
    return 853


def ng_head(p, last):
    """Final ng needs room below the diagonal for the upturned tail."""
    p.spine(-14, 542 if last else 383)
    p.stroke((-284, 114), (0, 114))
    p.stroke((-344, 493), (-198, 413, -113, 383, 0, 383))


def nasal_pair(p, form):
    """The next consonant shares the return of medial ng as its first tooth."""
    ng_head(p, False)
    arch(p, 383, 256, 350)
    p.stroke((-284, 733), (9, 733))
    if form in ('AGL', 'AGM'):
        # The flag grows out of the bow, clear of the entry of the next letter.
        flag(p, 'ᠯ' if form == 'AGL' else 'ᠮ', 733, False, reach=484)
        height = 1090
    elif form in ('AGN', 'AGNx'):
        if form == 'AGN':
            p.dot(-474, 733)
        height = 904
    else:
        p.stroke((-284, 1015), (0, 1015))
        if form == 'AGHh':
            p.dot(228, 918)
        elif form == 'AGHc':
            p.ring(290, 988)
        height = 1260 if form == 'AGHc' else 1190
    if form in ('AGNx', 'AGHx'):
        p.dot(-490, 623)
        p.dot(-490, 875)
    p.join(733 - p.bar / 2, height)
    return height


def velar(p, c, first, last, alt):
    # k g h. The two-tooth stem and the bow are selected by the vowel.
    loan = c in 'ᠺᡬᡭ'
    bow = loan or alt in ('bow', 'marked')
    dot, ring = c in 'ᡤᡬ', c in 'ᡥᡭ'
    if bow or first:
        top = 100
        if not first:
            p.spine(-14, top)
        if bow:
            velar_head(p, top, loan, first)
        else:
            p.stroke((0, top - 141), (0, top - 28), (0, top + 64, -137, top + 89, -308, top + 89))
            p.stroke((-315, top + 382), (0, top + 382))
        if last and c == 'ᡴ':
            # In ek and ūk the bow continues down to the left. Only the
            # very tip rises (Qingwen jian, book 3, scans 13–14).
            p.stroke((-9, top), (169, top, 279, top + 83, 279, top + 202),
                     (279, top + 409, -181, top + 501, -411, top + 501),
                     (-463, top + 501, -503, top + 485, -530, top + 446))
            if alt == 'marked':
                p.dot(-514, top - 90)
                p.dot(-514, top + 148)
            return 0
        velar_bow(p, c, top, first)
        if alt == 'marked':
            marked_k(p, top)
        if last:
            tail(p, top + 382, 'turned')
        else:
            p.join(top + 382 - p.bar / 2, 612)
        return 612

    p.stroke((-277, 127), (0, 127))
    if last:
        p.spine(-14, 198)
        tail(p, 186)
    else:
        p.stroke((-277, 409), (0, 409))
        p.join(-14, 540)
    if dot:
        p.dot(228, 268)
    if ring:
        p.ring(290, 268)
    if last and c == 'ᡴ':
        # The two points in ak lie on a rising diagonal (I.27–29).
        # They sit below the tooth, unlike the pair on medial k.
        p.dot(-557, 411)
        p.dot(-411, 227)
    elif alt == 'coda':
        p.dot(-466, 167)
        p.dot(-466, 396)
    return 540


def labial(p, c, first, last, alt):
    top = 0 if first else 126
    loop(p, top)
    p.spine(min(top, -14), top + 350 + p.bar / 2)
    if last and c == 'ᠪ':
        if alt == 'hook':
            tail(p, top + 350, 'turned')
        else:
            # The ninth series (Qingwen jian 3.19–20) has a falling
            # return under the loop of b. It levels out only near the
            # upturned end. Keep the old advance at each master.
            bottom = top + (675, 676, 677)[p.index]
            p.stroke((-9, top), (193, top, 315, top + 102, 315, top + 262),
                     (315, top + 532, -122, bottom, -408, bottom),
                     (-463, bottom, -501, bottom - 17, -533, bottom - 57))
        return 0
    if c == 'ᡦ':
        # A double lobe differentiates p from b.
        p.stroke((0, top), (186, top, 275, top + 48, 275, top + 151),
                 (275, top + 214, 229, top + 262, 135, top + 273))
        p.stroke((135, top + 273), (229, top + 284, 275, top + 332, 275, top + 395),
                 (275, top + 498, 186, top + 546, -9, top + 546))
    else:
        arch(p, top, 306, 546)
    p.join(top + 546 - p.bar / 2, top + 671)
    return top + 671


def sibilant(p, c, first, last, alt):
    """Angular s and š, with a crossed or barred shoulder for ts and dz."""
    corner = 159 if first else 263
    mid = corner + 86
    b = p.bar / 2
    # A shallow, level cut at the apex keeps the two arms distinct.
    inner = 287 - 3.1*b, corner - .1*b
    # U+186F FVS1 turns back to the spine instead of extending across it.
    # The following i supplies the rest of the downstroke.
    tip, drop = (-41, 12) if alt == 'short' else (-334, 98)
    sweep = ((tip, mid + drop - b), (tip, mid + drop + b),
             (300, corner + .85*b), (300, corner - .85*b))
    if c == 'ᡧ':
        # The 1712 headings and text show a fork at the top of š. The
        # short arm shares the crown and stays open above the lower stroke.
        if not first:
            p.spine(-14, corner - 146)
        p.shape((-344, corner - 42 - b), (-344, corner - 42 + b),
                (-206, corner - 42 + b, -88, corner - 74 + b, 0, corner - 151 + b),
                (73, corner - 62 + b, 178, corner - 18 + b, *inner), *sweep,
                (149, corner - 38 - b, 72, corner - 87 - b, 30, corner - 198 - b),
                (-30, corner - 198 - b),
                (-88, corner - 102 - b, -185, corner - 42 - b, -344, corner - 42 - b))
    elif first:
        p.shape((-38 - b, -43), (-38 - b, 84 + b, 60, 131 + b, *inner), *sweep,
                (80 + b, 95 - b, -38 + b, 74 - b, -38 + b, -43))
    else:
        p.spine(-14, 117)
        p.shape((-308, 117 - b), (-308, 117 + b), (-64, 83 + b, 87 - b, 140 + b, *inner),
                *sweep, (135, 142 - b, -46, 83 - b, -308, 117 - b))
    if c in 'ᡮᡯ':
        p.stroke((287, corner - 179), (287, corner + 169))
        if c == 'ᡮ':
            # The arm crosses the bar on ts, but stops there on dz.
            # Preserve the projection beyond the thickest bar (I.18).
            p.stroke((282, corner), (462 + p.stem / 3, corner))
        if alt == 'short':
            p.join(mid, mid + 180)
            return mid + 180
    if last:
        p.shape((-326, mid + 98 - b), (-326, mid + 98 + b),
                (-111, mid + 142 + b, 27, mid + 211 + b, 224, mid + 348 + b),
                (224, mid + 348 - b), (27, mid + 211 - b, -111, mid + 142 - b, -326, mid + 98 - b))
    else:
        p.join(mid, mid + 218)
    return mid + 218


def dental(p, c, first, last, alt):
    dot = c == 'ᡩ'
    if first:
        advance = 724 if dot else 545
        if alt == 'front':
            # In tufun (Qingwen jian, book 19, scan 43) and tun (Qingwen
            # qimeng IV.8), the stem rises above the pointed shoulder.
            # Draw one return to keep the joint clean at heavy weights.
            b, s = p.bar / 2, p.stem / 2
            top = -(4, 27, 52)[p.index] / p.scale  # retain the original bearings
            peak = top + 114
            inner = peak + (35, 83, 108)[p.index]
            p.join(top, advance)
            p.shape((0, 226 - b), (0, 226 + b), (70, 209 + b, 125, inner + 49, 173, inner),
                    (300 - s, inner + 25, 321 - s, 219 + .3*b, 321 - s, 251),
                    (321 - s, 348 - b, 207, 388 - b, 0, 388 - b), (0, 388 + b),
                    (222, 388 + b, 321 + s, 340 + .35*b, 321 + s, 251),
                    (321 + s, 190, 303 + .6*s, peak + 59, 173, peak),
                    (118, peak + 62 - .69*b, 72, 212 - b, 0, 226 - b))
        else:
            p.join(-p.bar / 2, advance)
            arch(p, 0, 298, 388)
        p.stroke((-290, 388), (9, 388))
        if dot:
            p.dot(293, 535)
        return advance
    if alt == 'coda' or (last and c == 'ᡨ'):
        loop(p, 121)
        if last:
            p.spine(-14, 483)
            tail(p, 471)
        else:
            p.join(-14, 592)
        return 592

    # The front-vowel stroke projects beyond the eye, even at ExtraBold.
    p.join(-14, 682)
    p.stroke((0, 98), (-136, 124, -278, 166, -380, 231),
             (-440, 269, -472, 311, -472, 374),
             (-472, 457, -422, 512, -340, 512),
             (-257, 512, -207, 457, -207, 374),
             (-207, 290, -255, 231, -321, 197))
    if alt == 'front':
        p.stroke((-374, 227), (-609, 375))
    if dot:
        p.dot(224, 273)
    return 682


def liquid(p, c, first, last, alt):
    advance = 310 if first else 470
    if first:
        head(p, 0)
        p.join(114, advance)
        y = 0
    elif last:
        tail(p, -14)
        y = 100
    else:
        p.join(-14, advance)
        p.stroke((-287, 141), (10, 141))
        y = 141
    flag(p, c, y, last)
    return advance


def liquid_pair(p, chars):
    # In icemlere the first flag must clear the preceding e dot. Keep
    # the two flags apart where m and l turn towards one another.
    for c, y in zip(chars, (178, 646)):
        p.stroke((-287, y), (10, y))
        flag(p, c, y, False)
    p.join(-14, 955)
    return 955


def flag(p, c, y, last, reach=346):
    # Opposing terminals on m and l. In the final l the upstroke grows
    # from the right end of the tail.
    if last and c == 'ᠯ':
        p.stroke((411, 445), (411, 116))
    else:
        sign = 1 if c == 'ᠮ' else -1
        # Miter the flag and terminal as one path, with no notch on the corner.
        s, b = p.stem / 2, p.bar / 2
        if sign > 0:
            p.shape((0, y - b), (0, y + b),
                    (129, y + b, 219, y + b - 32, reach - s, y + b - 68),
                    (reach - s, y + 194), (reach + s, y + 194), (reach + s, y - b - 114),
                    (245, y - b - 48, 143, y - b, 0, y - b))
        else:
            p.shape((0, y - b), (0, y + b),
                    (143, y + b, 245, y + b + 48, reach + s, y + b + 114),
                    (reach + s, y - 194), (reach - s, y - 194), (reach - s, y - b + 68),
                    (219, y - b + 32, 129, y - b, 0, y - b))


def branch(p, c, first, last, alt):
    hook = last and c not in 'ᠶ'
    if last and (c == 'ᠶ' or alt == 'vowel'):
        return vowel(p, 'ᡳ', False, True, '')
    y = 131
    if c in 'ᠴᡱ':
        p.stroke((-331, -44), (-302, 34, -301, 157, -301, 271))
        p.stroke((-301 - p.stem/2, 252), (0, 252))
        y = 252
    elif c in 'ᠵᡷ' and not first:
        p.stroke((-427, -2), (-242, -2, -302, 297, -49, 297), (0, 297))
        y = 297
    elif c == 'ᡰ':
        p.stroke((-305, y), (305, y))
    elif c == 'ᡶ' and alt != 'w':
        # Long f crosses the spine and turns inward, also within words.
        # Sanhuaitang II.21 has both forms in jafafi, and III.23 has
        # the same long stroke in hafan. Only the spine entry changes.
        p.stroke((222, -52), (222, 18, 156, 57, 42, 108),
                 (-166, 201, -374, 228, -374, 308),
                 (-374, 363, -326, 398, -266, 398), (-181, 398))
    elif c in 'ᠸᡶ':
        # The short f of fi and fungse starts on the spine, like wa.
        b = p.bar / 2
        p.shape((0, y - b), (-140, 224 - b, -295, 349 - 1.2*b, -391, 450 - 1.3*b),
                (-391, 450 + b), (-176, 450 + b), (-176, 450 - b),
                (-391 + 2.4*b, 450 - b),
                (-295 + 1.6*b, 349 - .2*b, -140 + .8*b, 224 + .6*b, 0, y + b))
    elif c == 'ᡵ' and last:
        # In the third series (I.22–23) the two arms meet at the spine.
        # Only initial and medial r branch partway along the diagonal.
        p.stroke((-319, y), (8, y))
        p.stroke((6, y), (-111, 194, -223, 291, -344, 387))
    else:
        diagonal(p, y)
        if c == 'ᠶ' and alt != 'single':
            p.stroke((-383, y + 166), (-503, y + 20))
        if c == 'ᡵ':
            if alt == 'curl':
                p.stroke((-208, y + 75), (-208, 396, -272, 476, -447, 476))
            else:
                # Keep the fork of r open at text sizes, clear of the bent y.
                p.stroke((-208, y + 75), (-436, y - 70))
    if c == 'ᡷ' and first:
        # In the Lingzhi heading and text, the ring sits beside the lower
        # part of the opening diagonal. Leave daylight next to the spine.
        p.ring(282, y + 118)
    elif c == 'ᡱ':
        # Chi in the large type of II.11 has a tall opening stem. Its
        # ring is centered above the horizontal return of the short arm.
        p.ring(282, y - 74)
    elif c == 'ᡷ':
        p.ring(282, y + 17)
    top = y - p.bar/2 if first and c not in 'ᠴᡱ' else -14
    if first and c == 'ᡶ' and alt != 'w':
        # Start inside the diagonal so the spine leaves no projecting corner.
        top = y - 5
    if first and c == 'ᡱ':
        top = -231
    h = 640 if alt == 'curl' else 556 if c in 'ᠸᡶ' else 448
    if not last and (c == 'ᠸ' or (c == 'ᡶ' and alt == 'w')):
        # Keep the inward return above the high entry of a following
        # c or j, including the ringed loanword forms.
        h = (556, 590, 650)[p.index]
    if c in 'ᡷᡱ':
        # Clear the following flag, including the high entry of medial f.
        h = max(h, y + 356)
    if hook:
        p.spine(top, h - 102)
        tail(p, h - 102, 'hook')
    else:
        p.join(top, h)
    return h


DRAWINGS = {
    'ᠠᡝᡳᡟᠣᡠᡡ': vowel, 'ᠨᠩ': nasal, 'ᡴᡤᡥᠺᡬᡭ': velar, 'ᠪᡦ': labial,
    'ᠰᡧᡮᡯ': sibilant, 'ᡨᡩ': dental, 'ᠯᠮ': liquid, 'ᠴᠵᠶᡵᡶᠸᡰᡱᡷ': branch,
}
DRAW = {c: draw for chars, draw in DRAWINGS.items() for c in chars}


def syllable(p, chars, form, first, last):
    """Share the baseline of a bow with the following vowel.

    In gi the lower edge sweeps out to the left. In gu it wraps around
    the vowel counter. In bo two left loops share the same spine.
    """
    consonant, vowel = chars[0], chars[1]
    rounded = vowel in 'ᠣᡠᡡ'
    top = 0 if first else 124
    if not first:
        p.spine(-14, top)
    if consonant in 'ᠪᡦ':
        # The upper loop belongs to the consonant.
        loop(p, top)
        p.spine(top - 9, top + 350 + p.bar / 2)
        y = top + (700 if rounded else 563)
        if consonant == 'ᠪ':
            arch(p, top, 302, y - top)
        else:
            mid = (top + y) / 2
            p.stroke((0, top), (184, top, 288, top + 49, 288, mid - 127),
                     (288, mid - 53, 231, mid - 12, 139, mid))
            p.stroke((139, mid), (231, mid + 12, 288, mid + 53, 288, mid + 126),
                     (288, y - 49, 184, y, -8, y))
    else:
        loan = consonant in 'ᠺᡬᡭ'
        depth = (720 if loan else 634) if rounded else 392
        y = top + depth
        if form.startswith('Hh'):
            # FVS2 on g retains the turned head in both a and e ligatures.
            p.stroke((0, top - 141), (0, top - 28), (0, top + 64, -137, top + 89, -308, top + 89))
        else:
            velar_head(p, top, loan, first)
        velar_bow(p, consonant, top, first, depth, rounded=rounded)
        if form.startswith('Gx'):
            marked_k(p, top)

    if vowel in 'ᠠᡝ':
        dotted = form.endswith(('At', 'Ah'))
        advance = y + (336 if dotted else 228)
        if first and last and form in ('BAt', 'PbAt'):
            # Isolated be and pe both carry the dot beside the upper
            # loop (Qingwen qimeng I.10–11), above the turned tail.
            p.dot(512, top + 210)
        elif dotted:
            p.dot(222, y + 136)
        p.stroke((-268, y), (0, y))
        if last:
            vowel_return(p, y)
        else:
            p.join(y, advance)
        return advance
    if vowel == 'ᡳ':
        diagonal(p, y)
        if last:
            tail(p, y, 'hook')
        else:
            p.join(y - p.bar / 2, y + 361)
        return y + 361
    y -= 350
    loop(p, y, lower=consonant in 'ᠪᡦ')
    if form.endswith('Oh'):
        p.dot(504, y)
    if last:
        p.spine(y, y + 350 + p.bar / 2)
        if vowel == 'ᡡ':
            tail(p, y + 350, 'hook')
    elif form.endswith('OI'):
        diagonal(p, y + 534)
        p.join(y, y + 832)
        return y + 832
    else:
        p.join(y, y + 468)
    return y + 468


# The shared mongolian.ufoz names the written forms separately from the
# phonetic letters. Select the drawings *after* vowel harmony, selectors,
# contextual shaping and ligation have resolved those forms.
VARIANTS = {
    'ᠠ': {'A.init': 'single', 'A.isol': 'single', 'Aa': 'turned', 'AA.medi': 'double'},
    'ᡝ': {'A.medi': 'plain', 'A.fina': 'plain', 'Aa': 'turned', 'At': 'dottedTurn'},
    'ᡳ': {'I.isol': 'particle', 'II': 'double', 'AI.medi': 'tooth', 'Iy': 'short'},
    'ᠣ': {'O.fina': 'short', 'AO.medi': 'tooth'},
    'ᡠ': {'U': 'plain', 'O.medi': 'plain', 'O.fina': 'shortPlain', 'Oh.fina': 'short'},
    'ᠨ': {'A.init': 'plain', 'N.medi': 'dot', 'N.fina': 'dot'},
    'ᡴ': {'G': 'bow', 'G4': 'bow', 'Gx': 'marked', 'Hx': 'coda'},
    'ᡤ': {'Gh': 'bow'}, 'ᡥ': {'Gc': 'bow'}, 'ᠪ': {'B2': 'hook'},
    'ᡨ': {'Tb': 'front', 'Db': 'front', 'Dd': 'coda'},
    'ᡩ': {'Tt': 'front', 'Dt': 'front'}, 'ᡶ': {'W': 'w'},
    'ᡵ': {'R3': 'curl'}, 'ᠶ': {'I': 'single'}, 'ᠵ': {'I.fina': 'vowel'},
    'ᡯ': {'Zs2': 'short'},
}


NASAL_PAIRS = {'AGN', 'AGNx', 'AGL', 'AGM', 'AGH', 'AGHx', 'AGHh', 'AGHc'}


def forms(font):
    """Match the Manchu letters and syllables in the shared shaping source."""
    for name in sorted(font.keys()):
        parts = name.split('.')
        if len(parts) < 3 or parts[-1] in ('mnc', 'mvs') or not parts[0].startswith('u18'):
            continue
        codes = parts[0].split('_')
        if any(len(code) != 5 or not code.startswith('u18') for code in codes):
            continue
        chars = ''.join(chr(int(code[1:], 16)) for code in codes)
        if not all(c in DRAW for c in chars):
            continue
        form, pos = parts[1:3]
        # Preserve the rarer selector-specific shapes from the common UFO
        # where no Manchu drawing of that alternate exists.
        if form in ('S3', 'Sz', 'K2Vi', 'Hh2', 'N2', 'Nx', 'L2') or (
                chars == 'ᠸ' and form != 'W' or chars == 'ᠶ' and form == 'II'
                or chars == 'ᠵ' and form == 'I' and pos == 'isol'
                or chars == 'ᡩ' and form == 'Dt' and pos == 'init'):
            continue
        if len(chars) > 1 and form not in ('LL', 'MM', 'ML'):
            # AGM and AGL also occur on sequences that do not begin with ng.
            nasal = chars[0] == 'ᠩ' and form in NASAL_PAIRS
            bow = chars[0] in 'ᡴᡤᡥᠪᡦᠺᡬᡭ' and chars[1] in 'ᠠᡝᡳᠣᡠᡡ'
            if not (nasal or bow):
                continue
        first = pos in ('isol', 'init') or '_init' in parts or '_isol' in parts
        last = pos in ('isol', 'fina') or '_fina' in parts or '_isol' in parts
        yield name, (chars, form, pos, first, last)


def share_drawings(masters):
    """Keep separate shaping names but store identical outlines only once."""
    def signature(glyph):
        return glyph.width, tuple(tuple((p.x, p.y, p.type) for p in c) for c in glyph)

    seen = {}
    for name in sorted(n for n in masters[400].keys() if n.endswith('.mnc')):
        glyphs = [font[name] for font in masters.values()]
        if any(g.components or not len(g) for g in glyphs):
            continue
        # Equal Regular drawings can diverge towards either end of the axis.
        key = tuple(signature(g) for g in glyphs)
        base = seen.setdefault(key, name)
        if name != base:
            for glyph in glyphs:
                glyph.clearContours()
                glyph.components.append(Component(base))


def punctuation(p, count):
    """One or two downward points, as in the 1832 Three Character Classic."""
    half = (83, 117, 145)[p.index]
    depth = (78, 120, 156)[p.index]
    tip = (8, 13, 19)[p.index]
    for i in range(count):
        y = i * (depth + 102)
        # Slightly full sides and a flat cut at the tip, distinct from a dot.
        p.shape((-half, y),
                (-.84 * half, y + .44 * depth, -.52 * half, y + .77 * depth,
                 -tip, y + depth),
                (tip, y + depth),
                (.52 * half, y + .77 * depth, .84 * half, y + .44 * depth,
                 half, y))
    p.finish(0, True, True)
    p.glyph.move((38, 0))
    p.glyph.width += 38


def extend(masters, italic):
    """Localize Manchu without changing the script's other language systems."""
    drawings = dict(forms(masters[400]))
    if not drawings:
        raise ValueError('Build the shared Mongolian forms before Manchu')
    rules = ['feature rclt {', '  script mong;', '  language MCH;']
    for name in [*drawings, 'u1808', 'u1809', 'nirugu']:
        rules.append(f'  sub {name} by {name}.mnc;')
    rules.append('} rclt;')
    for weight, font in masters.items():
        for name, (chars, form, pos, first, last) in drawings.items():
            p = Pen(font.newGlyph(name + '.mnc'), weight, italic)
            if form in NASAL_PAIRS:
                h = nasal_pair(p, form)
            elif form in ('LL', 'MM', 'ML'):
                h = liquid_pair(p, chars)
            elif len(chars) > 1:
                h = syllable(p, chars, form, first, last)
            else:
                variants = VARIANTS.get(chars, {})
                alt = variants.get(form + '.' + pos, variants.get(form, ''))
                h = DRAW[chars](p, chars, first, pos == 'fina' or
                                (pos == 'isol' and chars in 'ᠠᡝᡳᠣᡠᡡ'), alt)
            p.finish(h, first, last)
        for name, count in [('u1808', 1), ('u1809', 2)]:
            p = Pen(font.newGlyph(name + '.mnc'), weight, italic)
            punctuation(p, count)
        p = Pen(font.newGlyph('nirugu.mnc'), weight, italic)
        p.join(-14, 212)
        p.advance(212)
        font.features.text += '\n' + '\n'.join(rules) + '\n'
    manchu_ali_gali.extend(masters, italic)
    share_drawings(masters)
