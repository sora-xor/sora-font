/* Sora KR print support. Generated from the two variable faces, SIL OFL 1.1.
 * Chromium writes a complete Unicode sequence for an unencoded ligature.
 * For several separate contextual glyphs it can write nulls instead.
 * Build temporary fonts locally and restore the screen layout after print.
 */
(() => {
  "use strict";
  const [rules, upright, italic] = /* SORA_KR_PRINT_DATA */ [];
  const family = document.documentElement.dataset.sample === "ko" ? "Sora" : "Sora KR";
  const batch = 2000;
  const pattern = /(?:[\u1100-\u115f\ua960-\ua97c]+[\u1160-\u11a7\ud7b0-\ud7c6]+[\u11a8-\u11ff\ud7cb-\ud7fb]*[〮〯]?|[가-힣](?:[\u11a8-\u11ff\ud7cb-\ud7fb]+[〮〯]?|[〮〯]))/gu;
  const jamo = /^([\u1100-\u115f\ua960-\ua97c]+)([\u1160-\u11a7\ud7b0-\ud7c6]+)([\u11a8-\u11ff\ud7cb-\ud7fb]*)$/u;

  // HarfBuzz composes modern blocks and decomposes a modern LV before
  // an archaic final. Keep the actual input jamo for pre-ccmp rules.
  function recipe(text, afterGap = false) {
    const tone = "〮〯".indexOf(text.slice(-1));
    const stem = tone < 0 ? text : text.slice(0, -1);
    const normalized = stem.normalize("NFC");
    const modern = normalized.length === 1 && rules.modern[normalized.charCodeAt(0) - 0xac00];
    const offset = tone < 0 ? 0 : 250;
    const parts = [];
    let input;
    if (modern) {
      if (tone < 0 && !afterGap) return;
      input = [modern];
      parts.push([modern, offset]);
    } else {
      const raw = stem.normalize("NFD");
      const match = raw.match(jamo);
      if (!match || raw.length > 9) return;
      const [lead, vowel, tail] = match.slice(1).map(s => rules.joins[s] || s);
      if (lead.length !== 1 || vowel.length !== 1 || tail.length > 1) return;
      const closed = tail ? 1 : 0;
      const slots = rules.classes[vowel];
      input = Array.from(raw, ch => rules.codes[ch]);
      parts.push([rules.initial[slots[closed]][lead], offset],
                 [rules.medial[closed][vowel], offset + 1000]);
      if (closed) parts.push([rules.final[slots[2]][tail], offset + 1000]);
    }
    if (tone >= 0) {
      input.push(rules.tones[tone]);
      parts.push([rules.tones[tone], 1250]);
    }
    if (parts.some(([gid]) => !gid) || input.some(gid => !gid)) return;
    return {input, parts, width: offset + 1000};
  }

  const view = bytes => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const align = n => (n + 3) & ~3;
  function grow(bytes, size) {
    const result = new Uint8Array(size);
    result.set(bytes);
    return result;
  }

  // GSUB LigatureSubst format 1. Try a final or a tone before an open
  // syllable sharing the same prefix. Extension offsets are 32-bit, but
  // offsets inside each subtable must fit in 16 bits.
  function ligatures(rows) {
    const families = new Map();
    for (const row of rows) {
      const first = row.input[0];
      if (!families.has(first)) families.set(first, []);
      families.get(first).push(row);
    }
    const ids = [...families.keys()].sort((a, b) => a - b);
    const words = [1, 6 + ids.length * 2, ids.length, ...ids, 1, ids.length, ...ids];
    ids.forEach((key, i) => {
      words[3 + i] = words.length * 2;
      const group = families.get(key);
      const start = words.length;
      words.push(group.length, ...group.map(() => 0));
      group.forEach(({input, gid}, j) => {
        words[start + 1 + j] = (words.length - start) * 2;
        words.push(gid, input.length, ...input.slice(1));
      });
    });
    const out = new Uint8Array(words.length * 2);
    const data = view(out);
    words.forEach((word, i) => data.setUint16(i * 2, word));
    return out;
  }

  function substitutions(base, rows) {
    const pages = [];
    let length = base.length;
    for (let i = 0; i < rows.length; i += batch) {
      const page = ligatures(rows.slice(i, i + batch));
      pages.push(page);
      length += page.length;
    }
    const out = grow(base, length);
    let pos = base.length;
    pages.forEach((page, i) => {
      const ext = rules.extensions[i];
      view(out).setUint32(ext + 4, pos - ext);
      out.set(page, pos);
      pos += page.length;
    });
    return out;
  }

  const decode = text => Uint8Array.from(atob(text), c => c.charCodeAt(0));

  function spaceWidth(weight) {
    return Math.round(rules.spaceWidth + Math.abs(weight - 400) /
      (weight < 400 ? 300 : 400) * rules.space[weight < 400 ? 1 : 2]);
  }

  // Use a static instance so Chromium embeds CID TrueType. PDFKit can split
  // a line between Type 3 glyphs even with an explicit space in the PDF.
  function instance(t, face, weight, loca, hmtx, count) {
    const master = weight < 400 ? 1 : 2;
    const scalar = Math.abs(weight - 400) / (master === 1 ? 300 : 400);
    const deltas = view(decode(face[master])), glyf = view(t.glyf);
    let cursor = 0;
    function delta() {
      const value = deltas.getInt8(cursor++);
      if (value !== -128) return value;
      cursor += 2;
      return deltas.getInt16(cursor - 2);
    }
    function bounds(id, start, low, high) {
      hmtx.setInt16(4 * id + 2, low[0]);
      glyf.setInt16(start + 2, low[0]);
      glyf.setInt16(start + 4, low[1]);
      glyf.setInt16(start + 6, high[0]);
      glyf.setInt16(start + 8, high[1]);
    }
    const composites = [];
    for (let id = 0; id < count; id++) {
      const start = loca.getUint32(id * 4);
      if (start === loca.getUint32(id * 4 + 4)) continue;
      const contours = glyf.getInt16(start);
      if (contours < 0) {
        composites.push(id);
        continue;
      }
      // print_masters writes one flag and two signed words per point.
      const points = glyf.getUint16(start + 8 + 2 * contours) + 1;
      let pos = start + 12 + 2 * contours + points;
      const low = [Infinity, Infinity], high = [-Infinity, -Infinity];
      for (let dim = 0; dim < 2; dim++) {
        let base = 0, previous = 0;
        for (let j = 0; j < points; j++, pos += 2) {
          base += glyf.getInt16(pos);
          const point = Math.round(base + scalar * delta());
          glyf.setInt16(pos, point - previous);
          previous = point;
          low[dim] = Math.min(low[dim], point);
          high[dim] = Math.max(high[dim], point);
        }
      }
      bounds(id, start, low, high);
    }
    if (cursor !== deltas.byteLength) throw Error("Invalid Sora KR weight data");
    // Recompute the precomposed syllables after their components.
    for (const id of composites) {
      const start = loca.getUint32(id * 4);
      const low = [Infinity, Infinity], high = [-Infinity, -Infinity];
      let pos = start + 10, flags;
      do {
        flags = glyf.getUint16(pos);
        const at = loca.getUint32(4 * glyf.getUint16(pos + 2));
        for (let dim = 0; dim < 2; dim++) {
          low[dim] = Math.min(low[dim], glyf.getInt16(at + 2 + dim * 2));
          high[dim] = Math.max(high[dim], glyf.getInt16(at + 6 + dim * 2));
        }
        pos += flags & 1 ? 8 : 6;
      } while (flags & 32);
      bounds(id, start, low, high);
    }
    const space = rules.space[0] * 4;
    hmtx.setUint16(space, spaceWidth(weight));
    view(t["OS/2"]).setUint16(4, Math.round(weight));
  }

  // Attach block glyphs to the components at the requested print weight.
  function append(t, rows, face, weight) {
    const maxp = view(t.maxp), hhea = view(t.hhea);
    const first = maxp.getUint16(4), count = first + rows.length;
    if (count > 65535) throw Error("Too many different glyphs. Split the passage into two documents.");
    const locations = grow(t.loca, 4 * (count + 1)), loca = view(locations);
    if (!view(t.head).getInt16(50)) {
      const offsets = view(t.loca);
      for (let i = 0; i <= first; i++) loca.setUint32(i * 4, 2 * offsets.getUint16(i * 2));
      view(t.head).setInt16(50, 1);
    }
    const oldMetrics = view(t.hmtx), n = hhea.getUint16(34);
    const metrics = grow(t.hmtx, count * 4), hmtx = view(metrics);
    for (let i = n; i < first; i++) {
      hmtx.setUint16(4 * i, oldMetrics.getUint16((n - 1) * 4));
      hmtx.setInt16(4 * i + 2, oldMetrics.getInt16(2 * (n + i)));
    }
    if (face) instance(t, face, weight, loca, hmtx, first);
    let pos = loca.getUint32(first * 4);
    const drawings = grow(t.glyf, t.glyf.length + rows.reduce((n, row) =>
      n + (row.spacer ? 24 : 12 + 8 * row.parts.length), 0));
    const glyf = view(drawings);
    let maxParts = 0;
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i], gid = row.gid = first + i;
      let left = Infinity, low = Infinity, right = -Infinity, high = -Infinity;
      const components = row.parts.filter(([id]) => loca.getUint32(id * 4) !== loca.getUint32(id * 4 + 4));
      if (row.spacer) {
        // Give a selectable space bounds without painting any ink. A single
        // two-point contour has zero area. PDFium skips empty text objects
        // and can otherwise mistake short indented rows for vertical text.
        const words = [1, 0, 100, row.width, 440, 1, 0, 0x0101, 0, row.width, 100, 340];
        words.forEach((word, i) => glyf.setInt16(pos + 2 * i, word));
        pos += 24;
      } else if (components.length) {
        glyf.setInt16(pos, -1);
        maxParts = Math.max(maxParts, components.length);
        components.forEach(([id, dx, dy = 0], index) => {
          const at = loca.getUint32(id * 4);
          left = Math.min(left, glyf.getInt16(at + 2) + dx);
          low = Math.min(low, glyf.getInt16(at + 4) + dy);
          right = Math.max(right, glyf.getInt16(at + 6) + dx);
          high = Math.max(high, glyf.getInt16(at + 8) + dy);
          const arg = pos + 10 + index * 8;
          glyf.setUint16(arg, index + 1 < components.length ? 0x23 : 3);
          glyf.setUint16(arg + 2, id);
          glyf.setInt16(arg + 4, dx);
          glyf.setInt16(arg + 6, dy);
        });
        [left, low, right, high].forEach((v, i) => glyf.setInt16(pos + 2 + 2 * i, v));
        pos += align(10 + 8 * components.length);
      }
      hmtx.setUint16(gid * 4, row.width);
      hmtx.setInt16(gid * 4 + 2, components.length ? left : 0);
      loca.setUint32((gid + 1) * 4, pos);
    }
    t.glyf = drawings.subarray(0, pos);
    t.loca = locations;
    t.hmtx = metrics;
    maxp.setUint16(4, count);
    hhea.setUint16(34, count);
    if (face) {
      t.GSUB = substitutions(t.GSUB, rows);
    } else {
      // A download uses a pre-shaped static subset. Its original components
      // can themselves be composites (for example, modern syllables).
      maxp.setUint16(28, Math.max(maxp.getUint16(28), maxParts));
      maxp.setUint16(30, maxp.getUint16(30) + 1);
      for (const i of [6, 8]) {
        const largest = Math.max(maxp.getUint16(i), maxp.getUint16(i + 4));
        maxp.setUint16(i + 4, Math.min(65535, largest * maxParts));
      }
    }
    for (const row of rows) if (row.width > hhea.getUint16(10)) hhea.setUint16(10, row.width);
  }

  function fontBytes(face, rows, weight, bytes = decode(face[0]), layout) {
    const original = view(bytes), t = {};
    const size = 12 + original.getUint16(4) * 16;
    for (let i = 12; i < size; i += 16) {
      const start = original.getUint32(i + 8);
      t[String.fromCharCode(...bytes.subarray(i, i + 4))] =
        bytes.subarray(start, start + original.getUint32(i + 12));
    }
    append(t, rows, face, weight);
    if (layout) layout(t);
    view(t.head).setUint32(8, 0);
    const out = new Uint8Array(Object.values(t).reduce((n, a) => n + align(a.length), size));
    out.set(bytes.subarray(0, size));
    const data = view(out);
    function checksum(start, stop) {
      let sum = 0;
      for (let i = start; i < stop; i += 4) sum = (sum + data.getUint32(i)) >>> 0;
      return sum;
    }
    let pos = size, head;
    Object.entries(t).forEach(([tag, body], index) => {
      const record = 12 + 16 * index;
      if (tag === "head") head = pos;
      out.set(body, pos);
      data.setUint32(record + 4, checksum(pos, pos + body.length));
      data.setUint32(record + 8, pos);
      data.setUint32(record + 12, body.length);
      pos += align(body.length);
    });
    data.setUint32(head + 8, 0xB1B0AFBA - checksum(0, out.length));
    return out;
  }

  // The shaper normalizes both 가ퟋ and 가ퟋ to the same glyph sequence.
  // If both spellings occur in one document, the PDF needs two font
  // resources. Isolate just the conflicting spelling for the print job.
  const active = [], restore = [];
  const primary = "Sora KR Print";
  const alternate = "Sora KR Alternate Print";
  function separate(node, conflicts) {
    const items = [];
    let start = 0;
    for (const match of node.data.matchAll(pattern)) {
      if (!conflicts.has(match[0])) continue;
      const span = document.createElement("span");
      span.style.fontFamily = alternate;
      // Chromium can drop a leading space when resuming the main face.
      // Keep that space in the preceding run so it has a PDF mapping.
      const end = match.index + match[0].length;
      span.textContent = match[0] + (node.data[end] === " " ? " " : "");
      items.push(document.createTextNode(node.data.slice(start, match.index)), span);
      start = match.index + span.textContent.length;
    }
    if (!start) return;
    items.push(document.createTextNode(node.data.slice(start)));
    node.replaceWith(...items);
    restore.push(() => {
      if (items[0].isConnected) items[0].replaceWith(node);
      for (const item of items.slice(1)) item.remove();
    });
  }

  function reset() {
    for (const face of active) document.fonts.delete(face);
    active.length = 0;
    for (const undo of restore.splice(0)) undo();
  }

  // PDFKit infers a newline from every change of baseline. Keep each source
  // line together, using a wider sheet for digital PDFs or fitting it to A4.
  // Only dedicated text sheets opt in, so ordinary sites keep their layout.
  function fitLines(tallest = 1, preview) {
    const sheet = document.querySelector("[data-sora-kr-lines]");
    if (!sheet || !sheet.textContent) return;
    const computed = getComputedStyle(sheet);
    const size = parseFloat(computed.fontSize);
    const leading = parseFloat(computed.lineHeight) || size * 1.8;
    // Measure the actual print fonts, including any alternate spellings.
    const probe = sheet.cloneNode(true);
    Object.assign(probe.style, {
      display: "block", position: "fixed", visibility: "hidden",
      width: "max-content", maxWidth: "none", whiteSpace: "pre",
      border: "none", padding: "0", margin: "0"
    });
    sheet.after(probe);
    const width = Math.ceil(probe.getBoundingClientRect().width + size * 0.25 + 2);
    probe.remove();
    const mm = 96 / 25.4;
    const fit = sheet.dataset.soraKrLines === "a4";
    const paper = fit ? 210 * mm : Math.max(210 * mm, Math.min(19200, width + 40 * mm));
    const height = fit ? 297 * mm : Math.max(297 * mm, Math.min(19200, tallest * leading + 40 * mm + 4));
    const page = "@page {size:" + paper + "px " + height + "px; margin:20mm}";
    const css = preview || document.createElement("style");
    const limit = Math.min(size, (height - 40 * mm - 4) / tallest * size / leading);
    css.textContent = page + `
      @media print {
        [data-sora-kr-lines] {
          white-space: pre !important;
          font-size: min(${limit}px, ${100 * size / width}vw) !important;
        }
      }`;
    if (!preview) {
      document.head.append(css);
      restore.push(() => css.remove());
    }
  }

  // Some Chromium versions paginate before firing the beforeprint event.
  // Set paper and print styles early without changing the on-screen text.
  function planPaper() {
    const sheet = document.querySelector("[data-sora-kr-lines]");
    if (!sheet) return;
    const preview = document.createElement("style");
    document.head.append(preview);
    function update() {
      if (media.matches || active.length) return;
      fitLines(groupHeight(groupsFor(sheet.textContent)), preview);
    }
    window.addEventListener("input", update);
    window.addEventListener("pageshow", update);
    document.fonts.addEventListener("loadingdone", update);
    update();
  }

  // Chrome drops blank rows and condenses adjacent spaces in selection.
  // Shape whitespace together with a real glyph. Zero-width spaces separate
  // repeated spaces in the PDF and are removed by Chrome when copying.
  let otherWhitespace;
  const whitespace = /^ | $| {2}|^\n|\n$/m;
  const tokens = new RegExp(pattern.source + "|[\"'“‘][a-zA-Z]|[^ ]", "gu");

  // A reader inserts a single line break between baselines. Carry only
  // additional blank rows with the next glyph, including any spaces on
  // those rows. At EOF the last glyph must carry all remaining rows.
  function groupsFor(text) {
    const groups = [];
    let pending = "", gap = 0;
    for (const value of text.split("\n")) {
      if (/^ *$/.test(value)) {
        pending += value + "\n";
        gap++;
        continue;
      }
      // A page boundary and an ordinary baseline change are copied
      // differently after a trailing space. Keep that pair on one page.
      if (!groups.length || (!gap && !groups.at(-1).lines.at(-1).value.endsWith(" ")))
        groups.push({lines: [], height: 0});
      const group = groups.at(-1);
      group.lines.push({value, gap, prefix: pending, suffix: ""});
      group.height += gap + 1;
      pending = "";
      gap = 0;
    }
    if (gap && groups.length) {
      groups.at(-1).height += gap;
      groups.at(-1).lines.at(-1).suffix = "\n" + pending.slice(0, -1);
    }
    return groups;
  }

  function groupHeight(groups) {
    return groups.reduce((height, group) => Math.max(height, group.height), 1);
  }

  function whitespaceLayout(sheet, register) {
    if (!sheet || sheet.children.length || !whitespace.test(sheet.textContent) ||
        !CSS.supports("hyphenate-character", '"x"')) return;
    const groups = groupsFor(sheet.textContent), other = [];
    const style = getComputedStyle(sheet);
    const space = spaceWidth(Number(style.fontWeight));
    const literal = sheet.dataset.soraKrReader === "literal";
    const separateSpaces = value => literal ? value : value.replace(/ (?= )/g, " \u200b");
    const whitespaceIds = value => Array.from(value, ch =>
      ch === "\n" ? rules.lf : ch === "\u200b" ? rules.zwsp : rules.space[0]);
    for (const group of groups) for (const line of group.lines) {
      const {value, prefix, suffix} = line;
      let lastIndex = value.length;
      while (value[lastIndex - 1] === " ") lastIndex--;
      const pieces = line.pieces = [];
      let cursor = 0, previous = 0;
      for (const match of value.matchAll(tokens)) {
        const text = match[0], next = match.index + text.length;
        const first = previous === 0;
        const indent = match.index - previous;
        let leading = first || (!literal && indent > 1) ? indent : 0;
        previous = next;
        const last = next === lastIndex;
        // PDF.js can discard a whole cluster beginning with whitespace.
        // In literal mode put repeated spaces with the preceding letter
        // and give the indentation its own glyph in the editor's font.
        let trailing = last ? value.length - next : 0;
        if (literal && !last && value.startsWith("  ", next)) {
          while (value[next + trailing] === " ") trailing++;
        }
        if (!leading && !(first && prefix) && !(last && suffix) && !trailing) continue;
        let before = first ? separateSpaces(prefix) : "";
        if (literal && first && otherWhitespace && before.length + leading > 1) {
          const text = " ".repeat(leading), label = before + text;
          const item = {text, label, anchor: label, spacers: [], extra: 0, spacer: true, literal};
          pieces.push(item);
          other.push(item);
          cursor = match.index;
          before = "";
          leading = 0;
          if (!trailing && !(last && suffix)) continue;
        }
        // Give each extra space its own glyph. Large indents must not
        // create an oversized ligature or a gap in the reader's text run.
        const extra = literal ? 0 : Math.max(0, leading - 1);
        const left = (extra ? "" : before) + " ".repeat(leading - extra);
        // Chromium strips one space immediately before a generated CRLF.
        // A literal LF in a glyph or the end of the file needs no padding.
        const pad = !literal && trailing && line !== groups.at(-1).lines.at(-1) ? 1 : 0;
        const right = separateSpaces(" ".repeat(trailing + pad) + (last ? suffix : ""));
        const anchor = left + text + right;
        const spacers = [];
        if (extra) spacers.push(before + " \u200b");
        if (extra > 1 && before) spacers.push(" \u200b");
        const label = (extra ? before + " \u200b".repeat(extra) : "") + anchor;
        const from = match.index - leading;
        if (cursor < from) pieces.push({text: value.slice(cursor, from)});
        cursor = next + trailing;
        // A terminal line feed is painted via hyphenate-character. Offset
        // its ink by half an em so the trigger can stay outside the clip,
        // even on a very small fitted sheet. The layout advance is unchanged.
        const shift = literal && last && suffix && !before ? 500 : 0;
        const piece = {label, text: value.slice(from, cursor), literal, shift};
        const row = recipe(text, true);
        if (row) {
          for (const key of spacers)
            register(key, {input: whitespaceIds(key), width: space, parts: [], spacer: true});
          row.input = [...whitespaceIds(left), ...row.input, ...whitespaceIds(right)];
          row.width += (leading - extra + trailing) * space + shift;
          for (const part of row.parts) part[1] += (leading - extra) * space + shift;
          piece.width = row.width + extra * space - shift;
          piece.family = register(anchor, row);
        } else if (otherWhitespace) {
          other.push(Object.assign(piece, {extra, spacers, anchor}));
        }
        pieces.push(piece);
      }
      if (cursor < value.length) pieces.push({text: value.slice(cursor)});
    }
    if (other.length) otherWhitespace(other, style);
    return {groups, tallest: groupHeight(groups)};
  }

  // Chrome shapes a custom hyphenation string literally, including LF.
  // Only the replacement paints. The hidden suffix forces the break.
  function whitespaceBlock(piece) {
    const block = document.createElement("span");
    block.style.cssText = "display:inline-block;vertical-align:top;height:1lh;" +
      "white-space:normal;hyphens:manual;word-break:keep-all;overflow:hidden;" +
      "box-sizing:content-box;padding-inline:.3em;margin-inline:-.3em calc(-.3em - 0.1px)";
    block.style.width = "calc(" + piece.width / 1000 + "em + 0.1px)";
    block.style.fontFamily = piece.family;
    if (piece.literal) {
      // Plain runs need no hyphenation. For a final LF, keep the break
      // trigger outside the clip so Skia doesn't emit a soft hyphen.
      if (!piece.label.includes("\n")) {
        block.style.whiteSpace = "pre";
        block.textContent = piece.label;
        return block;
      }
      if (piece.shift) {
        block.style.paddingLeft = "0";
        block.style.marginLeft = "-.2em";
        block.style.textIndent = "-.3em";
        block.style.width = "calc(" + (piece.width / 1000 + .2) + "em + 0.1px)";
      }
    }
    block.style.hyphenateCharacter = '"' + piece.label.replace(/["\\]/g, "\\$&").replace(/\n/g, "\\a ") + '"';
    const tail = document.createElement("span");
    tail.style.visibility = "hidden";
    tail.textContent = "가".repeat(Math.ceil(piece.width / 1000) + 3);
    block.append("\u00ad", tail);
    return block;
  }

  function printGroups(sheet, groups, conflicts) {
    const original = [...sheet.childNodes];
    const fragment = document.createDocumentFragment();
    const runs = [];
    for (const group of groups) {
      const box = document.createElement("div");
      box.style.cssText = "break-inside:avoid;font:inherit;white-space:pre";
      for (const line of group.lines) {
        if (box.hasChildNodes()) box.append("\n");
        if (line.gap) box.append("\n".repeat(line.gap));
        for (const piece of line.pieces) {
          if (piece.family) box.append(whitespaceBlock(piece));
          else {
            const run = document.createTextNode(piece.text);
            box.append(run);
            runs.push(run);
          }
        }
      }
      fragment.append(box);
    }
    sheet.replaceChildren(fragment);
    restore.push(() => sheet.replaceChildren(...original));
    if (conflicts.size) for (const run of runs) separate(run, conflicts);
  }


  function prepare() {
    reset();
    const blocks = new Map(), styles = new Map();
    const nodes = [], elements = new Map(), conflicts = new Map();
    const sheet = document.querySelector("[data-sora-kr-lines]");
    function register(text, row) {
      const key = row.input.join(",");
      if (!blocks.has(key)) blocks.set(key, {...row, text});
      else if (blocks.get(key).text !== text) conflicts.set(text, row);
      return conflicts.has(text) ? alternate : primary;
    }
    function inspect(node, value, source) {
      const found = value.match(pattern);
      if (!found && !(node === sheet && whitespace.test(value))) return;
      const style = getComputedStyle(node);
      if (!style.fontFamily.split(",").some(name => name.trim().replace(/["']/g, "") === family)) return;
      if (source) nodes.push(source);
      elements.set(node, style.fontFamily);
      const slant = style.fontStyle === "italic" ? "italic" : "normal";
      const weight = Math.max(100, Math.min(800, Number(style.fontWeight)));
      styles.set(slant + weight, [slant, weight]);
      for (const text of found || []) {
        const row = recipe(text);
        if (row) register(text, row);
      }
    }
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!node.parentElement.matches("script,style,template,noscript,textarea")) {
        inspect(node.parentElement, node.data, node);
      }
    }
    for (const node of document.querySelectorAll('input[type="text"],textarea')) inspect(node, node.value);
    const layout = elements.has(sheet) && whitespaceLayout(sheet, register);
    if (!blocks.size && !layout) return fitLines();
    const rows = [...blocks.values()].sort((a, b) => b.input.length - a.input.length);
    if (Math.max(rows.length, conflicts.size + 1) > batch * rules.extensions.length) {
      throw Error("Too many distinct Hangul blocks. Split the document into shorter sections.");
    }
    function attach(name, style, weight, list) {
      const font = new FontFace(name, fontBytes(style === "italic" ? italic : upright, list, weight),
                                {weight: String(weight), style});
      if (font.status === "error") throw Error("Unable to load the Sora KR print face");
      document.fonts.add(font);
      active.push(font);
    }
    for (const [style, weight] of styles.values()) {
      attach(primary, style, weight, rows);
      if (conflicts.size) {
        // Use a distinct glyph order even when the page has just one pair.
        const unused = {input: [0, 0], parts: [], width: 0};
        attach(alternate, style, weight, [unused, ...conflicts.values()]);
      }
    }
    // A single-weight face can mask the variable face of the same family,
    // including its Hanja and Latin ranges. Keep the original fallback list.
    for (const [element, fonts] of elements) {
      const previous = element.getAttribute("style");
      element.style.setProperty("font-family", '"' + primary + '", ' + fonts, "important");
      // Read back the CSSOM change before removal. Chromium otherwise leaves
      // an empty style attribute on elements that originally had none.
      const printed = element.getAttribute("style");
      restore.push(() => {
        if (element.getAttribute("style") !== printed) return;
        if (previous === null) element.removeAttribute("style");
        else element.setAttribute("style", previous);
      });
    }
    if (conflicts.size) for (const node of nodes) {
      if (!layout || node.parentElement !== sheet) separate(node, conflicts);
    }
    fitLines(layout?.tallest);
    if (layout) printGroups(sheet, layout.groups, conflicts);
  }
  window.addEventListener("beforeprint", prepare);
  window.addEventListener("afterprint", reset);
  const media = matchMedia("print");
  media.addEventListener("change", () => {
    if (!media.matches) reset();
    else if (!active.length) prepare();
  });
  if (media.matches && document.body) prepare();
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", planPaper, {once: true});
  } else planPaper();
  /* SORA_KR_DOWNLOAD */
})();
