"""Optical corrections for the small details in the Mongolian masters."""


def _size(contour):
    xs = [p.x for p in contour]
    ys = [p.y for p in contour]
    return len(contour), max(xs) - min(xs), max(ys) - min(ys)


def _tooth(contour, delta):
    # The tapered long-vowel stroke and the fork on AI meet the spine at
    # a very narrow waist. Let the waist retain 26 units of ink in Thin.
    for i, p in enumerate(contour):
        if p.y != 444:
            continue
        j = (i + 1) % len(contour)
        if contour[j].y in (632, 667):
            delta[i] = complex(-8 if contour[j].y == 632 else -15, delta[i].imag)
        elif contour[i - 1].y in (632, 667):
            delta[i] = complex(8 if contour[i - 1].y == 632 else 15, delta[i].imag)


def _flatten_join(contour, delta, i, length):
    # The first stem meets a bowl or hook through a very short flat.
    # Keep it horizontal and carry both adjacent control points with it.
    left, right = contour[i:i + 2]
    dx = length - (right.x - left.x + (delta[i + 1] - delta[i]).real)
    dy = (delta[i] - delta[i + 1]).imag + left.y - right.y
    for j in (i - 1, i):
        delta[j] -= dx / 2
    for j in (i + 1, i + 2):
        delta[j] += dx / 2 + dy * 1j


def adjust(glyph, index, offsets):
    """Correct unscaled point offsets before width fitting and italic shear."""
    name = glyph.name
    if name in ("_BM.init", "_BM.medi"):
        # A one-by-two-unit triangle in the source otherwise grows into
        # an isolated fleck or a pinhole at the top of the bowl.
        del glyph.contours[0]
        del offsets[0]
    elif name == "_KOI.medi":
        # This exit ends exactly at the advance. Give it the same overhang
        # as the other exits so _draw fits it to the next rounded entry.
        for j in (5, 6):
            glyph.contours[0][j].x += 30
    elif name in ("_L.medi", "_LL.medi"):
        # Ease back the tip of the incoming hook, carrying its handles.
        # Repeated LA otherwise forms a second join above the spine.
        start = 11 if name == "_L.medi" else 34
        for j, factor in enumerate((.36, .76, 1, 1, .76, .36), start=start):
            offsets[0][j] += round((19, 58, 97)[index] * factor)
    elif name == "_ML.medi":
        # Carry the outgoing tip back into the MA–LA ligature. A second
        # LA can then retain its hook, including after the triple cluster.
        for j, dx in enumerate((6, 15, 21, 21), start=10):
            offsets[0][j] -= dx

    for i, (contour, delta) in enumerate(zip(glyph, offsets)):
        size = _size(contour)
        if size == (8, 182, 185):
            # These oblique dots distinguish letters. They need less weight
            # gain than a stem, especially in pairs inside a hooked final.
            shift = 0
            if name in ("_Gx.init", "_Gx.medi"):
                # Keep both dots under GA when the next NA or GA also
                # has dots. The narrow diagonal gap matters in italics.
                shift = -70 - 50 * i - 70j
            elif name == "_Nx.medi" and i == 1:
                shift = 55
            elif name == "_Hx.fina.mvs":
                # In ᠠᠷᠭ᠎ᠠ, both dots sit inside the arc of the detached
                # vowel. Move them towards GA as the arc gains weight.
                # Leave the lower dot a little more room in the pair.
                shift = ((0, -30 - 31j, -76 - 65j) if i == 0 else
                         (0, -24 - 18j, -70 - 44j))[index]
            elif index == 2:
                if name == "_Gx.fina":
                    shift = -32 - 42j
                elif name in ("_Hy.init", "_Tx.init", "_Ts.init"):
                    shift = 14 + 36j
                elif name in ("_ZtUh.fina", "_LcUh.fina"):
                    shift = -14 + 12j
                elif min(p.y for p in contour) > 750:
                    shift = 22j
                elif max(p.y for p in contour) < 0:
                    shift = -14j
            if name == "_Hx.init":
                # Move the two dots together, away from the first tooth.
                shift -= (0, 31, 50)[index] * 1j
            elif name == "_N.init":
                shift -= (0, 8, 36)[index] * 1j
            elif name == "_AGNx.medi":
                # The compound form carries the same pair further out.
                # Keep the vertical corrections above on its lower dot.
                shift -= 90 if i == 1 else 135
            factor = (.55, .5, .2)[index]
            delta[:] = [d * factor + shift for d in delta]
        elif i == 1 and name.startswith(("_C.", "_Jb.")):
            # The small loops of TSA and Todo CHA close up well before
            # the main bowls. Let the extra weight grow outwards here.
            if index > 0:
                delta[:] = [0j] * len(delta)
        elif size in ((12, 238, 238), (12, 137, 137), (12, 239, 238), (12, 136, 137)):
            # Scale both contours of a ring together so the hole remains
            # round and paired rings remain distinct at the heavy end.
            shift = 0
            if index == 2 and name in ("_Hy.init", "_Tx.init", "_Ts.init", "_Zt.init",
                                       "_Zt.medi", "_Lc.medi"):
                shift = 18
            factor = (.58, .7, .37)[index]
            delta[:] = [d * factor + shift for d in delta]
        elif name == "_Op.fina" and len(contour) == 23:
            _flatten_join(contour, delta, 4, 10)
        elif index == 0 and name == "_AULv.isol" and len(contour) == 54:
            for j in (16, 17):
                delta[j] += 13
            for j in (20, 21):
                delta[j] -= 13
        elif index == 0 and ("Lv" in name or name.startswith("_Ai.")):
            _tooth(contour, delta)
        elif index == 2:
            if name == "_Dt.init" and len(contour) == 23:
                _flatten_join(contour, delta, 4, 14)
            elif name in ("_Db.medi", "_Dt.medi", "_Dw.medi") and len(contour) == 26:
                # The short curve between the leg and the bowl doubles
                # back if its terminal stays at the bowl's original axis.
                for j in (6, 7):
                    delta[j] += 31
            elif name.startswith(("_GL.", "_K2L.", "_KL.", "_L.init", "_Lc.init",
                                  "_BL.", "_FL.", "_PL.")):
                for j, p in enumerate(contour[:-1]):
                    q = contour[j + 1]
                    if p.y in (752, 834) and q.y == p.y and q.x == p.x + 28:
                        _flatten_join(contour, delta, j, 15)
            elif name.startswith("_Ds."):
                # Two tight curls below the spine need shorter offsets.
                # Give the upper aperture extra clearance from the spine.
                for j, p in enumerate(contour):
                    if p.y < 340:
                        delta[j] *= .45
                        if p.y > 160:
                            delta[j] -= 18j
            elif name == "_M3.fina":
                for j in (15, 16, 17, 18):
                    delta[j] -= 42
            elif name in ("u11662", "u11663"):
                # The birga's nested scrolls must remain separate.
                delta[:] = [d * .45 for d in delta]
            elif name in ("u2049", "u2049.vert"):
                x = -16 if i < 2 else 16
                delta[:] = [d + x for d in delta]
