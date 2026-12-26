"""Armenian on Sora's Latin grid, in Thin, Regular and ExtraBold.

Use the same drawing pen, optical overshoots and italic pivots as Cyrillic.
All lengths are in 1000 units per em. The two cases share the proportions
of their stems but use different shoulder and descender constructions.
"""

from .cyrillic import _Forms, _name


class _Armenian(_Forms):
    def letter(self, ch, width):
        self.g = self.font.newGlyph(_name(ch))
        self.g.width = round(width)
        self.g.unicodes = [ord(ch)]

    def shared(self, ch, name):
        self.letter(ch, self.font[name].width)
        self.g.getPen().addComponent(name, (1, 0, 0, 1, 0, 0))

    def turn(self, l, r, y, left, right, *, depth=None, stem=None, bar=None):
        """Open U or inverted U, with separately cut terminals.

        Like U, the shoulder flattens a little before turning into the
        vertical. Pull the inner tangent back at the heavy master.
        """
        v, b = stem or self.v, bar or self.bar
        c = (l + r) / 2
        rad = c - l
        sign = 1 if left > y else -1
        z = y + sign * (depth or rad)
        a = y + sign * b
        i = z - sign * v * .12
        k, j = .655 * rad, .635 * (rad - v)
        self.draw((l, left), (l, z), (l, z + .61*(y-z), c-k, y, c, y),
                  (c+k, y, r, z + .61*(y-z), r, z), (r, right), (r-v, right),
                  (r-v, i), (r-v, i + .6*(a-i), c+j, a, c, a),
                  (c-j, a, l+v, i + .6*(a-i), l+v, i), (l+v, left))

    def oval(self, l, r, low, high, *, stem=None, bar=None):
        """Broad Sora bowls with slightly lighter horizontal strokes."""
        v, b = stem or self.v, bar or self.bar
        x, y = (l+r)/2, (low+high)/2
        for hole in (False, True):
            dx, dy = (.622 if hole else .644) * (r-x), .53 * (high-y)
            self.draw((x, low), (x+dx, low, r, y-dy, r, y),
                      (r, y+dy, x+dx, high, x, high),
                      (x-dx, high, l, y+dy, l, y),
                      (l, y-dy, x-dx, low, x, low), hole=hole)
            l, r, low, high = l+v, r-v, low+b, high-b

    def hook(self, x, top, end, *, left=False):
        """An ascending stem bending into a short, flat flag."""
        v, b = self.v, self.bar
        y = top - self.val(124, 148, 180)
        k = -1 if left else 1
        a, r = x + k*v, x + k*self.val(136, 166, 210)
        self.draw((x, y-134), (x, y), (x, y+.68*(top-y), x+.3*(r-x), top, r, top),
                  (end, top), (end, top-b), (r, top-b),
                  (a+.34*(r-a), top-b, a, y+.65*(top-b-y), a, y), (a, y-134))

    def arch(self, l, r, y, end, *, top=None, base=0, stem_top=None):
        """Asymmetric n shoulder, cut short on the right in բ and ր."""
        v, b = self.v, self.bar
        top = top or self.h + self.over
        stem_top = stem_top or self.h
        t = v if stem_top > top else self.val(26, 76, 144)
        c = (l+r)/2
        p = c + self.val(6, 29, 64)
        inside = top-b
        self.draw((l, base), (l+v, base), (l+v, y),
                  (l+v, y+.62*(inside-y), c-.6*(c-l-v), inside, c, inside),
                  (c+.64*(r-v-c), inside, r-v, y+.62*(inside-y), r-v, y),
                  (r-v, end), (r, end), (r, y-14),
                  (r, y-14+.66*(top-y+14), p+.67*(r-p), top, p, top),
                  (p-.6*(p-l), top, l+.74*t, top-.43*(top-y), l+.74*t, y-18),
                  (l+t, y-18), (l+t, stem_top), (l, stem_top))

    def cup(self, l, r, left, right, end=0, floor=None):
        """Upright terminal with a tapered join, as on the Latin u."""
        v, b = self.v, self.bar
        base = -self.over if floor is None else floor
        y = base + (257 if self.caps else 230)
        c = (l+r)/2
        p = c-self.val(4, 24, 55)
        inner = base+b
        t = v if end < base else self.val(26, 76, 144)
        self.draw((l, left), (l, y),
                  (l, y-.65*(y-base), p-.66*(p-l), base, p, base),
                  (p+.68*(r-.67*t-p), base, r-.67*t, y-.63*(y-base), r-.67*t, y),
                  (r-t, y), (r-t, end), (r, end), (r, right), (r-v, right),
                  (r-v, y), (r-v, y-.62*(y-inner), c+.6*(r-v-c), inner, c, inner),
                  (c-.62*(c-l-v), inner, l+v, y-.6*(y-inner), l+v, y), (l+v, left))

    def lower_stems(self):
        h, v, b, s, o = self.h, self.v, self.bar, self.side, self.over
        cap, desc = self.font.info.capHeight, -200
        self.shared('օ', 'o')
        self.shared('ս', 'u')
        self.shared('ո', 'n')
        self.shared('ՠ', 'm')

        # Two connected cups. The middle stem reaches the x-height. Rotate
        # Sora's m about half the x-height, keeping the lean in the italic.
        w = self.font['m'].width
        for ch in 'ապ':
            self.letter(ch, w)
            self.copy('m', x=w, y=h, sx=-1, sy=-1)
            if ch == 'պ':
                self.box(w-s-v, desc, w-s, .4*h)

        n = self.font['n'].width
        r = n - self.val(102, 84, 56)
        tip = self.val(106, 108, 120)
        for ch in 'բդըիղր':
            foot = ch in 'դղ'
            self.letter(ch, r + (tip + self.round if foot else s))
            end = {'բ': self.val(184, 212, 233), 'դ': desc, 'ղ': desc, 'ր': 146}.get(ch, 0)
            self.arch(s, r, 319, end, base=0 if ch == 'ղ' else desc,
                      stem_top=cap if ch == 'ի' else h)
            if ch in 'բդ':
                self.box(s+v/2 if ch == 'բ' else r-v/2, 0, r+(tip if foot else 20), b)
            if ch in 'ըղ':
                self.box(s if ch == 'ը' else r-v, desc, r+(tip if foot else 18), desc+b)

        # A slim foot on liwn, a broad one on yiwn.
        for ch, y in [('լ', desc), ('ւ', 0)]:
            end = s+v+self.val(222, 210, 190)
            self.letter(ch, end+self.round)
            self.box(s, y, s+v, h)
            self.box(s+v/2, y, end, y+b)

        # Match the stem itself. Italic q has extra space on the right
        # in the heavy master to clear the following letter.
        x = self.val(566, 597, 642)
        for ch, y, length in [('գ', 0, tip), ('զ', desc, 2*tip)]:
            self.letter(ch, x+length+self.round)
            self.copy('q')
            self.box(x-.7*v, y, x+length, y+b)

        l = self.val(94, 80, 54)
        r = self.font['u'].width - self.val(110, 94, 68)
        for ch in 'եկմվև':
            high = ch in 'եկև'
            width = r+s if ch in 'եկ' else r+self.round+self.val(208, 222, 248)
            self.letter(ch, width)
            # The right stem continues below the baseline in ken and vew.
            # The lower join meets it a little above the baseline.
            end = h if ch != 'ե' else h*.63
            self.cup(l, r, cap if high else h, end, desc if ch in 'կվ' else 0)
            if ch == 'ե':
                self.box(l+v/2, h-b, r+16, h)
            elif ch == 'մ':
                self.hook(r-v, cap+o, width-self.round)
            elif ch in 'վև':
                y = desc if ch == 'վ' else 0
                self.box(r-v/2, y, width-self.round, y+b)
                if ch == 'վ':
                    self.box(r-v, h-40, r, cap)

        # Ho has a curved hood above the shoulder, like a compact f.
        self.letter('հ', n)
        self.arch(s, r, 300, 0, top=h-14, stem_top=cap-144)
        self.hook(s, cap+o, r-6)

        # Yi has the tail of j but no dot or left flag.
        w = self.font['jdotless'].width
        for ch in 'յֈ':
            self.letter(ch, w+(128 if ch == 'ֈ' else 0))
            self.copy('jdotless', contours=[0])
            if ch == 'ֈ':
                self.draw((36, 120), (w+88, 310), (w+88, 310+b), (36, 120+b))

        self.letter('է', self.val(474, 506, 540))
        x = self.g.width-self.round
        self.box(s, 0, s+v, cap)
        self.box(s+v/2, h-b, x, h)
        self.downturn(s+v/2, x-18, 0, -166)

        self.letter('խ', n+self.val(266, 286, 306))
        a = self.g.width - n + l
        self.box(s, desc, s+v, cap)
        self.box(s+v/2, h-b, a+v, h)
        self.cup(a, a+r-l, h, h)

        # Piwr joins two shoulders on a single descending stem.
        w = self.font['m'].width
        x = (w-v)/2
        self.letter('փ', w)
        self.cup(l, x+v, h, 392, desc)
        self.arch(x, w-l, 319, 0, stem_top=cap)

        # Now starts with a turned head. A slightly bowed stroke leads
        # into the bottom cup rather than a second straight ascender.
        self.letter('ն', r+s)
        a = l+self.val(106, 116, 126)
        t = cap+o
        self.draw((l-20, t), (l-20, h+38, l-8, h, a, h-b*.46),
                  (a-56, h-130, l, 322, l, 218),
                  (l+v, 218), (l+v, 330, a+v, h-90, a+v, h-b*.56),
                  (a+v, h+b*.44), (l+v+2, h+b*.44, l+v-20, h+56, l+v-20, t))
        self.cup(l, r, 242, h)

    def downturn(self, start, end, y, low):
        v, b = self.v, self.bar
        x = end-self.val(156, 173, 222)
        z = y+b-self.val(148, 166, 207)
        self.draw((start, y), (x, y), (x+.7*(end-v-x), y, end-v, z+.67*(y-z), end-v, z),
                  (end-v, low), (end, low), (end, z),
                  (end, z+.66*(y+b-z), x+.66*(end-x), y+b, x, y+b), (start, y+b))

    def loops(self):
        h, v, o, s, edge = self.h, self.v, self.over, self.side, self.round
        b = self.val(30, 84, 140) if self.caps else self.val(28, 78, 122)
        t = self.val(32, 96, 158)
        cap = self.font.info.capHeight
        desc = 0 if self.caps else -200
        w = self.val(764, 782, 826) if self.caps else self.val(650, 682, 732)
        z = h+o

        # Zhe: a suspended bowl with a projecting horizontal.
        self.letter('Ժ' if self.caps else 'ժ', w)
        r = w-edge-self.val(116, 106, 92)
        y = self.font.info.xHeight
        l = edge
        m = (l+r)/2
        self.draw((r-v, y), (m, y), (l+.32*(m-l), y, l, .81*y, l, .48*y),
                  (l, .19*y, l+.32*(m-l), -o, m, -o),
                  (r-.32*(r-m), -o, r, .17*y, r, .48*y),
                  (r, cap), (r-v, cap), (r-v, .48*y),
                  (r-v, o+b+42, m+.58*(r-v-m), -o+b, m, -o+b),
                  (m-.58*(m-l-v), -o+b, l+v, .29*y, l+v, .48*y),
                  (l+v, .7*y, m-.63*(m-l-v), y-b, m, y-b), (r-v, y-b))
        self.box(r-v-10, y-b, w-edge, y)

        # To: its returned stroke curls into a second, smaller bowl.
        w += self.val(66, 76, 140)
        self.letter('Թ' if self.caps else 'թ', w)
        r = w-edge-self.val(120, 115, 106)
        l = s + self.val(158, 182, 236)
        y = self.val(415, 424, 450) if self.caps else self.val(335, 346, 369)
        a = (s+r)/2
        m = (l+r)/2
        p = y*.48
        j = min(z-120, y-15)
        # Left upright flares into the arch in the lowercase.
        self.draw((s, desc), (s, j), (s, j+.63*(z-j), a-.64*(a-s), z, a, z),
                  (a+.66*(r-a), z, r, j+.61*(z-j), r, j),
                  (r, p), (r, p*.31, m+.69*(r-m), -o, m, -o),
                  (m-.7*(m-l), -o, l, p*.34, l, p),
                  (l, p+.69*(y-p), m-.66*(m-l), y, m, y),
                  (w-edge, y), (w-edge, y-b), (m, y-b),
                  (m-.66*(m-l-t), y-b, l+t, p+.62*(y-b-p), l+t, p),
                  (l+t, p-.6*(p-b+o), m-.65*(m-l-t), b-o, m, b-o),
                  (m+.65*(r-t-m), b-o, r-t, p-.6*(p-b+o), r-t, p),
                  (r-t, j), (r-t, j+.6*(z-b-j), a+.65*(r-t-a), z-b, a, z-b),
                  (a-.63*(a-s-v), z-b, s+v, j+.61*(z-b-j), s+v, j),
                  (s+v, desc))
        if not self.caps:
            self.box(s, h*.44, s+.79*v, h)

        # The head of ծ is carried into the left shoulder of the bowl.
        w = self.font[self.o].width
        self.letter('Ծ' if self.caps else 'ծ', w)
        r = w-edge
        y = self.font.info.xHeight+o
        self.oval(edge, r-34, -o, y)
        l = edge+self.val(24, 26, 26)
        a = .51*w
        self.draw((l, cap+o), (l+v, cap+o),
                  (l+v, y+26, a-.43*(a-l-v), y, a, y),
                  (r+16, y), (r+16, y-b), (a, y-b),
                  (l+.32*(a-l), y-b, l, y+.1*(cap-y), l, cap+o))

        # Feh uses two opposing bowls around the stem. Its lower loop
        # turns up again at the left with the same flat ending as S.
        w = self.val(780, 792, 826) if self.caps else self.val(690, 722, 772)
        self.letter('Ֆ' if self.caps else 'ֆ', w)
        m, l, r = .51*w, edge+16, w-edge
        y, top = 366, cap+o
        a, d = m-v/2, m+v/2
        self.box(a, desc, d, top)
        self.bowl(l, m+2, y-b/2, top, b, mirror=True)
        self.draw((m-18, y+b/2), (m+8, y+b/2),
                  (r-.3*(r-m), y+b/2, r, 339, r, 201),
                  (r, 56, m+.65*(r-m), -o, m, -o),
                  (l+.17*(m-l), -o, l-18, 61, l-18, 182),
                  (l-18+t, 182), (l-18+t, 182-.68*(182-b+o), m-.62*(m-l-t+18), b-o, m, b-o),
                  (m+.62*(r-m-t), b-o, r-t, 201-.64*(201-b+o), r-t, 201),
                  (r-t, 201+.61*(y-b/2-201), m+.62*(r-m-t), y-b/2, m+8, y-b/2),
                  (m-18, y-b/2))

        # Keh: leave daylight between the loop and the low crossbar.
        if not self.caps:
            w = self.font['p'].width + 40
            self.letter('ք', w)
            self.copy('p', x=40)
            self.box(self.val(24, 24, 22), -156, w-edge, -156+self.val(30, 79, 100))
        else:
            w = self.val(760, 790, 850)
            self.letter('Ք', w)
            l, r = s+60, w-edge
            y = self.val(264, 279, 302)
            m, p = (l+r)/2, (z+y)/2
            self.draw((l, 0), (l+v, 0), (l+v, y), (m, y),
                      (m+.62*(r-m), y, r, p-.57*(p-y), r, p),
                      (r, p+.57*(z-p), m+.62*(r-m), z, m, z),
                      (m-.66*(m-l), z, l, p+.61*(z-p), l, p))
            self.draw((l+v, y+b), (m, y+b),
                      (m+.6*(r-v-m), y+b, r-v, p-.6*(p-y-b), r-v, p),
                      (r-v, p+.6*(z-b-p), m+.6*(r-v-m), z-b, m, z-b),
                      (m-.65*(m-l-v), z-b, l+v, p+.62*(z-p-b), l+v, p), hole=True)
            self.box(edge-8, 72, r, 72+b)

    def lower_curves(self):
        h, o, s, v = self.h, self.over, self.side, self.v
        l, z, b = self.round, h+o, self.val(30, 82, 135)
        cap = self.font.info.capHeight
        self.shared('ց', 'g')
        # Begin տ with u and finish on the shoulder of n.
        w = self.font['m'].width
        x = (w-v)/2
        self.letter('տ', w)
        self.cup(s, x+v, h, h)
        self.arch(x, w-s, 319, 0)

        # Cha has a re-entrant diagonal cut and a short level foot.
        w = self.val(498, 536, 580)
        self.letter('չ', w)
        r, m, y = w-l, w*.43, 184
        t = self.val(26, 72, 120)
        self.draw((l+64, h), (l+64+v, h),
                  (l+v+8, h-114, r-92, 310, r-10, y),
                  (w*.55, 12, l+v, 2, l+v, -62),
                  (l+v, -92, m-30, -200+b, m, -200+b),
                  (r+8, -200+b), (r+8, -200), (m, -200),
                  (l+36, -200, l, -157, l, -70),
                  (l, 15, w*.38, 62, r-1.6*t-16, y),
                  (w*.4, 321, l-4, 380, l+64, h))

        # Sha's descending curve is a single continuous sweep.
        w = self.val(554, 580, 610)
        self.letter('շ', w)
        r, m = w-l, w/2
        self.draw((l+18, h-199), (l+18, z-77, m-136, z, m, z),
                  (r-78, z, r, z-76, r, 350),
                  (r, 96, l+v, 86, l+v, -47),
                  (l+v, -47-.69*(153-b), m-.62*(m-l-v), -200+b, m, -200+b),
                  (r, -200+b), (r, -200), (m-16, -200),
                  (l+48, -200, l, -145, l, -54),
                  (l, 182, r-v, 171, r-v, 350),
                  (r-v, 350+.62*(z-b-350), m+.63*(r-v-m), z-b, m, z-b),
                  (m-.63*(m-l-18-v), z-b, l+18+v, 350+.62*(z-b-350), l+18+v, h-199))

        # Jheh: a pointed loop, crossing into an extended foot.
        w = self.val(590, 640, 708)
        self.letter('ջ', w)
        r, m = w-l, w/2
        a = self.val(32, 86, 150)
        self.draw((m, z+16), (r-64, z-69, r, 370, r, 238),
                  (r, 40, l+v+14, -2, l+v+14, -80),
                  (l+v+14, -80-.65*(120-b), m-24, -200+b, m+6, -200+b),
                  (r, -200+b), (r, -200), (m-26, -200),
                  (l+75, -200, l+14, -158, l+14, -85),
                  (l+14, 59, r-v, 83, r-v, 238),
                  (r-v, 324, m+.57*(r-v-m), z-1.43*b, m, z-1.17*b),
                  (m-.57*(m-l-v), z-1.43*b, l+v, 324, l+v, 238),
                  (l+v, 142, m-8, 90, m+.43*a, 61),
                  (m-.34*a, 6), (l+48, 99, l, 138, l, 238),
                  (l, 370, l+64, z-69, m, z+16))

        # Ra: the tuck under the shoulder distinguishes it from vo.
        w = self.val(658, 686, 712)
        self.letter('ռ', w)
        r, m = w-s-6, w*.5
        self.draw((s, 0), (s+v, 0), (s+v, 312),
                  (s+v, 312+.62*(z-b-312), m-.63*(m-s-v), z-b, m, z-b),
                  (m+.63*(r-v-m), z-b, r-v, 312+.62*(z-b-312), r-v, 312),
                  (r-v, 210, m+30, 116, m-12, b), (m-12, 0), (w-l, 0),
                  (w-l, b), (m+1.16*v, b),
                  (r-24, b+54, r, 221, r, 312),
                  (r, 312+.63*(z-312), m+.69*(r-m), z, m+24, z),
                  (s+112, z, s+.6*v, 474, s+.6*v, 315),
                  (s+.8*v, 315), (s+.8*v, h), (s, h))

        # The left arm of ճ crosses the bowl at x-height.
        # Its ascending hook curves back to the right.
        w = self.val(620, 646, 696)
        self.letter('ճ', w)
        r, m = w-s, w*.5
        a = l+86
        self.hook(a, cap+o, r)
        self.box(l, h-b, m, h)
        self.draw((a, 563), (a, 230), (a, 66, a+80, -o, m, -o),
                  (r-70, -o, r, 66, r, 234), (r, 256),
                  (r, 432, m+132, h, m, h), (a+v/2, h),
                  (a+v/2, h-b), (m, h-b),
                  (m+.63*(r-v-m), h-b, r-v, 390, r-v, 246),
                  (r-v, 246-.62*(246-b+o), m+.62*(r-v-m), b-o, m, b-o),
                  (m-.62*(m-a-v), b-o, a+v, 246-.62*(246-b+o), a+v, 246),
                  (a+v, 563))
        self.box(r-v, 0, r, 256)

        # Ja's ascending flag folds into the top of the diagonal.
        w = self.val(624, 670, 756)
        self.letter('ձ', w)
        m, r = .48*w, w-l
        a = .64*w
        # Land the return inside the diagonal even in Thin.
        joint = self.val(492, 493, 512)
        self.draw((l+54, cap+o), (l+54+v, cap+o),
                  (l+54+v, h+30, m-30, h, a+60, h), (a+60, h-b),
                  (m, h-b-40, l+v, 335, l+v, 196),
                  (l+v, 196-.6*(196-b+o), m-.66*(m-l-v), b-o, m, b-o),
                  (m+.48*(a-m), b-o, a+34-.51*v, 83+.42*b, joint, 203),
                  (joint+8, 182), (a+32, 67, m+88, -o, m-14, -o),
                  (l+66, -o, l, 64, l, 182),
                  (l, 310, l+72, 397, a-1.12*v, h-b*.52),
                  (l+80, h-b*.24, l+54, h+46, l+54, cap+o))
        self.draw((a-v*.77, h-b*.67), (a+v*.21, h-b*.67), (r+12, 0), (r+12-v, 0))

    def capitals(self):
        h, o, v, b = self.h, self.over, self.v, self.bar
        edge, s = self.round, self.side
        z, xh = h+o, self.font.info.xHeight
        w = self.font['U'].width
        l = self.val(116, 92, 60)
        r = w-l
        flag = self.val(140, 138, 132)
        self.shared('Օ', 'O')
        self.shared('Տ', 'S')
        self.shared('Ս', 'U')
        self.shared('Լ', 'L')
        self.shared('Յ', _name('З'))

        # The tail of ayb is a short diagonal with vertical ends, leaving
        # daylight at the inner edge of the last upright.
        self.letter('Ա', r+edge+64)
        self.turn(l, r, -o, h, h)
        x, y = r+64, self.val(181, 177, 166)
        self.draw((w*.53, y), (x, -34), (x, -34+1.15*b), (w*.53, y+1.15*b))

        for ch in 'ՄՆ':
            a = 0 if ch == 'Մ' else flag+edge-l
            self.letter(ch, w+flag+edge-l)
            self.turn(l+a, r+a, -o, h, h if ch == 'Մ' else xh)
            if ch == 'Մ':
                self.box(r-v/2, h-b, r+flag, h)
            else:
                self.box(edge, h-b, l+a+v/2, h)

        # Vo, ra, da, ghat, ben, et, reh and peh share a round roof.
        for ch in 'ՈՌԴՂԲԸՐՊ':
            shorten = ch in 'ԲԸՐ'
            a = l if ch not in 'ԴՂՊ' else edge
            end = r+a-l
            extra = flag if ch in 'ՌԴՂ' else 18 if shorten else 0
            width = end+extra+(edge if extra or shorten else l)
            self.letter(ch, width)
            self.turn(a, end, z, 368 if ch in 'ԴՂՊ' else 0, self.val(354, 368, 418) if shorten else 0,
                      depth=self.val(286, 304, 316))
            if ch in 'ԴՌ':
                self.box(end-v/2, 228, end+flag, 228+b)
            if ch == 'Բ':
                self.box(a+v/2, 206, end+extra, 206+b)
            if ch in 'ԸՂ':
                self.box(a+v/2 if ch == 'Ը' else end-v/2, 0, end+extra, b)
            if ch == 'Պ':
                c = (a+end)/2
                stem = self.val(32, 94, 165)
                self.box(c-stem/2, 210, c+stem/2, z-b*.52)

        # Gim. The projection beyond the tall stem is independent of
        # the depth of the counter.
        a = edge
        r = w-l-20
        y, p = self.val(224, 236, 248), 477
        m = (a+r)/2
        self.letter('Գ', r+flag+edge)
        self.draw((r, 0), (r, p), (r, 648, r-.35*(r-m), z, m, z),
                  (a+.34*(m-a), z, a, 642, a, p),
                  (a, 310, a+.35*(m-a), y, m, y), (r-v, y), (r-v, 0))
        self.draw((r-v, y+b), (r-v, p),
                  (r-v, p+.64*(z-b-p), m+.62*(r-v-m), z-b, m, z-b),
                  (m-.65*(m-a-v), z-b, a+v, p+.6*(z-b-p), a+v, p),
                  (a+v, p-.61*(p-y-b), m-.65*(m-a-v), y+b, m, y+b), hole=True)
        self.box(r-.62*v, y, r+flag, y+b)

        # The three open horizontal profiles.
        self.letter('Ե', w)
        r = w-l
        self.turn(l, r, -o, h, 254, depth=258)
        self.box(l+v/2, 416, r+24, 416+b)

        self.letter('Է', r+edge-64)
        self.box(s, 0, s+v, h)
        self.box(s+v/2, 420, r-64, 420+b)
        self.downturn(s+v/2, r-86, 0, -152)

        self.letter('Ւ', self.val(488, 522, 560))
        self.box(s, 0, s+v, h)
        self.box(s+v/2, 418, self.g.width-edge, 418+b)

        self.letter('Ի', w)
        self.arch(s, r, 318, 140, top=xh+o, stem_top=h)

        # Xeh with its short joining arm and full, open bottom.
        gap = self.val(184, 168, 158)
        a = s+v+gap
        end = a+self.val(505, 534, 570)
        self.letter('Խ', end+l)
        self.box(s, 0, s+v, h)
        self.box(s+v/2, xh-b, a+v/2, xh)
        self.turn(a, end, -o, xh, xh, depth=264)

        # Ken descends on the right. Vew carries the stem to the cap
        # line, reverses the terminal heights and adds a low foot.
        for ch in 'ԿՎ':
            self.letter(ch, w if ch == 'Կ' else r+flag+edge)
            self.cup(l, r, h if ch == 'Կ' else xh, xh if ch == 'Կ' else h, floor=111)
            if ch == 'Վ':
                self.box(r-v/2, 0, r+flag, b)

        # Piwr. Keep both counters optically even beside the heavy stem.
        w = self.val(884, 908, 960)
        self.letter('Փ', w)
        inset = self.val(62, 72, 80)
        self.oval(edge, w-edge, inset, h-inset)
        self.box((w-v)/2, -o, (w+v)/2, h+o)

    def capital_curves(self):
        h, o, v, b = self.h, self.over, self.v, self.val(30, 83, 138)
        l, z = self.round, h+o
        w = self.val(718, 742, 784)
        m, r = w/2, w-l
        # Ho with a hooked head and the flat cut of Latin V.
        self.letter('Հ', w)
        y = self.val(462, 450, 426)
        self.draw((l, y), (l, y+b), (r-200, y+b),
                  (r-v-28, y+b, r-v, y+b+42, r-v, h+o),
                  (r, h+o), (r, y+46, r-48, y, r-206, y),
                  (l+1.35*v, y), (r-26, 0), (r-26-1.24*v, 0))

        # Sha and cha face opposite ways. Both diagonals are clipped
        # vertically, like the short slash across ayb.
        self.letter('Շ', w)
        self.draw((r, 494), (l+36, h-b+o), (l+36, h+o), (r, 494+b))
        self.draw((m+67, 584+b*.65), (l+114, 526+b*.37, l, 442, l, 266),
                  (l, 87, l+.31*(m-l), -o, m, -o),
                  (r-.34*(r-m), -o, r, 83, r, 262),
                  (r-v, 262), (r-v, 262-.62*(262+o-b), m+.65*(r-v-m), b-o, m, b-o),
                  (m-.63*(m-l-v), b-o, l+v, 266-.63*(266+o-b), l+v, 266),
                  (l+v, 414, m-72+.24*v, 502-.6*b, m+76+.26*v, 572-.47*b))
        self.letter('Չ', w)
        self.draw((l, 207), (r-32, -o), (r-32, b-o), (l, 207+b))
        self.draw((l+20, 469), (l+20, 634, l+.37*(m-l), z, m, z),
                  (r-.34*(r-m), z, r, 646, r, 473),
                  (r, 320, r-89, 221, m-58, 126),
                  (m-86, 126+b), (r-v-89, 221+.82*b, r-v, 320+.3*b, r-v, 473),
                  (r-v, 473+.62*(z-b-473), m+.65*(r-v-m), z-b, m, z-b),
                  (m-.65*(m-l-v-20), z-b, l+20+v, 469+.62*(z-b-469), l+20+v, 469))

        # Za: the lower stroke runs directly out of the large loop.
        self.letter('Զ', w)
        y = self.val(246, 252, 291)
        self.oval(l, r-12, y, z, bar=b)
        self.draw((l, 0), (r, 0), (r, b), (m, b),
                  (r-80, 148, r-12, 319, r-12, 487),
                  (r-12-v, 487), (r-12-v, 248+b*.53, m-40, b, l+v, b), (l+v, 188), (l, 188))

        # The closed top loop of Ց drops onto an open three-quarter bowl.
        self.letter('Ց', w)
        y, p = self.val(349, 344, 330), 201
        self.oval(l+48, r-30, y, z, stem=.92*v, bar=b)
        self.draw((l, y), (m, y), (m+.62*(r-v-m), y, r-v, p+.62*(y-p), r-v, p),
                  (r-v, p-.64*(p-b+o), m+.64*(r-v-m), b-o, m, b-o),
                  (m-.64*(m-l-v), b-o, l+v, p-.66*(p-b+o), l+v, p),
                  (l, p), (l, 64, l+.32*(m-l), -o, m, -o),
                  (r-.32*(r-m), -o, r, 54, r, p),
                  (r, 348, r-.34*(r-m), y+b, m, y+b), (l, y+b))

        # Two long crossing strokes connect to the flat base of Ճ.
        self.letter('Ճ', w)
        self.draw((r, h-24), (m+30, z+96, l, 472, l, 225),
                  (l, 68, l+84, 0, m, 0), (r, 0), (r, 76),
                  (r, 431, m+44, 545, l-2, z), (l-2, z-1.14*b),
                  (m+22, 456, r-v, 368, r-v, b), (m, b),
                  (l+v+.36*(m-l-v), b, l+v, b+.34*(225-b), l+v, 225),
                  (l+v, 472-.4*v, m+30+.45*v, z+96-1.12*b, r, h-24-b))

        # The ascending arc and diagonal return of ja.
        self.letter('Ձ', w+16)
        a = self.val(31, 92, 160)
        self.draw((l+30, 457), (l+30, 633, m-162, z, m, z),
                  (r-74, z, r, 604, r, 404), (r, 171, m+60, -o, m-86, -o),
                  (l+58, -o, l, 61, l, 160),
                  (l, 285, l+90, 351, m-77, 351),
                  (m+52, 351, m+144, 254, r+32, 0),
                  (r+32-1.34*a, 0), (m+144-.65*a, 254-.56*b, m+52-.2*a, 351-b, m-77, 351-b),
                  (l+a+30, 351-b, l+a, 219, l+a, 160),
                  (l+a, 104, l+a+32, b-o, m-86, b-o),
                  (m+45, b-o, r-a, 228, r-a, 404),
                  (r-a, 404+.64*(z-b-404), m+.61*(r-a-m), z-b, m, z-b),
                  (m-.63*(m-l-a-30), z-b, l+30+a, 457+.62*(z-b-457), l+30+a, 457))

        # Jheh returns through a short half-bowl to the low joining bar.
        self.letter('Ջ', w)
        x = m-self.val(64, 74, 86)
        y = self.val(70, 112, 157)
        self.draw((l, 0), (r+6, 0), (r+6, b), (x+v+34, b),
                  (r-64, 200, r, 314, r, 469),
                  (r, 642, m+192, z, m, z), (l+111, z, l, 636, l, 441),
                  (l, 343), (l+165, 343, x, 295, x, y),
                  (x-48, b, l+v+17, b, l+v, b), (l+v, 193), (l, 193))
        self.draw((x+v, y+22), (x+v, 316, l+v+131, 343+b, l+v, 343+b),
                  (l+v, 454), (l+v, 454+.61*(z-b-454), m-.63*(m-l-v), z-b, m, z-b),
                  (m+.65*(r-m-v), z-b, r-v, 469+.64*(z-b-469), r-v, 469),
                  (r-v, 306, x+v+98, y+82, x+v, y+22), hole=True)

    def ligatures(self):
        # Leave ordinary text unligated. The five encoded forms also
        # serve as discretionary substitutions for decomposed spellings.
        rules = []
        l = self.val(94, 80, 54)
        r = self.font['u'].width - self.val(110, 94, 68)
        v, b, cap = self.v, self.bar, self.font.info.capHeight
        for ch, first, second in (('ﬓ', 'մ', 'ն'), ('ﬔ', 'մ', 'ե'), ('ﬕ', 'մ', 'ի'),
                                  ('ﬖ', 'վ', 'ն'), ('ﬗ', 'մ', 'խ')):
            a = l if second in 'նե' else self.side
            x = r + self.val(164, 164, 172) - a
            self.letter(ch, x+self.font[_name(second)].width)
            self.copy(_name(second), x=x)
            self.cup(l, r, self.h, 588, -200 if first == 'վ' else 0)
            if first == 'վ':
                self.box(r-v/2, -200, r+165, -200+b)
            self.hook(r-v, cap + (self.over if second == 'ն' else 0), x+a+.5*v)
            rules.append(f"sub {_name(first)} {_name(second)} by {_name(ch)};")
        self.font.features.text += "\nfeature dlig {\n" + "\n".join(rules) + "\n} dlig;\n"

        # Raised eh, ini and yi for dialect transcriptions.
        for ch, source in [('՘', 'է'), ('֋', 'ի'), ('֌', 'յ')]:
            scale = .59
            self.letter(ch, self.font[_name(source)].width*scale+46)
            self.copy(_name(source), x=23, y=cap-scale*(self.h if source == 'յ' else cap),
                      sx=scale, sy=scale)

    def spacing(self):
        # Stress, question and exclamation marks sit above the right
        # edge of the vowel. The Armenian comma keeps its own space.
        for ch, values in [('՛', (150, 184, 240)), ('՜', (200, 228, 260)),
                           ('՞', (230, 258, 294)), ('՟', (235, 266, 302))]:
            # ﬔ ends in ե and ﬕ ends in ի. Both can be typed directly
            # or substituted by dlig before the kern lookup runs.
            for vowel in 'աեէըիոօւﬔﬕ':
                self.font.kerning[_name(vowel), _name(ch)] = -self.val(*values)
        for first, second, values in [
                ('Հ', 'աեսմն', (-38, -34, -16)),
                ('Լ', 'ՈՒՄՍ', (-32, -26, -12)),
                ('ՐԴՂ', 'օզգ', (-30, -22, -12)),
                ('ԲԸՎ', 'յ', (14, 24, 30)),
                ('վզղլ', 'յ', (16, 28, 44))]:
            for left in first:
                for right in second:
                    self.font.kerning[_name(left), _name(right)] = self.val(*values)


def extend(masters, italic):
    from .armenian_signs import signs

    for weight, font in masters.items():
        before = set(font.keys())
        lower = _Armenian(font, weight, italic, False)
        lower.lower_stems()
        lower.lower_curves()
        lower.loops()
        upper = _Armenian(font, weight, italic, True)
        upper.capitals()
        upper.loops()
        upper.capital_curves()
        signs(font, weight, italic)
        lower.ligatures()
        lower.spacing()
        font.glyphOrder = font.glyphOrder + sorted(set(font.keys()) - before)
        font.features.text = font.features.text.replace(
            "languagesystem DFLT dflt;", "languagesystem DFLT dflt;\nlanguagesystem armn dflt;", 1)
