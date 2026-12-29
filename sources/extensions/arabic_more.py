"""Sora Arabic extensions for Persian, Central Kurdish, Uyghur, Pashto and Sindhi.

Use the level, shared Arabic drawing and joining system. The Urdu-specific
descending alternates remain confined to Urdu text. The form sets below
follow Unicode ArabicShaping.txt, including right-joining YEH WITH TAIL.
"""

from . import arabic, arabic_marks, urdu

DUAL = "ٿڀځڃڄڅڇښڤڦڪګڭڱڳڵڻڼێې"
RIGHT = "ډڊڌڍڏړڕږڙۀۆۇۈۋۍە"


def _grid(d, x, edge, rows, *, below=False, small=False):
    """Rows of one or two dots, in reading order from the edge of the body."""
    size = d.opt(49, 67, 79) if small else d.opt(58, 94, 118)
    pitch = d.opt(88, 96, 103) if small else d.opt(108, 130, 145)
    step = -1 if below else 1
    y = edge + step * ((24 if small else 48) + size / 2)
    for i, count in enumerate(rows):
        for j in range(count):
            d.oval(x + (j - (count - 1) / 2) * pitch, y + i * step * pitch, size * .52, size / 2)
    return y + step * (pitch * (len(rows) - 1) + size / 2)


def _v(d, x, y):
    half, h = d.opt(94, 116, 132), d.opt(138, 157, 174)
    stroke, tip = d.opt(27, 54, 77), d.opt(16, 29, 45)
    d.path((x - half, y + h), (x - tip, y), (x + tip, y), (x + half, y + h),
           (x + half - stroke, y + h), (x, y + d.opt(25, 56, 78)), (x - half + stroke, y + h))
    return y + h


def _ring(d, x, edge):
    r, stroke = d.opt(69, 84, 98), d.opt(22, 42, 58)
    y = edge - r + 9
    d.oval(x, y, r, r)
    d.oval(x, y, r - stroke, r - stroke, counter=True)
    return y - r


def _swash_kaf(d):
    """Sindhi swash kaf. Its long horizontal foot replaces the upright cup."""
    l = -14 if d.left else d.side
    a = l + d.opt(146, 160, 179)
    r = a + d.opt(550, 600, 664)
    y = d.opt(330, 346, 362)
    x = r - d.opt(188, 217, 249)
    t = (y + d.h) / 2
    d.path((l, 0), (x, 0), (r - 74, 0, r, t - 80, r, t),
           (r, t + 82, r - 69, y + d.h, x, y + d.h),
           (a + d.s, y + d.h), (x + 24, 730 - d.h), (x + 24, 730),
           (a, y + d.h), (a, y), (x, y),
           (x + 77, y, r - d.s, y - 43, r - d.s, t),
           (r - d.s, t - 43, x + 77, d.h, x, d.h), (l, d.h))
    d.glyph.width = r + (78 if d.right else d.side)
    if d.right:
        d.rect(x - 12, 0, d.glyph.width + 14, d.h)
    return (l + r) / 2, 730, 0


class _Letter(arabic.Drawing):
    def anchors(self, x, top, bottom, suffix="", top_shift=0):
        # Store unslanted coordinates until the distinguishing signs are on.
        self.ink = x, top, bottom

    def dots(self, x, y, count=1):
        # For the feh, noon and yeh skeletons, replace the regular dots.
        return y

    def draw(self, char):
        if char in "ٿڀ":
            arabic._teeth(self, "ب")
        elif char in "ځڃڄڅڇ":
            arabic._jeem(self, "ح")
        elif char in "ډڊڌڍڏ":
            arabic._dal(self, "د")
        elif char in "ړڕږڙ":
            arabic._reh(self, "ر")
        elif char == "ښ":
            arabic._seen(self, "س")
        elif char in "ڤڦ":
            arabic._loop(self, "ف")
        elif char == "ڪ":
            self.ink = _swash_kaf(self)
        elif char in "ګڱڳ":
            self.ink = urdu._keheh(self, char != "ګ")
        elif char == "ڭ":
            arabic._kaf(self, "ك")
        elif char == "ڵ":
            arabic._teeth(self, "ل")
        elif char in "ڻڼ":
            arabic._teeth(self, "ن")
        elif char in "ۀە":
            arabic._heh(self, "ه")
        elif char in "ۆۇۈۋ":
            arabic._loop(self, "و")
        elif char in "ۍێې":
            arabic._yeh(self, "ي" if self.left or char == "ې" else "ى")
        else:
            raise ValueError(char)

        x, top, bottom = self.ink
        if char in "ړڕږڙ":
            x -= self.opt(76, 90, 102)
        if char in "ځۀ":
            if char == "ۀ" and self.right:
                top += 52
            top = arabic._hamza(self, x, top + 58)
        elif char == "ە" and self.right:
            top += 52
        elif char in "ٿڦڙ":
            top = _grid(self, x, top, (2, 2))
        elif char == "ڀ":
            bottom = _grid(self, x, bottom, (2, 2), below=True)
        elif char in "ڃڄڇ":
            rows = {"ڃ": (2,), "ڄ": (1, 1), "ڇ": (2, 2)}[char]
            if self.left:
                bottom = _grid(self, x, bottom, rows, below=True)
            else:
                # As in tcheh, put the dots within the open bowl in long forms.
                center = x + (self.opt(20, 36, 56) if not self.right else self.opt(14, 8, -25))
                _grid(self, center, self.opt(109, 124, 136), rows, below=True, small=True)
        elif char in "څڤۋ":
            top = super().dots(x, top, 3)
        elif char == "ڌ":
            top = super().dots(x, top, 2)
        elif char == "ڏ":
            top = _grid(self, x, top, (1, 2))
        elif char in "ډړڼ":
            if char == "ڼ":
                top = super().dots(x, top, 1)
            if char == "ړ":
                x = self.side + self.opt(94, 100, 111)
            if char == "ڼ" and self.left:
                # Sit on the exit curve. A ring centred under the stem
                # would float below the join in the initial and medial.
                bottom = _ring(self, x - self.opt(87, 93, 103), bottom + 14)
            else:
                bottom = _ring(self, x, bottom)
        elif char in "ڊڍ":
            bottom = super().dots(x, bottom, -1 if char == "ڊ" else -2)
        elif char in "ښږ":
            top = super().dots(x, top, 1)
            bottom = super().dots(x, bottom, -1)
        elif char == "ڕ":
            bottom -= self.opt(138, 157, 174) + 51
            _v(self, self.side + 146, bottom)
        elif char == "ګ":
            # The ring touches the underside of the rising arm at its tip.
            tip = self.opt(84, 93, 106) if self.left else self.opt(333, 349, 374)
            tip += self.opt(337, 373, 432) + self.opt(12, 8, 0)
            _ring(self, tip - self.opt(54, 65, 77), top - self.h - self.opt(24, 27, 30))
        elif char == "ڭ":
            if self.left:
                x -= 40
            else:
                top = self.h + self.opt(165, 132, 86) + 254
            top = max(730, _grid(self, x, top, (2, 1)))
        elif char == "ڱ":
            top = super().dots(x - 38, top - 50, 2)
        elif char in "ڳې":
            bottom = _grid(self, x, bottom, (1, 1), below=True)
        elif char in "ڵۆێ":
            if char == "ڵ" and not self.left:
                x += self.opt(239, 250, 263)
            if char == "ێ":
                if self.left:
                    bottom = super().dots(x, bottom, -2)
                else:
                    x = self.side + 116
                    top = 185
            top = _v(self, x, top + 56)
        elif char == "ڻ":
            top = urdu._retroflex(self, x, top)
        elif char == "ۇ":
            with_sign = top + 58
            start = len(self.glyph)
            top = with_sign + arabic_marks._damma(self, False)
            for contour in list(self.glyph)[start:]:
                contour.move((round(x + self.skew * with_sign), with_sign))
        elif char == "ۈ":
            half = self.opt(12, 25, 37)
            self.rect(x - half, top + 56, x + half, top + self.opt(222, 247, 270))
            top += self.opt(222, 247, 270)
        elif char == "ۍ":
            extension = self.opt(144, 166, 193)
            self.glyph.move((extension, 0))
            self.glyph.width += extension
            x += extension
            self.rect(self.side, 183 - self.h, self.side + extension + self.s, 183)
        super().anchors(x, top, bottom)


def extend(masters, italic):
    for weight, font in masters.items():
        rules = {tag: [] for tag in ("init", "medi", "fina")}
        order = []
        for char in DUAL + RIGHT:
            name = f"uni{ord(char):04X}"
            _Letter(font, weight, italic, name, ord(char)).draw(char)
            order.append(name)
            for tag in rules:
                if char in RIGHT and tag != "fina":
                    continue
                alternate = f"{name}.{tag}"
                _Letter(font, weight, italic, alternate, form=tag).draw(char)
                order.append(alternate)
                rules[tag].append(f"sub {name} by {alternate};")
        # Keep the substitutions in the existing Arabic lookups so both
        # default-language and explicitly tagged runs inherit the full set.
        fea = font.features.text
        for tag, lines in rules.items():
            start = fea.index(f"feature {tag} {{\nscript arab;")
            end = fea.index("language ARA;", start, fea.index("} " + tag + ";", start))
            fea = fea[:end] + "\n".join(lines) + "\n" + fea[end:]
        font.features.text = fea
        font.glyphOrder = font.glyphOrder + order
