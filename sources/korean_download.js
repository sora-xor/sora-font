  // Included inside the print helper. Only the editor supplies these local
  // fonts and HarfBuzz modules. Ordinary sites keep the native print path.
  const asset = id => document.getElementById("kr-" + id);
  if (!asset("subset")) return;

  function binary(id) {
    const base64 = asset(id).textContent;
    if (Uint8Array.fromBase64) return Uint8Array.fromBase64(base64);
    const raw = atob(base64), result = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) result[i] = raw.charCodeAt(i);
    return result;
  }

  async function deflate(bytes, expand = false) {
    const codec = expand ? new DecompressionStream("deflate") : new CompressionStream("deflate");
    const stream = new Blob([bytes]).stream().pipeThrough(codec);
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }

  const embedded = document.querySelector('meta[name="kr-embedded"]');
  const fonts = {}, modules = {};
  // beforeprint is synchronous. Prepare both typefaces and compile the
  // existing offline shaper while the editor loads, before printing.
  window.soraKrFontsReady = Promise.all([
    ...["regular", "italic"].map(async style => {
      fonts[style] = await deflate(binary(style), true);
      if (!embedded) return;
      const font = new FontFace("Sora KR", fonts[style],
        {style: style === "italic" ? style : "normal", weight: "100 800"});
      document.fonts.add(await font.load());
    }),
    ...["shape", "subset"].map(async id => {
      modules[id] = await WebAssembly.compile(binary(id));
    })
  ]).then(() => { otherWhitespace = paragraphFont; });

  // Each save gets fresh, short-lived WASM instances. No font data or
  // user text crosses the network, including when opened from file://.
  function harfBuzz(id, bytes) {
    function abort() { throw Error("Unable to shape this passage. Try a shorter selection."); }
    let hb;
    const env = {
      _abort_js: abort, _setitimer_js: () => 0, _emscripten_runtime_keepalive_clear() {},
      emscripten_resize_heap(size) {
        try {
          hb.memory.grow(Math.ceil((size - hb.memory.buffer.byteLength) / 65536));
          return 1;
        } catch { return 0; }
      }
    };
    const instance = new WebAssembly.Instance(modules[id], {env, wasi_snapshot_preview1: {proc_exit: abort}});
    hb = instance.exports;
    (hb._initialize || hb.__wasm_call_ctors)();
    const ptr = hb.malloc(bytes.length);
    if (!ptr) abort();
    new Uint8Array(hb.memory.buffer, ptr, bytes.length).set(bytes);
    const blob = hb.hb_blob_create(ptr, bytes.length, 1, 0, 0);
    return {hb, fontFace: hb.hb_face_create(blob, 0)};
  }

  function subsetFont(text, style, weight) {
    const {hb, fontFace} = harfBuzz("subset", fonts[style]);
    const input = hb.hb_subset_input_create_or_fail();
    if (!input || !hb.hb_subset_input_pin_axis_location(input, fontFace, 0x77676874, weight))
      throw Error("Could not set the Sora KR weight.");
    const unicodes = hb.hb_subset_input_unicode_set(input);
    for (const letter of new Set(text)) hb.hb_set_add(unicodes, letter.codePointAt(0));
    const face = hb.hb_subset_or_fail(fontFace, input);
    if (!face) throw Error("Could not prepare the font. Try a shorter passage.");
    const blob = hb.hb_face_reference_blob(face);
    const ptr = hb.hb_blob_get_data(blob, 0);
    return new Uint8Array(hb.memory.buffer, ptr, hb.hb_blob_get_length(blob)).slice();
  }

  // The Hangul print face omits Latin and Hanja. Subset the other glyphs
  // next to whitespace at the selected weight. The visible text sets the
  // advance, while each label also carries the original blank rows.
  function paragraphFont(lines, style) {
    const italic = style.fontStyle === "italic", weight = Number(style.fontWeight);
    const chars = new Set(lines.map(line => line.text).join(""));
    const bytes = subsetFont(" ᄒᆞᆫ" + [...chars].join(""), italic ? "italic" : "regular", weight);
    const {hb, fontFace} = harfBuzz("shape", bytes);
    const font = hb.hb_font_create(fontFace), out = hb.malloc(4);
    const codes = new Map();
    for (const ch of [" ", ...chars]) {
      const cp = ch.codePointAt(0);
      if (hb.hb_font_get_nominal_glyph(font, cp, out))
        codes.set(cp, new Uint32Array(hb.memory.buffer, out, 1)[0]);
    }
    const lf = {width: 0, parts: []}, zwsp = {width: 0, parts: []};
    const rows = new Map(), family = "Sora KR Paragraph";
    const space = hb.hb_font_get_glyph_h_advance(font, codes.get(32));
    for (const line of lines) {
      const ids = Array.from(line.text.slice(line.extra), ch => codes.get(ch.codePointAt(0)));
      if (ids.some(id => !id)) continue;
      let width = line.shift || 0;
      const parts = ids.map(id => {
        const part = [id, width];
        width += hb.hb_font_get_glyph_h_advance(font, id);
        return part;
      });
      // Give a prefix consisting only of line breaks selectable bounds.
      if (line.spacer && !width) width = 12;
      line.family = family;
      line.width = width + line.extra * space - (line.shift || 0);
      for (const label of line.spacers)
        rows.set(label, {label, width: space, parts: [], spacer: true});
      rows.set(line.anchor, {label: line.anchor, width, parts, spacer: line.spacer});
    }
    if (!rows.size) return;
    const list = [...rows.values()].sort((a, b) => b.label.length - a.label.length);
    const data = fontBytes(null, [lf, zwsp, ...list], weight, bytes, t => {
      // Format 12 cmap, one range per code point, including supplementary Hanja.
      codes.set(10, lf.gid);
      codes.set(0x200b, zwsp.gid);
      const cmap = new Uint8Array(28 + 12 * codes.size), map = view(cmap);
      [1, 0x3000a, 12, 0xc0000, cmap.length - 12, 0, codes.size].forEach((v, i) => map.setUint32(i * 4, v));
      let offset = 28;
      for (const [cp, id] of [...codes].sort(([a], [b]) => a - b)) {
        map.setUint32(offset, cp);
        map.setUint32(offset + 4, cp);
        map.setUint32(offset + 8, id);
        offset += 12;
      }
      t.cmap = cmap;
      // GSUB 1.0, default script, one ccmp feature and a ligature lookup.
      for (const row of list) row.input = Array.from(row.label, ch => codes.get(ch.codePointAt(0)));
      const table = ligatures(list);
      const header = [1, 0, 10, 30, 44, 1, 0x4446, 0x4c54, 8, 4, 0, 0, 0xffff, 1, 0,
        1, 0x6363, 0x6d70, 8, 0, 1, 0, 1, 4, 4, 0, 1, 8];
      t.GSUB = new Uint8Array(header.length * 2 + table.length);
      const gsub = view(t.GSUB);
      header.forEach((word, i) => gsub.setUint16(i * 2, word));
      t.GSUB.set(table, 2 * header.length);
    });
    const face = new FontFace(family, data, {style: style.fontStyle, weight: String(weight)});
    document.fonts.add(face);
    active.push(face);
  }

  function shapeLines(text, bytes, literal) {
    const {hb, fontFace} = harfBuzz("shape", bytes);
    const font = hb.hb_font_create(fontFace), buffer = hb.hb_buffer_create();
    const lang = hb.malloc(2);
    new Uint8Array(hb.memory.buffer, lang, 2).set([107, 111]);
    const korean = hb.hb_language_from_string(lang, 2);
    const glyphs = new Map(), lines = [];
    for (const group of groupsFor(text)) for (const {value: line, gap, prefix, suffix} of group.lines) {
      hb.hb_buffer_reset(buffer);
      const ptr = hb.malloc(2 * line.length);
      if (!ptr) throw Error("This line is too long to shape.");
      const chars = new Uint16Array(hb.memory.buffer, ptr, line.length);
      for (let i = 0; i < line.length; i++) chars[i] = line.charCodeAt(i);
      hb.hb_buffer_add_utf16(buffer, ptr, line.length, 0, line.length);
      hb.free(ptr);
      hb.hb_buffer_set_language(buffer, korean);
      hb.hb_buffer_set_script(buffer, 0x48616e67); // Hang
      hb.hb_buffer_guess_segment_properties(buffer);
      hb.hb_shape(font, buffer, 0, 0);
      const count = hb.hb_buffer_get_length(buffer);
      // HarfBuzz glyph_info and glyph_position each have five 32-bit words.
      const info = new Uint32Array(hb.memory.buffer, hb.hb_buffer_get_glyph_infos(buffer, 0), count * 5);
      const pos = new Int32Array(hb.memory.buffer, hb.hb_buffer_get_glyph_positions(buffer, 0), count * 5);
      const blocks = [];
      let advance = 0;
      for (let i = 0; i < count;) {
        const first = info[i * 5 + 2], parts = [];
        let width = 0;
        do {
          const at = i * 5, gid = info[at];
          if (!gid) throw Error("Sora KR has no glyph for U+" +
            line.codePointAt(first).toString(16).toUpperCase().padStart(4, "0") + ".");
          parts.push([gid, width + pos[at + 2], pos[at + 3]]);
          width += pos[at];
          i++;
        } while (i < count && info[i * 5 + 2] === first);
        // Put repeated spaces with the preceding block. Indentation has
        // its own blank glyph so skipping it never loses a real letter.
        if (literal && i < count && (line[first] === " " || line.startsWith("  ", info[i * 5 + 2]))) {
          while (i < count && line[info[i * 5 + 2]] === " " && info[i * 5 + 2] - first < 200) {
            width += pos[i * 5];
            i++;
          }
        }
        const end = i < count ? info[i * 5 + 2] : line.length;
        // The baseline change already contributes one newline. Encode just
        // the extra ones in the following real glyph. The same glyph can
        // have different Unicode mappings at different paragraph starts.
        const value = (!blocks.length ? prefix : "") + line.slice(first, end) + (i === count ? suffix : "");
        if (value.length > 256) throw Error("Use fewer than 250 successive empty lines.");
        const key = JSON.stringify([value, width, parts]);
        if (!glyphs.has(key)) glyphs.set(key, {value, width, parts, spacer: literal && line[first] === " "});
        blocks.push(glyphs.get(key));
        advance += width;
      }
      lines.push({blocks, advance, gap, end: suffix.split("\n").length - 1});
    }
    if (!glyphs.size) throw Error("Enter some text first.");
    return {lines, rows: [...glyphs.values()]};
  }

  const hex4 = n => n.toString(16).padStart(4, "0").toUpperCase();
  function utf16Hex(text) {
    let hex = "";
    for (let j = 0; j < text.length; j++) hex += hex4(text.charCodeAt(j));
    return hex;
  }

  function unicodeMap(rows) {
    const map = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
      "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
      "/CMapName /SoraKR-UCS def", "/CMapType 2 def",
      "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange"];
    for (let i = 0; i < rows.length; i += 100) {
      const batch = rows.slice(i, i + 100);
      map.push(batch.length + " beginbfchar");
      for (const {value, gid} of batch) {
        map.push("<" + hex4(gid) + "> <" + utf16Hex(value) + ">");
      }
      map.push("endbfchar");
    }
    map.push("endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end");
    return map.join("\n") + "\n";
  }

  function paginate(lines, size, fit) {
    // PDFKit trims newlines at page edges. A paragraph gap and the two
    // occupied lines on either side always travel to the same page.
    let longest = 0, tallest = 0;
    const groups = [];
    for (const line of lines) {
      if (!line.gap || !groups.length) groups.push({rows: 0, lines: []});
      const group = groups.at(-1);
      group.lines.push(line);
      group.rows += 1 + line.gap + line.end;
      tallest = Math.max(tallest, group.rows);
      longest = Math.max(longest, line.advance);
    }
    const margin = 20 * 72 / 25.4, a4 = [210 * 72 / 25.4, 297 * 72 / 25.4];
    const em = longest / 1000 + 0.25;
    size = Math.min(size, ((fit ? a4[0] : 14400) - 2 * margin) / em,
      ((fit ? a4[1] : 14400) - 2 * margin) / (1.8 * tallest));
    const leading = 1.8 * size;
    const width = Math.max(a4[0], em * size + 2 * margin);
    const height = Math.max(a4[1], tallest * leading + 2 * margin);
    const capacity = Math.floor((height - 2 * margin) / leading + 1e-6);
    const pages = [];
    let used = 0;
    for (const group of groups) {
      if (!pages.length || used + group.rows > capacity) {
        pages.push([]);
        used = 0;
      }
      for (const line of group.lines) {
        used += line.gap;
        const y = height - margin - size - used * leading;
        const codes = line.blocks.map(row => hex4(row.gid)).join("");
        pages.at(-1).push("BT /KR " + size.toFixed(6) + " Tf 1 0 0 1 " +
          margin.toFixed(3) + " " + y.toFixed(3) + " Tm <" + codes + "> Tj ET");
        used++;
      }
    }
    return {width, height, pages};
  }

  // User text is hex-encoded in the CMap and optional first-page note.
  async function pdfFile(text, style, weight, size, fit, literal) {
    await window.soraKrFontsReady;
    const bytes = subsetFont(text, style, weight);
    const {rows, lines} = shapeLines(text, bytes, literal);
    const font = fontBytes(null, rows, weight, bytes);
    const {width, height, pages} = paginate(lines, size, fit);
    const objects = [null, null]; // Reserve the catalog and page tree.
    function object(value) {
      return objects.push(value) + " 0 R";
    }
    async function stream(content, options = "") {
      const data = typeof content === "string" ? new TextEncoder().encode(content) : content;
      const zipped = await deflate(data);
      return object(new Blob(["<< /Filter /FlateDecode /Length " + zipped.length + " " + options +
        " >>\nstream\n", zipped, "\nendstream"]));
    }

    const file = await stream(font, "/Length1 " + font.length);
    const cmap = await stream(unicodeMap(rows));
    const italic = style === "italic";
    const name = "/SORKOR+SoraKR-" + weight + (italic ? "Italic" : "");
    const descriptor = object(`<< /Type /FontDescriptor /FontName ${name} /Flags ${italic ? 68 : 4}
      /FontBBox [-1000 -500 2000 1500] /Ascent 970 /Descent -290 /CapHeight 730
      /ItalicAngle ${italic ? -9 : 0} /StemV ${Math.round(35 + weight / 8)} /FontFile2 ${file} >>`);
    const widths = rows.map(row => row.width).join(" ");
    const descendant = object(`<< /Type /Font /Subtype /CIDFontType2 /BaseFont ${name}
      /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >>
      /FontDescriptor ${descriptor} /CIDToGIDMap /Identity /W [${rows[0].gid} [${widths}]] >>`);
    const face = object(`<< /Type /Font /Subtype /Type0 /BaseFont ${name} /Encoding /Identity-H
      /DescendantFonts [${descendant}] /ToUnicode ${cmap} >>`);
    const kids = [];
    for (const page of pages) {
      const contents = await stream(page.join("\n"));
      let annotations = "";
      if (literal && !kids.length) {
        // PDFKit trims page selections even with /ActualText. A standard
        // nonprinting text note exposes the original string independently.
        const y = Math.floor(height) - 36;
        const note = object("<< /Type /Annot /Subtype /Text /Name /Note /F 24 " +
          "/Rect [18 " + y + " 36 " + (y + 18) + "] /C [0.81 0.14 0.22] " +
          "/T (Sora KR) /Subj (Original text) /Contents <FEFF" + utf16Hex(text) + "> >>");
        annotations = " /Annots [" + note + "]";
      }
      kids.push(object("<< /Type /Page /Parent 2 0 R /Contents " + contents + annotations + " >>"));
    }
    objects[0] = "<< /Type /Catalog /Pages 2 0 R /Lang (ko) >>";
    objects[1] = `<< /Type /Pages /Count ${kids.length} /Kids [${kids.join(" ")}]
      /MediaBox [0 0 ${width.toFixed(4)} ${height.toFixed(4)}] /Resources << /Font << /KR ${face} >> >> >>`;

    const parts = ["%PDF-1.7\n%\xE2\xE3\xCF\xD3\n"];
    let offset = new Blob(parts).size;
    const xref = ["xref", "0 " + (objects.length + 1), "0000000000 65535 f "];
    objects.forEach((value, i) => {
      const record = new Blob([String(i + 1) + " 0 obj\n", value, "\nendobj\n"]);
      xref.push(String(offset).padStart(10, "0") + " 00000 n ");
      parts.push(record);
      offset += record.size;
    });
    xref.push("trailer", `<< /Size ${objects.length + 1} /Root 1 0 R >>`, "startxref", String(offset), "%%EOF");
    parts.push(xref.join("\n") + "\n");
    return new Blob(parts, {type: "application/pdf"});
  }

  function installDownload() {
    const el = id => document.getElementById(id);
    const button = el("download"), status = el("status");
    button.addEventListener("click", async () => {
      if (button.disabled) return;
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      status.textContent = "Preparing PDF…";
      try {
        const text = el("passage").value;
        const literal = el("reader").value === "literal";
        const pdf = await pdfFile(text, el("italic").checked ? "italic" : "regular",
          Number(el("weight").value), Number(el("size").value), el("fit").checked, literal);
        const link = document.createElement("a");
        link.href = URL.createObjectURL(pdf);
        link.download = "SoraKR.pdf";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 60000);
        status.textContent = literal ? "PDF ready. Open the note on page one to copy the original text." : "PDF ready.";
      } catch (error) {
        status.textContent = "Could not save the PDF. " + error.message;
      } finally {
        button.removeAttribute("aria-busy");
        button.disabled = !el("passage").value.trim();
      }
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", installDownload, {once: true});
  } else installDownload();
