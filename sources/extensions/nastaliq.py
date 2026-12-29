"""Sora's geometric Nastaliq forms and the descent within a joined group.

Joining and lam-alef selection run on the shared Arabic skeleton first.
The Urdu language system switches to these outlines. In cursive
positioning the last letter sits on the line and each letter to its right
meets the preceding entry point. Longer groups use level medial forms
near their start to bound the height independently of word length.
"""

from math import ceil, radians, tan

from . import arabic


def _cup(d, x, deep, high):
    """A drawn-out bowl, narrow at the left lip, fuller at the rising shoulder."""
    l, h, s = d.side, d.h, d.s
    b = -d.opt(239, 252, 267) if deep else -54
    a = l + (.42 if deep else .34) * (x - l)
    low = d.opt(118, 130, 167) if deep else d.opt(178, 202, 234)
    y = b + (d.opt(260, 291, 330) if deep else d.opt(173, 201, 242))
    edge = x + s / 2
    tip = d.opt(23, 56, 96)
    d.path((l + 51, low + 19),
           (l + 24, low - 33, l, low - 90, l, b + (low - b) * .47),
           (l, b + (low - b) * .15, a - (a - l) * .66, b, a, b),
           (a + (edge - a) * .61, b, edge, b + .29 * (y - b), edge, y),
           (edge, high + 26), (edge - s, high - 13), (edge - s, y),
           (edge - s, b + h + .3 * (y - b - h), a + (edge - s - a) * .65, b + h, a, b + h),
           (a - (a - l - tip) * .7, b + h, l + tip, b + h + 26, l + tip, b + (low - b + h) * .54),
           (l + tip, low - 75, l + tip + 26, low - 43, l + tip + 51, low - 4))
    return b


def _tooth(d, x, high, single=True):
    """A single scooped stroke. A medial tooth dips into the incoming stroke."""
    h, s = d.h, d.s
    r = x + s / 2
    if d.right and single:
        w = d.glyph.width = round(x + d.opt(122, 143, 171))
        d.path((-14, 0), (x - 45, 0, x + 4, 38, r, high),
               (r - s, high - 14),
               (r - s - 16, h + 30, x - 87, h, -14, h))
        d.path((r - s + 3, high - 24), (r - s + 13, 42, x + 54, 0, w + 14, 0),
               (w + 14, h), (x + 96, h, r + 5, h + 20, r - 3, high - 10))
    else:
        d.glyph.width = round(r + d.side)
        d.path((-14, 0), (x - 40, 0, r, 87, r, high + 20),
               (r - s, high - 22), (r - s - 6, h + 49, x - 87, h, -14, h))


def _letters(d, ch):
    from .urdu import _cluster, _retroflex
    deep = ch in "لنں"
    if d.left:
        x = d.opt(151, 166, 195)
        top = d.opt(188, 228, 290) if d.right else d.opt(229, 262, 313)
        if ch == "ل":
            top = 628
            d.turn(x, top, -14)
            d.entry(x)
        else:
            _tooth(d, x, top)
        c, b = x - 22, 0
    else:
        width = d.opt(437, 466, 493) if deep else d.opt(642, 681, 721)
        x = d.side + d.s / 2 + width
        top = 613 if ch == "ل" else d.opt(186, 215, 248)
        b = _cup(d, x, deep, top)
        d.entry(x)
        c = d.side + width * .52
        if ch != "ل":
            top -= 108
    if ch == "ٹ":
        top = _retroflex(d, c, top)
    elif ch == "پ":
        b = _cluster(d, c, b - 101, d.opt(56, 92, 116), d.opt(117, 129, 142))
    elif ch == "ئ":
        top = arabic._hamza(d, c, top + 48)
    elif ch in "بتیثن" and (ch != "ی" or d.left):
        dots = {"ب": -1, "ت": 2, "ی": -2, "ث": 3, "ن": 1}[ch]
        if dots < 0:
            b = d.dots(c, b, dots)
        else:
            top = d.dots(c, top, dots)
    d.anchors(c if ch != "ل" else x, top + 24, b)


def _tail(d, ch):
    """Reh and waw share a long, tapered arc with a straight cut at the tip."""
    from .urdu import _retroflex
    loop = ch in "وؤ"
    s, l = d.s, d.side - 12
    w = d.opt(333, 367, 426)
    x = l + (w + 34 - s / 2 if loop else d.opt(322, 352, 387))
    b = -d.opt(206, 222, 234)
    t = d.opt(222, 249, 286)
    if loop:
        t = d.opt(300, 337, 396)
        c = x - (w - s) / 2
        d.ring(c, t / 2, w / 2, t / 2)
    else:
        c = x - 68
    high = t / 2 if loop else t - 18
    tip = d.opt(23, 50, 78)
    r = x + s / 2
    d.path((l, b), (l + (r - l) * .59, b + 14, r, -63, r, 98),
           (r, high + 13), (r - s, high - 22), (r - s, 98),
           (r - s, -23, l + (r - s - l) * .5, b + tip + 47, l, b + tip))
    d.entry(x)
    if ch == "ڑ":
        t = _retroflex(d, c, t)
    elif ch in "زژ":
        t = d.dots(c, t, 3 if ch == "ژ" else 1)
    elif ch == "ؤ":
        t = arabic._hamza(d, c, t + 48)
    d.anchors(c, t, b)


def _barree(d, ch):
    """Return under the join in a long shallow crescent with a cut end."""
    l, s, h = d.side, d.s, d.h
    w = d.glyph.width = d.opt(733, 788, 864)
    end = w - (14 if d.right else l)
    b = -d.opt(240, 256, 275) if d.right else -56
    a = l + d.opt(207, 234, 272)
    t = d.opt(380, 407, 457)
    m = b + d.opt(108, 132, 166)
    cut = d.opt(22, 52, 88)
    if d.right:
        # The end lies well below the connector even at ExtraBold.
        head = [(l, m + 97, a - 92, h, a, h), (w + 14, h), (w + 14, 0), (a, 0),
                (a - 49, 0, l + s, m + 35, l + s, m)]
        t = h
    else:
        c = l + d.opt(341, 356, 385)
        r = c + d.opt(104, 127, 155)
        head = [(l, m + 123, c - 139, t, c, t),
                (c + 63, t, r - 32, t - 28, r, t - 55), (r - .53*s, t - 55 - .86*h),
                (r - .53*s - 47, t - h - 11, c + 29, t - h, c, t - h),
                (c - 88, t - h, l + s, m + 65, l + s, m)]
    d.path((end, b + 4), (end - 181, b + 4, a + 144, b - 22, a, b - 22),
           (l + 63, b - 22, l, b + 32, l, m), *head,
           (l + s, m - 58, a - 55, b + h - 22, a, b + h - 22),
           (a + 123, b + h - 22, end - 114, b + 4 + cut, end, b + 4 + cut))
    if ch == "ۓ":
        t = arabic._hamza(d, .45*w, t + 52)
    d.anchors(.45*w, t, b - 22)


def _keheh(d, ch):
    """An upright shaft flowing directly into the diagonal sword of kaf."""
    s, h = d.s, d.h
    x = d.opt(176, 201, 235) if d.left else d.opt(627, 669, 729)
    r = x + s/2
    a, t = d.opt(330, 355, 394), d.opt(581, 598, 634)
    end = r + d.opt(240, 245, 256)
    if d.left:
        d.turn(x, a, -14)
        b = 0
    else:
        b = _cup(d, x, False, a - 26)
    d.path((r - s, a - 46), (r - s, a + 50, r - s + 24, a + 84, end, t),
           (end, t - h), (r + 40, a + 61 - h, r, a + 37, r, a - 46))
    if d.right:
        # Leave space for high dots on the incoming letter.
        d.glyph.width = end + d.opt(51, 48, 39)
        d.turn(x, d.opt(156, 195, 232), d.glyph.width + 14)
    else:
        d.glyph.width = end + d.side + (42 if ch == "گ" else 12)
    if ch == "گ":
        gap, bar = d.opt(57, 51, 42), d.opt(26, 54, 86)
        d.path((r - s, a + 96 + gap), (end, t + gap), (end, t + gap + bar),
               (r - s, a + 96 + gap + bar))
        t += gap + bar
    d.anchors(x + 41, t, b)


def _seen(d, ch):
    """Three short, rounded teeth carried into a deep asymmetric bowl."""
    h, s = d.h, d.s
    pitch = d.opt(174, 196, 238)
    x = d.opt(114, 132, 154) if d.left else d.side + d.opt(442, 474, 528)
    high = d.opt(160, 195, 241)
    if d.left:
        _tooth(d, x, high, single=False)
        b = 0
    else:
        b = _cup(d, x, True, high - 26)
    for i in range(2):
        l = x + i * pitch
        r = l + pitch
        m = (l + r) / 2
        t = high + (39 if i else 0)
        d.path((l - s/2, high - 14),
               (l - s/2 + 8, 48, m - 101, 0, m, 0),
               (m + 93, 0, r + s/2, 81, r + s/2, t + 24),
               (r - s/2, t - 14), (r - s/2, h + 24, m + 26, h, m, h),
               (m - 29, h, l + s/2, h + 22, l + s/2, high + 8))
    d.entry(x + 2*pitch)
    top = high + 63
    if ch == "ش":
        top = d.dots(x + pitch, top, 3)
    d.anchors(x + pitch, top, b)


def _yeh(d):
    """Choti yeh. Curl up into a close neck above a long open crescent."""
    l, s, h = d.side, d.s, d.h
    w = d.opt(517, 569, 645)
    r, a = l + w, l + .42*w
    b = -d.opt(261, 270, 286)
    t = d.opt(364, 408, 468)
    y = b + d.opt(216, 243, 285)
    tip = d.opt(22, 50, 83)
    if d.right:
        # Turn back on the incoming stroke, with a short, flat-cut tongue.
        t = d.opt(177, 206, 242)
        c = a + 36
        d.glyph.width = r + d.opt(53, 66, 92)
        d.rect(r - s, 0, d.glyph.width + 14, h)
        head = [(r, t - 68, r - 58, t, c, t), (c, t - h),
                (r - s - 63, t - h, r - s, y + 48, r - s, y)]
    else:
        d.glyph.width = r + d.side
        c = l + .47*w
        p = l + .82*w
        u = d.opt(143, 167, 189)
        head = [(r, y + 104, c + s, u - 84, c + s, u),
                (c + s, u + 56, p - 63, t - h, p, t - h),
                (p + 44, t - h, r - 31, t - h - 9, r, t - h - 35),
                (r + 15, t - 32), (r - 22, t - 6, p + 42, t, p, t),
                (c + 74, t, c, u + 112, c, u),
                (c, u - 122, r - s, y + 78, r - s, y)]
    d.path((l + 112, 174), (l + 55, 118, l, 12, l, -86),
           (l, b + 58, a - 136, b, a, b),
           (a + .32*w, b, r, b + 113, r, y), *head,
           (r - s, y - 94, a + .18*w, b + h, a, b + h),
           (l + tip + 58, b + h, l + tip, b + h + 38, l + tip, -62),
           (l + tip, 12, l + tip + 42, 77, l + tip + 108, 137))
    d.anchors(l + w/2, t, b)


def _meem(d):
    """Small tilted eye, with a hooked outlet and a flat-cut descending stem."""
    s, h = d.s, d.h
    w = d.opt(273, 321, 396)
    l = d.opt(59, 72, 94) if d.left else d.side + d.opt(143, 176, 199)
    c = l + w/2
    b = -d.opt(37, 42, 46)
    t = d.opt(229, 261, 322)
    d.ring(c, (b+t)/2, w/2, (t-b)/2)
    if d.left:
        d.rect(-14, 0, l + .29*w, h)
    else:
        x = d.side
        d.path((x + 39, -284), (x, -138),
               (x - 38, 7, l - 107, h, l + 25, h), (l + .29*w, h),
               (l + .29*w, 0), (l + 25, 0),
               (l - 34, 0, x + s - 29, -29, x + s, -138), (x + s + 32, -259))
    d.glyph.width = l + w + (d.opt(70, 81, 96) if d.right else d.side)
    if d.right:
        d.rect(l + .71*w, 0, d.glyph.width + 14, h)
    d.anchors(c, t, b)


def _aspirate(d):
    """Two linked, rising eyes in do chashmee heh, sharing a low crossbar."""
    s, h = d.s, d.h
    l = d.opt(83, 95, 114) if d.left else d.side + 64
    w = d.opt(212, 243, 296)
    m = l + w
    r = m + d.opt(238, 278, 339)
    t = d.opt(308, 356, 423)
    high = t + d.opt(47, 56, 65)
    start = -14 if d.left else d.side
    end = r - d.opt(125, 147, 176)
    d.glyph.width = r + (d.opt(65, 76, 93) if d.right else d.side)
    d.path((start, 0), (end, 0), (r - 48, 0, r, 76, r, t * .51),
           (r, t - 51, r - 53, high, r - .49*w, high),
           (m - 51, high, l + 26, t - 33, l, h), (start, h))
    # Shape both openings independently to keep enough white at ExtraBold.
    e = d.opt(30, 78, 119)
    a = m - e * .45
    b = m + e * .55
    inner = r - d.opt(31, 90, 137)
    d.path((l + e, h), (a, h),
           (a + 13, h + 39, a + 16, t - h + 20, a, t - h + 39),
           (a - 41, t - h + 22, l + e + 19, h + 64, l + e, h), counter=True)
    d.path((b, h), (end, h),
           (inner - 15, h, inner, h + 39, inner, t * .52),
           (inner, high - h - 43, inner - 16, high - h, r - .55*w, high - h),
           (b + 16, high - h, b + 12, high - h - 3, b, high - h - 9),
           (b + 17, t - h + 7, b + 16, h + 36, b, h), counter=True)
    if d.right:
        d.rect(end - 8, 0, d.glyph.width + 14, h)
    d.anchors(m, high, 0)


def _draw(d, ch, ligature):
    if ligature:
        arabic._lam_alef(d, ch)
    elif ch in "بتٹپثنلں" or (d.left and ch in "یئ"):
        _letters(d, ch)
    elif ch in "رزڑژوؤ":
        _tail(d, ch)
    elif ch in "ےۓ":
        _barree(d, ch)
    elif ch in "کگ":
        _keheh(d, ch)
    elif ch in "سش":
        _seen(d, ch)
    elif ch == "ی":
        _yeh(d)
    elif ch == "م":
        _meem(d)
    elif ch == "ھ" and (d.left or not d.right):
        _aspirate(d)
    else:
        return False
    return True


def _incline(glyph, rise, skew):
    """Keep dots circular and stems upright. Lift join edges before slanting."""
    width = glyph.width
    for contour in glyph.contours:
        xs = [p.x for p in contour.points]
        ys = [p.y for p in contour.points]
        # Circular dots travel with their host. Never displace a stroke
        # that crosses the advance boundary, even in the thinnest master.
        small = (len(xs) == 12 and 0 < min(xs) and max(xs) < width
                 and max(xs) - min(xs) < 165 and max(ys) - min(ys) < 160)
        middle = (min(xs) + max(xs)) / 2 if small else None
        for p in contour.points:
            x = p.x if middle is None else middle
            p.x += round(skew * (p.y - 365))
            p.y += round(rise * max(0, min(x / width, 1)))
    for anchor in glyph.anchors:
        shift = round(rise * anchor.x / width)
        anchor.x += round(skew * (anchor.y - 365))
        anchor.y += shift


def _space_edges(d):
    """Keep exposed ink inside the advance without opening a cursive join."""
    if d.left and d.right:
        return
    glyph = d.glyph
    xmin, _, xmax, _ = glyph.getBounds()
    left = 0 if d.left else max(0, ceil(25 - xmin))
    right = 0 if d.right else max(0, ceil(xmax + 25 - glyph.width))
    if left:
        glyph.move((left, 0))
    glyph.width += left + right


def extend(font, weight, italic, default=False):
    skew = tan(radians(9)) if italic else 0
    # Include only letters and lam-alefs. Marks and figures stay shared.
    sources = [name for name in font.keys() if name.startswith("uni06")
               and (name[7:] in ("", ".init", ".medi", ".fina") or name.startswith("uni06440"))
               and (0x622 <= int(name[3:7], 16) <= 0x64A or chr(int(name[3:7], 16)) in "ٱٹٺٻټٽپچڈڑژکگںھہۂۃیےۓ")]
    changes, medials, level, cursive = [], [], [], []
    for name in sorted(sources):
        lig = name.startswith("uni06440")
        ch = chr(int(name[7:11] if lig else name[3:7], 16))
        form = name.partition(".")[2]
        for flat in ([False, True] if form == "medi" else [False]):
            alt = name + (".level" if flat else ".ur")
            d = arabic.Drawing(font, weight, False, alt, form=form)
            if not _draw(d, ch, lig):
                d.glyph.copyDataFromGlyph(font[name])
                d.glyph.unicodes = []
                if italic:
                    for item in [p for c in d.glyph for p in c.points] + list(d.glyph.anchors):
                        item.x -= round(skew * (item.y - 365))
            if ch == "ـ":
                d.left = d.right = True
            rise = 0 if flat or ch == "ـ" else (99 if d.left else 137)
            if not d.left and not d.right:
                rise = 0 if ch in "اآأإٱ" else 84
            _incline(d.glyph, rise, skew)
            if default:
                _space_edges(d)
                # At 16 px Android 8 rounds Medium italic's 9.46 px advance
                # down to 9. Retract only the free tip of initial Arabic kaf,
                # leaving the join, mark anchors and advance undisturbed.
                if italic and name == "uni0643.init":
                    for contour in d.glyph:
                        for point in contour.points:
                            if point.y > 640:
                                point.x -= 20
            if flat:
                level.append(alt)
            else:
                changes.append(f"sub {name} by {alt};")
                if form == "medi":
                    medials.append(alt)
            if d.left or d.right:
                entry = f"<anchor {round(d.glyph.width)} {rise}>" if d.right else "<anchor NULL>"
                exit_ = "<anchor 0 0>" if d.left else "<anchor NULL>"
                cursive.append(f"pos cursive {alt} {entry} {exit_};")

    # One lookup per pass. The lookahead sees unmodified medials in reading
    # order. Only the last two medials in each group add to its total rise.
    language = "dflt" if default else "URD"
    inherit = "language URD;" if default else ""
    font.features.text += f"""
@UrduMedial = [{' '.join(medials)}];
@UrduLevel = [{' '.join(level)}];
@UrduContinuation = [@UrduMedial uni0640.ur];
feature rlig {{
    script arab;
    language {language};
    lookup UrduOutlines {{
        lookupflag IgnoreMarks;
        {chr(10).join(changes)}
    }} UrduOutlines;
    lookup UrduHeight {{
        lookupflag IgnoreMarks;
        sub @UrduMedial' @UrduContinuation @UrduContinuation by @UrduLevel;
    }} UrduHeight;
    {inherit}
}} rlig;
feature curs {{
    script arab;
    language {language};
    lookupflag RightToLeft IgnoreMarks;
    {chr(10).join(cursive)}
    {inherit}
}} curs;
"""


def _vowel_margins(font, side):
    """Measure ink to either side of an anchor, including shadda stacks."""
    marks = {}
    for cp in (*range(0x064B, 0x0659), 0x0670):
        name = f"uni{cp:04X}"
        glyph = font[name]
        anchors = {a.name: a.x for a in glyph.anchors}
        if "_" + side not in anchors:
            continue
        attach = anchors["_" + side]
        lo, _, hi, _ = glyph.getBounds()
        marks[name] = lo - attach, hi - attach, anchors[side] - attach
    shift = marks.get("uni0651", (0, 0, 0))[2]
    lo = min(v[0] for v in marks.values()) + min(0, shift)
    hi = max(v[1] for v in marks.values()) + max(0, shift)
    if side == "arabTop":
        marks["uni064F.stack"] = None
        marks["uni0653.high"] = None
    else:
        marks["uni064D.deep"] = None
    return list(marks), lo, hi


def space_vowels(masters):
    """Give a marked letter extra advance only at its exposed ends.

    A narrow alef or lam can be much slimmer than its vowel. Keep the
    spacing of unmarked letters, and keep each joining edge at the same
    position relative to its neighbour. Use the same glyph set in all
    masters so that the margins interpolate with the outlines.
    """
    padding = {}
    for weight, font in masters.items():
        limits = {side: _vowel_margins(font, side) for side in ("arabTop", "arabBottom")}
        # A shadda above and a kasra below can occur on the same letter.
        # Use the union of both margins regardless of mark order.
        for name in sorted(font.keys()):
            if not (name.startswith("uni06") and name.endswith(".ur")):
                continue
            if ".medi." in name or name == "uni0640.ur":
                continue
            glyph = font[name]
            left = right = 0
            for anchor in glyph.anchors:
                side = anchor.name.partition("_")[0]
                if side not in limits:
                    continue
                _, lo, hi = limits[side]
                if ".init." not in name:
                    left = max(left, ceil(25 - anchor.x - lo))
                if ".fina." not in name:
                    right = max(right, ceil(anchor.x + hi + 25 - glyph.width))
            if left or right:
                padding.setdefault(name, {})[weight] = left, right
    marks = [mark for names, _, _ in limits.values() for mark in names]
    # A small allowance on the common form avoids switching glyphs for
    # a few units of space. Only the free right edge can change here,
    # since a final letter already has its cursive entry at its width.
    for name, amounts in list(padding.items()):
        if all(left == 0 and right <= 40 for left, right in amounts.values()):
            for weight, (_, right) in amounts.items():
                masters[weight][name].width += right
            del padding[name]
    for weight, font in masters.items():
        names = sorted(padding)
        forms, cursive = [], []
        for name in names:
            alt = name[:-3] + ".marked.ur"
            glyph = font.newGlyph(alt)
            glyph.copyDataFromGlyph(font[name])
            glyph.unicodes = []
            categories = font.lib["public.openTypeCategories"]
            categories[alt] = categories.get(name, "base")
            left, right = padding[name].get(weight, (0, 0))
            if left:
                glyph.move((left, 0))
            glyph.width += left + right
            forms.append(alt)
            if ".init." in name:
                cursive.append(f"pos cursive {alt} <anchor NULL> <anchor 0 0>;")
            elif ".fina." in name:
                cursive.append(f"pos cursive {alt} <anchor {round(glyph.width)} 137> <anchor NULL>;")
        font.glyphOrder = font.glyphOrder + forms

        # The right tip of the final alef's madda can meet a shadda or
        # dammatan on the previous letter. Shorten only the wave, keeping
        # the stem, advance and cursive entry unchanged. Do this after
        # UrduMarked so the alef can also carry a vowel of its own.
        alefs = ["uni0622.fina.ur"]
        if "uni0622.fina.marked.ur" in forms:
            alefs.append("uni0622.fina.marked.ur")
        short = []
        for name in alefs:
            alt = name[:-3] + ".short.ur"
            glyph = font.newGlyph(alt)
            glyph.copyDataFromGlyph(font[name])
            glyph.unicodes = []
            font.lib["public.openTypeCategories"][alt] = "base"
            wave, = [c for c in glyph if min(p.y for p in c.points) > 740]
            left = min(p.x for p in wave.points)
            for point in wave.points:
                point.x = left + round((point.x - left) * .76)
            short.append(alt)
            cursive.append(f"pos cursive {alt} <anchor {round(glyph.width)} 137> <anchor NULL>;")
        font.glyphOrder = font.glyphOrder + short
        font.features.text += f"""
feature rlig {{
script arab;
language dflt;
lookup UrduMarked {{
    lookupflag 0;
    sub [{' '.join(names)}]' [{' '.join(marks)}] by [{' '.join(forms)}];
}} UrduMarked;
lookup UrduMadda {{
    lookupflag 0;
    sub [{' '.join(marks)}] [{' '.join(alefs)}]' by [{' '.join(short)}];
}} UrduMadda;
language URD;
}} rlig;
"""
        # Keep all entry and exit anchors in one cursive lookup.
        font.features.text = font.features.text.replace(
            "lookupflag RightToLeft IgnoreMarks;",
            "lookupflag RightToLeft IgnoreMarks;\n    " + "\n    ".join(cursive), 1)


def set_static_entries(font):
    """Match CFF cursive entries to the interpolated advances.

    Instantiator copies feature text from Regular, including its numeric
    entry positions. The variable compiler interpolates these in GPOS.
    Static CFF needs the same positions from the current instance.
    """
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            sub = getattr(subtable, "ExtSubTable", subtable)
            if not hasattr(sub, "EntryExitRecord"):
                continue
            for name, record in zip(sub.Coverage.glyphs, sub.EntryExitRecord):
                if name.endswith((".ur", ".level")) and record.EntryAnchor:
                    record.EntryAnchor.XCoordinate = font["hmtx"][name][0]
