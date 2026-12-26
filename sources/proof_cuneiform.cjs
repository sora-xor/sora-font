/** Check the packaged specimen offline and print the bilingual reading proof. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium, webkit} = require("playwright");

const [fonts = ".build/cuneiform-release", dist = "dist", output = "output/pdf"] = process.argv.slice(2);
const url = name => pathToFileURL(path.resolve(dist, name)).href;

async function checkGridFonts(page) {
  // A browser can fill an incomplete webfont with a system font. Check the
  // rendered glyphs as well as the code points offered in the menus.
  const client = await page.context().newCDPSession(page);
  try {
    await client.send("DOM.enable");
    await client.send("CSS.enable");
    // CDP only reports direct text children. Shape a copy of the button text
    // with the same font so every sign is inspected, including rows off screen.
    await page.evaluate(() => {
      const probe = document.createElement("span");
      probe.id = "font-probe";
      probe.style.cssText = "position:fixed;inset:0;overflow:hidden;pointer-events:none;opacity:.01";
      document.body.append(probe);
    });
    const {root} = await client.send("DOM.getDocument");
    const {nodeId} = await client.send("DOM.querySelector", {nodeId: root.nodeId, selector: "#font-probe"});
    for (const label of await page.locator("#script option").allTextContents()) {
      await page.locator("#script").selectOption({label});
      await page.evaluate(() => {
        const grid = document.getElementById("characters");
        const probe = document.getElementById("font-probe");
        probe.lang = grid.lang;
        probe.style.font = getComputedStyle(grid.firstElementChild).font;
        probe.textContent = grid.textContent;
        probe.getBoundingClientRect();
        return document.fonts.ready;
      });
      const {fonts: used} = await client.send("CSS.getPlatformFontsForNode", {nodeId});
      assert.ok(used.length && used.every(f => f.isCustomFont && f.familyName === "Sora"),
        "Missing Sora glyphs in " + label + " " + JSON.stringify(used));
      if (await page.locator("#characters.cuneiform").count()) {
        assert.equal(used.reduce((n, f) => n + f.glyphCount, 0),
          await page.locator("#characters button").count(), label);
      }
    }
  } finally {
    await page.evaluate(() => document.getElementById("font-probe")?.remove());
    await client.detach();
  }
}

async function checkTester(page, width, tester, license) {
  await page.setViewportSize({width, height: 900});
  await page.goto(tester);
  await page.evaluate(() => document.fonts.ready);
  await page.addStyleTag({content: "* { scroll-behavior: auto !important; }"});
  assert.equal(await page.locator("#text").inputValue(), "𒀭𒂗𒆠");
  await page.locator("#next").click();
  assert.equal(await page.locator("#text").inputValue(), "𒀝𒅗𒁺");
  if (width === 1280 && page.context().browser().browserType() === chromium) await checkGridFonts(page);
  const sets = [
    ["Sumero-Akkadian", [[0x12000, 0x12399]]],
    ["Numbers & punctuation", [[0x12400, 0x1247F]]],
    ["Early Dynastic", [[0x12480, 0x12543]]],
    ["Archaic numerals", [[0x12550, 0x12686]]],
    ["Ugaritic", [[0x10380, 0x1039D], [0x1039F, 0x1039F]]],
    ["Old Persian", [[0x103A0, 0x103C3], [0x103C8, 0x103D5]]]
  ];
  for (const [label, ranges] of sets) {
    await page.locator("#script").selectOption({label});
    const buttons = page.locator("#characters button");
    const expected = ranges.flatMap(([a, b]) => Array.from({length: b - a + 1}, (_, i) => String.fromCodePoint(a + i)));
    assert.deepEqual(await buttons.allTextContents(), expected);
    await buttons.first().press("End");
    assert.equal(await page.locator("#glyph").textContent(), expected.at(-1));
    if (width === 320 && label === "Sumero-Akkadian") {
      for (let i = 0; i < 12; i++) {
        await page.keyboard.press("ArrowUp");
        assert.ok(await page.evaluate(() => {
          const button = document.activeElement;
          const b = button.getBoundingClientRect();
          return button.matches("#characters button") &&
            document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2) === button;
        }), "Keyboard focus hidden under glyph preview");
      }
    }
    assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth + 1));
  }
  for (const name of ["Sora[wght].woff2", "Sora-Italic[wght].woff2", "OFL.txt"]) {
    const link = page.locator(`a[download="${name}"]`);
    const [download] = await Promise.all([page.waitForEvent("download"), link.click()]);
    assert.equal(download.suggestedFilename(), name);
    const expected = name === "OFL.txt" ? license || Buffer.from(await page.locator("#license").textContent())
      : fs.readFileSync(path.join(fonts, "woff2", name));
    assert.ok(fs.readFileSync(await download.path()).equals(expected), "Stale download " + name);
  }
}

async function checkReader(page, print) {
  await page.goto(url("Gilgamesh-Sora.html"));
  await page.evaluate(() => document.fonts.ready);
  assert.equal(await page.locator('td[lang="akk-Xsux"]').count(), 8);
  for (const width of [320, 390, 768, 881, 1100]) {
    await page.setViewportSize({width, height: 850});
    assert.ok(await page.evaluate(() => [document.body, ...document.querySelectorAll("td")]
      .every(el => el.scrollWidth <= el.clientWidth + 1)), "Clipping at " + width);
  }
  if (!print) return;
  fs.mkdirSync(output, {recursive: true});
  await page.locator("main").screenshot({path: path.join(output, "Gilgamesh-Sora.png")});
  // Embed the correct static face per weight to preserve searchable PDF text.
  const faces = ["Regular", "Medium", "SemiBold"].map((style, i) => {
    const data = fs.readFileSync(path.join(fonts, "ttf", "Sora-" + style + ".ttf")).toString("base64");
    return `@font-face {font-family:PrintSora; font-weight:${400 + 100 * i}; src:url(data:font/ttf;base64,${data})}`;
  });
  await page.addStyleTag({content: faces.join("\n") + "@media print { :root { font-family: PrintSora; } }"});
  await page.emulateMedia({media: "print"});
  await page.evaluate(() => { document.body.offsetHeight; return document.fonts.ready; });
  await page.pdf({path: path.join(output, "Gilgamesh-Sora.pdf"), printBackground: true,
                  tagged: true, preferCSSPageSize: true});
}

async function verify(engine) {
  const browser = await engine.launch({executablePath: engine === chromium ? process.env.CHROMIUM : undefined,
                                       timeout: 120000});
  try {
    const page = await browser.newPage({deviceScaleFactor: 2});
    page.setDefaultTimeout(90000);
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("requestfailed", r => {
      // Enabling the Chromium CSS inspector re-requests the open file as
      // source text. File-origin isolation blocks this inspector request.
      if (r.resourceType() === "other" && r.url() === page.url() && r.failure()?.errorText === "origin") return;
      errors.push(r.url().slice(0, 100));
    });
    await page.context().setOffline(true);
    for (const width of [1280, 360, 320]) await checkTester(page, width, url("Sora-Cuneiform.html"));
    if (process.env.CUNEIFORM_EXTRACTED) {
      const extracted = path.resolve(process.env.CUNEIFORM_EXTRACTED);
      await checkTester(page, 360, pathToFileURL(path.join(extracted, "docs/index.html")).href,
                        fs.readFileSync(path.join(extracted, "OFL.txt")));
    }
    await checkReader(page, engine === chromium);
    assert.deepEqual(errors, []);
    console.log(engine.name(), browser.version(), "verified 1,638 signs, downloads and the bilingual reader offline.");
  } finally {
    await browser.close();
  }
}

(async () => {
  await verify(chromium);
  if (process.env.CHECK_WEBKIT === "1") await verify(webkit);
})().catch(error => { console.error(error); process.exitCode = 1; });
