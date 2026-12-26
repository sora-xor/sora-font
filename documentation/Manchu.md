# Manchu in Sora

[Open the vertical specimen](../docs/manchu.html) to try the alphabet, edit a word, or compare all eight weights alongside English. The sample reads **ᠮᠠᠨᠵᡠ ᡥᡝᡵᡤᡝᠨ** (*manju hergen*, Manchu writing). The first column is on the left. Press Enter to begin another column to its right.

## Setting text

The [Manchu edition](../output/Sora-Manchu/) includes two variable TrueType fonts and their WOFF2 counterparts. Install both files in [variable](../output/Sora-Manchu/variable/) for desktop use. The family name is Sora, so choose one edition at a time.

Use a layout engine with Mongolian shaping. Select **Manchu** as the text language to use the custom drawings. Untagged text uses Sora’s shared Mongolian forms. Keep tracking at zero so the joining strokes meet. On the web, use the Sora font faces from the [README](../README.md#use-on-the-web) and apply the following to the text.

```html
<div lang="mnc">ᠮᠠᠨᠵᡠ ᡤᡳᠰᡠᠨ</div>
```

```css
:lang(mnc) {
  font-family: Sora, sans-serif;
  writing-mode: vertical-lr;
  text-orientation: sideways;
  letter-spacing: normal;
  line-height: 1.6;
}
```

The layout engine shapes a complete word and rotates the run into the column. Splitting letters into separate elements can interrupt joining. A horizontal editor may show the entire word sideways.

The space between columns matters when setting Ali Gali signs. At a line height of 1.3, some tall marks can touch the next column. All tested combinations cleared at 1.6. The font includes the Manchu comma and full stop and common East Asian punctuation such as **、**, **《》**, **「」** and **『』**. Provide a CJK fallback for Han characters.

## Reading passages

[In context](../docs/manchu.html#reading-title) shows four excerpts. Change the weight or italic setting above the alphabet to see the effect on all four. The starting texts are Wikisource transcriptions with line breaks replaced by spaces. All four passages were checked against printed Manchu pages. The [Lingzhi comparison](../docs/manchu.html#lingzhi-title) also shows the original column breaks.

1. In [Lingzhi Path and Cloud Embankment](https://wikisource.org/wiki/ᠯᡳᠩ_ᡷᡳ_ᡳ_ᠵᡠᡤᡡᠨ᠈_ᡨᡠᡤᡳ_ᡳ_ᡩᠠᠯᠠᠨ), look at the ring on *zhi* and the detached arch of the following particle *i*. The narrow no-break space (U+202F) affects the shape of the particle. Keep it intact when copying text. The [Qing phonetic table](https://zh.wikisource.org/wiki/欽定清漢對音字式) lists **ᠯᡳᠩ** (*ling*) and **ᡷᡳ** (*jy*). Its **ᡰᡠ᠌** (*žu*) includes a selector after the vowel. In Sora it produces the same glyphs as the **ᡰᡠ** of *ru yi* in the passage. The [1712 printing](#lingzhi-path) confirms the wording and the punctuation of the excerpt.
2. In the [Three Character Classic](https://wikisource.org/wiki/ᠰᠠᠨ_ᡯᡳ_ᡤᡳᠩ_ᠨᡳ_ᠪᡳᡨ᠌ᡥᡝ), compare the short ending of *Mengzi* with the following detached particle. Both use U+1873. Look at the leftmost column on the right page of each spread in the 1832 trilingual blockprint, *滿蒙合璧三字經註解* (Harvard-Yenching Library, TMO 5161 1132.3). The [first spread](https://mps.lib.harvard.edu/assets/images/drs:45708565/full/1800,/0/default.jpg) shows *Mengzi i* and *adaki be*. The [second](https://mps.lib.harvard.edu/assets/images/drs:45708569/full/1800,/0/default.jpg) shows *tehe i* and *sirge be*. Each of the four phrases ends with a single point. The specimen uses U+1808 after *lashalahabi* as it does after the first three phrases.
3. In the [Ode to Mukden](https://wikisource.org/wiki/ᠮᡠᡴᡩᡝᠨ_ᡳ_ᡶᡠᠵᡠᡵᡠᠨ_ᠪᡳᡨ᠌ᡥᡝ), look for two distinct tips on the first consonant in *Gaiping*. A dot on the opposite side distinguishes it from the unmarked form. In [Klaproth’s *Chrestomathie mandchou*, 1828, p. 80](https://archive.org/details/chrestomathieman00klap/page/80/mode/1up), read from the second column into the third. Look for the marked onset of *Gaiping*, the initial *p* in *ping* and the ring in both instances of *hiyan*. A single point follows each of *šurdeme*, *nikeneme* and *dabame*.
4. In the [Treaty of Nerchinsk](https://wikisource.org/wiki/ᠨᡳᠪᠴᡠ_᠊ᡳ_ᠪᠣᠵᡳ_ᠪᡳᡨ᠌ᡥᡝ), compare the [1889 Manchu printing, pp. 9–10](https://upload.wikimedia.org/wikipedia/commons/6/60/Сборник_договоров_России_с_Китаем_1689-1881_гг_1889.pdf#page=23) with the transcription. Start in the rightmost column on p. 9 and continue in the leftmost on p. 10. The printing has two diagonals in **ᠠᡳᠨᠠᡥᠠ** (*ainaha*). The Wikisource form **ᠠᡳ᠌ᠨᠠᡥᠠ** adds U+180C (FVS2) after *i*, giving a tooth and one diagonal. The specimen uses the first reading in the paragraph and shows both [side by side](../docs/manchu.html#print-title). In *jafafi*, the selector after the second *f* agrees with the form already supplied before *i*. Two points follow *bume*. This comparison concerns the 1889 edition of the 1689 treaty.

Preserve the distinction between ordinary and narrow no-break spaces when cleaning up a transcription. Keep variation selectors with the preceding letter. A repeated selector can produce a visible diagnostic glyph.

## Reading the Sanhuaitang printing

[![Medial f in the Sanhuaitang printing, the previous Sora and the revised font](Sora-Manchu-Medial-F.png)](../docs/manchu.html#sanwords-title)

Type **ᠵᠠᡶᠠᡶᡳ** (*jafafi*, holding) using ordinary U+1876 twice. In [II.21 L4](https://upload.wikimedia.org/wikipedia/commons/f/f9/NCPSSD-70040220_清文啓蒙四卷_第二册.pdf#page=21) the first *f* crosses the stem and turns inward before *a*. The second starts at the stem before *i*. The same long stroke appears in **ᡥᠠᡶᠠᠨ** (*hafan*, official) and **ᠠᡶᠠᠩᡤᠠᠯᠠ** (*afanggala*, before fighting). The font selects both forms automatically.

In the [syllabary](../docs/manchu.html#sanhuai-title) and [later volumes](../docs/manchu.html#sanwords-title), the left image shows the printing. Change the weight or style to compare the live text on the right. II.21 L4 means volume II, PDF scan 21, left page, fourth column from the left.

| Location | What to look for |
| --- | --- |
| I.16 L1–3 | Compare the unmarked bow in **ᠺᠣ**, the dot in **ᡬᠣ** and the open ring in **ᡭᠣ**. The three initials have separate character codes. |
| I.17 R2, I.18 R3–5 | Use **ᡟ** (U+185F) for the fork in **ᡮᡟ** and **ᠰᡟ**. In **ᡱᡳ** and **ᡷᡳ** the ring belongs to the initial. |
| II.28 L5 | In **ᡯ᠋ᡳ ᡳ** (*dzi i*), U+180B after **ᡯ** approximates the shorter arm. The first **ᡳ** completes the syllable. A narrow no-break space (U+202F) introduces the detached genitive **ᡳ**. |
| III.23 R1 | In **ᡴᡠᠩᡶᡠᡯᡳ** (*kungfudzi*, Confucius), the short *f* precedes *u*. Keep the final **ᡳ** in the spelling. |
| IV.5 L5 | **ᡶᡠᠩᡴᡡ** (*fungkū*, wooden block) ends in U+1861. **ᡶᡠᠩᡴᡠ** (*fungku*, towel) ends in U+1860. The two vowels also change the shape of the preceding *k*. |

## The first stroke of fengse

[![Sanhuaitang fe, fi and fengse beside three entries from the imperial dictionary](Sora-Manchu-Fengse.png)](../docs/manchu.html#fengse-title)

Type **ᡶᡝᠩᠰᡝ** (*fengse*, basin) with ordinary **ᡶ** (U+1876). The first stroke begins to the right of the stem, crosses it on the way down and turns inward on the left. In **ᡶᡳ** (*fi*) and **ᡶᡠᠩᠰᡝ** (*fungse*, powder), the stroke starts on the stem. Both forms slope. The right tip distinguishes them.

An earlier version of the specimen used **ᡶ᠋ᡝᠩᠰᡝ** with U+180B after *f*. That selector explicitly requests the short stroke. Remove it from that example if you copied it to reproduce the primer. Keep it where you need a short *f* before *e*.

In the [Sanhuaitang syllabary](https://upload.wikimedia.org/wikipedia/commons/6/6f/NCPSSD-70040219_清文啓蒙四卷_第一册.pdf#page=16), find *fe* and *fi* at the top of the right page in columns 5 and 6 from the left. Compare the [upper entry above 盆子](https://upload.wikimedia.org/wikipedia/commons/5/5b/NCPSSD-70040222_清文啓蒙四卷_第四册.pdf#page=5) on the left page in column 3. The specimen omits the closing point of the drill group.

The [imperial dictionary, book 36, scan 20](https://upload.wikimedia.org/wikipedia/commons/4/4d/NAJDA-278-0115_御製増訂清文鑑36.pdf#page=20) prints *fengse* 瓦盆, *fengseku* 小盆子 and *fileku* 火盆. Compare the third and fourth columns of large headwords on the left page. Each headword ends with a single point. See [the source comparison and measurements](ManchuReview.md#the-two-forms-of-initial-f).

## The four volumes of Qingwen qimeng

[Compare the first volume’s syllabary](../docs/manchu.html#qimeng-title) and [read examples from the other three volumes](../docs/manchu.html#readings-title). The [review](ManchuReview.md#all-four-volumes-of-the-1732-printing) links to each original volume. Read **IV.5 L3** as volume IV, scan 5, left page, third column from the left. Each comparison puts the printed detail on the left and live type on the right.

| Source | What to look for |
| --- | --- |
| I.11 L5, I.18 R1 and R6 | In **ᡦᡝ** (*pe*) the dot sits high beside the loop. The crossbar of **ᡮᡝ** (*tse*) extends beyond the upright. In **ᡯᡝ** (*dze*) the same bar stops at the upright. |
| I.19 R3–5 | Compare the fork in **ᠰᡟ** (*sy*) with the rings in **ᡱᡳ** (*chi*) and **ᡷᡳ** (*zhi*). Each uses its own encoded letter. |
| I.22–39 | Compare the fork in *ar*, the curved tail of *sang*, the diagonal dots of *ak* and the flatter tail of *ab* with the endings of *al* and *nam*. |
| II.2 R3, II.3 R6, II.62 L1–2 | Follow the loop of *t* into the ring of *h* in *bithe*. Compare the dot and ring in *jiderahū*, the two strokes of *i* in *boigon* and the paired points after *ombi*. |
| III.8 R5, III.10 L1 | For the short genitive *i* shown by itself, type **ᡳ᠋** (U+1873 and U+180B). After *gung*, the text has **ᠨᡳ** (*ni*) with a dotted *n*. Preserve the spelling in **ᠵᡝᠣ ᡤᡠᠩ ᠨᡳ**. |
| IV.5 L3 | Compare **ᡶᡝᠩᠰᡝ** (*fengse*, basin) with **ᡶᡠᠩᠰᡝ** (*fungse*, powder). The first has a long *f* and a tooth for *e*. The second has a short *f* and a loop for *u*. [Compare the two strokes](#the-first-stroke-of-fengse). |
| IV.3 L3, IV.8 L4 | *Tasha* (tiger) has separate *s* and *h* in **ᡨᠠᠰᡥᠠ**. The initial *t* changes automatically between **ᡨᠣᠨ** (*ton*, number) and **ᡨᡠᠨ** (*tun*, island). |

U+180B is the first Mongolian free variation selector. Use it when the particular printed form matters. It does not change the reading of the word.

[![Syllables and endings in the first volume](Sora-Manchu-Qimeng.png)](../docs/manchu.html#qimeng-title)

[![Dialogue, grammar and dictionary examples from volumes II–IV](Sora-Manchu-Qimeng-Readings.png)](../docs/manchu.html#readings-title)

## Loanword h

[Compare twelve printed syllables with Sora](../docs/manchu.html#primer-title). The [National Archives of Japan](https://www.digital.archives.go.jp/file/1070468) dates this printing of *Qingwen qimeng* (滿漢字清文啟蒙, 278-0142) to Yongzheng 10 (1732). On opposite sides of leaf 9, the printer grouped the three crossed initials in the same order. In the specimen, capital **K**, **G** and **H** stand for **ᠺ**, **ᡬ** and **ᡭ**.

| Volume 1 | Syllables | What to check |
| --- | --- | --- |
| [Scan 16](https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_満漢字清文啓蒙1.pdf#page=16), right, columns 4–6 | ᠺᠠ ᡬᠠ ᡭᠠ | The right side of the curve is bare in *Ka*, dotted in *Ga* and ringed in *Ha*. The Chinese gloss under *Ha* begins with 哈. |
| [Scan 17](https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_満漢字清文啓蒙1.pdf#page=17), left, columns 1–3 | ᠺᠣ ᡬᠣ ᡭᠣ | In *Ho*, distinguish the vowel loop on the left from the smaller ring on the right. |
| [Scan 21](https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_満漢字清文啓蒙1.pdf#page=21), left, column 1 | ᡭᠠᡳ ᡭᠣᡳ | The crossed initial and ring remain when the vowel joins final *i*. |
| [Scan 23](https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_満漢字清文啓蒙1.pdf#page=23), left, column 1 | ᡭᠠᡵ ᡭᠣᡵ | Follow the stroke down from the vowel to the fork and hook of *r*. |
| [Scan 24](https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_満漢字清文啓蒙1.pdf#page=24), right, column 5 | ᡭᠠᠨ ᡭᠣᠨ | A sweeping final *n* follows the vowel. In both words the ring belongs to the initial. |

Count columns from the left of each page. The last three pairs are items 3 and 6 in their columns. Each detail isolates a syllable, omitting the closing point where one follows the group. These are teaching examples. They do not imply that every syllable is an independent word.

For *Ha* type **ᡭᠠ** (U+186D U+1820). For *Ho* type **ᡭᠣ** (U+186D U+1823). Ordinary **ᡥ** (U+1865) produces **ᡥᠠ** and **ᡥᠣ** with different heads. No variation selector is needed. In the print the ring sometimes touches the curve. Sora keeps a small gap so the two strokes remain distinguishable at text sizes.

## Across both volumes

[Compare sixteen woodblock details with live type](../docs/manchu.html#edition-title) or see the [scan inventory and test coverage](ManchuReview.md#both-volumes-of-the-1712-printing). Read **1 · 8R1** as volume 1, scan 8, right page, first column. Count columns from the left of each page.

| Location | What to look for |
| --- | --- |
| 1 · 8R1, 60L3, 19R4 | The upper arm of **ᡧ** now meets the stem in *ši i* and *gūlišambi*. The fork stays open even when the letter repeats in **ᡶᠠᡧᡧᠠᡥᠠ**. |
| 1 · 11R2 | In *niyengniyeri* the next tooth grows from the return of **ᠩ**. Sora now has eight Manchu drawings for *ng* before *n, k, g, h, l* and *m*, including two forms with paired dots. |
| 1 · 28R3, 39L5 | The strokes cross in **ᡬ** of *nan Gai* and **ᠺ** of *Kan i*. The [1732 primer](#loanword-h) shows these two forms beside the ringed initial **ᡭ**. |
| 1 · 16L1, 19R4 | In *sy nung be* the dot of separate **ᠪᡝ** now sits beside the upper loop. Compare the lower position in the joined ending of **ᠪᠠᠪᡝ**. |
| 2 · 11R2, 28L2 | The deeper fork of final **ᡟ** in *sy* leaves space above the tail. In *yun chi* on 11R2, the raised ring of **ᡱ** clears the return and the upper opening is taller. |
| 2 · 21R1, 33R2 | The syllables in *tugi pun* and *ru yi* already match the print. The dot beside the short vowel in *ru* comes from contextual shaping. |

The selectors below request particular printed forms in the specimen. They are modern editorial choices. Leave them out for ordinary spelling unless the variant matters.

- **FVS1 (U+180B)** after *n* keeps the dot in **ᠠᠨ᠋ᡶᡠᠯᠠᠮᠪᡳᡥᡝ** (1 · 12L4). After *d* it selects the pointed initial in **ᡩ᠋ᡳ** (1 · 63R4) and **ᡠ ᡳᠩ ᡩ᠋ᡳᠶᠠᠨ ᡳ** (2 · 62L1).
- **FVS2 (U+180C)** after *o* extends the ending of *Go* in **ᡬᠣ᠌ ᡶᡠᠩ** (1 · 64L1). Compare the compact **ᡬᠣ** on the preceding scan (1 · 63R4).
- **FVS1** after **ᡯ** gives the short arm in **ᡯ᠋ᡳ** (2 · 40L5). The difference from **ᡯᡳ** (2 · 11L6) is subtle. The selector approximates the printed stroke, and the reading remains *dzi* in both cases.

## Lingzhi Path

[![Three portions of the 1712 blockprint set beside the same text in Sora](Sora-Manchu-Lingzhi.png)](../docs/manchu.html#lingzhi-title)

The National Library of China’s [Manchu copy of 御製避暑山莊詩](https://commons.wikimedia.org/wiki/File:NLC033-010031378-538_御製避暑山莊詩_二卷_第1冊.pdf) is catalogued as an imperial printing from Kangxi 51 (1712). The comparison uses three column details from volume 1, scan identifier NLC033-010031378-538. A second copy in the [National Palace Museum, 故滿000481](https://rarebooks-maps.npm.edu.tw/index.php?act=Display/image/469705wnhiMA=) shows the same passage in scans 13 and 14. Its catalogue dates the book to Kangxi 50. The dates here follow each library’s record.

| Location | What to compare |
| --- | --- |
| [Scan 13, right page, column 5](https://upload.wikimedia.org/wikipedia/commons/d/df/NLC033-010031378-538_御製避暑山莊詩_二卷_第1冊.pdf#page=13) | Start after the paired points with *arbun*. The next point is single. In *ling zhi i*, the ring sits to the right of the opening diagonal of **ᡷ**. The detached *i* precedes *kūthūri*. |
| [Scan 13, right page, column 6](https://upload.wikimedia.org/wikipedia/commons/d/df/NLC033-010031378-538_御製避暑山莊詩_二卷_第1冊.pdf#page=13) | Each *adali* ends with a single point. Look for the separate *i* after *tugi* and two dots to the left of *k* in *baksalaha*. The last word is *geli*. |
| [Scan 14, left page, column 1](https://upload.wikimedia.org/wikipedia/commons/d/df/NLC033-010031378-538_御製避暑山莊詩_二卷_第1冊.pdf#page=14) | *Ru* has a flat top and a dotted short vowel. The full *i* in *ru yi* is followed by the smaller genitive *i*. The final *adali* has two points. |

The specimen keeps all 12 word groups, including the three narrow no-break spaces. Sora lowers the ring of initial and isolated U+1877 to align with the diagonal. A small gap between the ring and spine keeps it open in ExtraBold. The medial and final forms are unchanged.

## Reading the prints

[![Medial y and r, detached i, the two readings of ainaha and the two punctuation signs](Sora-Manchu-Prints.png)](../docs/manchu.html#print-title)

The [first volume of the primer *Qingwen qimeng*](https://upload.wikimedia.org/wikipedia/commons/4/42/NAJDA-278-0142_%E6%BA%80%E6%BC%A2%E5%AD%97%E6%B8%85%E6%96%87%E5%95%93%E8%92%991.pdf#page=8) provides another check on the separate particle *i* after *hergen* (scan 8), the six independent vowels (scan 9) and the different vowel joins after *b* (scans 10–11). Compare the medial *y* and *r* rows on [Möllendorff’s alphabet plate, 1892](https://upload.wikimedia.org/wikipedia/commons/0/0f/A_Manchu_grammar%2C_with_analysed_texts_%28IA_cu31924023341112%29.pdf#page=12). The first bends back at its tip and the second forks. The blank cells on that plate also explain why the specimen’s four position buttons should be used as joining tests. Some positions are rare or absent in ordinary spelling.

Sora uses a compact downward point for U+1808 and repeats it for U+1809. The width, flat cuts and solid fill are design choices for legibility at small sizes. Each passage keeps its own punctuation.

## Drawings and shaping

Sora covers the 34 phonetic letters in [Unicode Technical Note 57, table 19](https://www.unicode.org/notes/tn57/utn57-mong-4.pdf#page=44), including letters for loanwords. It also includes the Manchu comma and full stop, U+1808 and U+1809.

- The straight stroke through a word meets the next letter at the middle of Sora’s capital height. The short branches end flat, like the flag on the English **i**.
- Dots follow the proportions of the dot on **i**. The open circle of **ᡥ** stays hollow to distinguish it from the dot of **ᡤ**. Compare **ᡤᡳ** and **ᡥᡳ**.
- The loop in **ᡠ** has the full shoulders of the Latin **o**. The distance between strokes increases toward ExtraBold to preserve the openings. The italic uses Sora’s nine-degree slant around the joining stroke.
- The shape of **ᡴ** changes with its vowel. Compare **ᡴᠠ** and **ᡴᡝ**. In **ᡤᡳ**, the lower edge of the consonant continues into the vowel.
- Initial **ᠺ ᡬ ᡭ** have two crossing strokes to the left of the spine. Both tips stay visible even above a rounded vowel. The [Ali Gali adjustments](../sources/extensions/manchu_ali_gali.py) position the combining signs and reserve space for rings at word boundaries.

[![Four pairs of joined Manchu forms in Sora](Sora-Manchu-Joins.png)](../docs/manchu.html#joins-title)

The [joined forms proof](../docs/manchu.html#joins-title) compares four pairs at the weight and slant selected above the alphabet. In **ᡝᡴ** (*ek*), the final stroke sweeps left. **ᡝᡴᡝ** (*eke*) has an extra tooth and a bent ending. Compare the projecting stroke in **ᠠᡨᡝ** (*ate*) with the shorter stroke in **ᠠᡨᠠ** (*ata*). At ExtraBold, check the two openings on the left of **ᠪᠣ** (*bo*) and the separate dot in **ᠪᡠ** (*bu*).

The [shared Mongolian source](../sources/extensions/mongolian.ufoz) supplies character mapping, joining, vowel harmony, variation selectors and ligature selection. It is adapted from [Noto Sans Mongolian](https://github.com/notofonts/mongolian), copyright 2022 and 2023 The Noto Project Authors, under the [SIL Open Font License](../OFL.txt). The [Manchu extension](../sources/extensions/manchu.py) draws the localized forms using a [vertical drawing pen](../sources/extensions/manchu_pen.py). The final required contextual lookup selects them for OpenType script `mong`, language `MCH`. Specialized consonant clusters and some less common variants retain the shared drawings.

## Building and checking

The default build includes Manchu. The dedicated `--manchu` edition includes Latin, Cyrillic and the Mongolian script with one weight axis. The `--mongolian` edition shares the same Manchu outlines and adds a small optical size axis. To reproduce the Manchu release, activate the [build environment](Building.md), then run these commands from the repository root.

```sh
sources/build.sh --manchu --variable-only --output .build/sora-mnc
python sources/check.py --fonts .build/sora-mnc --manchu --variable-only
python sources/check_outlines.py --fonts .build/sora-mnc
python sources/check_manchu.py .build/sora-mnc/variable/*.ttf .build/sora-mnc/woff2/*.woff2
fontbakery check-universal --skip-network --error-code-on WARN .build/sora-mnc/variable/*.ttf
```

Omit `--variable-only` from the first two commands to include the static fonts. The [checks](../sources/check_manchu.py) shape actual words, compare language-specific forms and verify selectors and explicit joining controls. They include [all 36 entries from the printed contents](../sources/manchu_1712.txt), the sixteen live examples, four additional readings, the twelve syllables in the loanword *h* comparison, [88 cases from the 1732 primer](../sources/manchu_1732.tsv) and [124 from the Sanhuaitang printing](../sources/manchu_sanhuaitang.tsv). Six more comparisons test the two forms of initial *f* and the punctuation of the dictionary entries. The checks also measure the openings of both medial strokes in *jafafi* and test every pair of letters at the beginning, middle and end of a word for gaps at four weights.

The [release workflow](../.github/workflows/manchu.yml) also compares the selected forms with the [Manchu and Manchu Ali Gali reference cases](https://github.com/notofonts/mongolian/tree/2262a36d355c7a1585f5ea2ed7a1a9ee8352b5e4/qa/shaping_tests). It ignores differences in advance widths and the localized glyph name suffix. The drawing tests check for missing dots, unintended closed shapes, and different spellings that accidentally share the same outline. Both variable TTFs are sampled at 29 weights to catch collisions between named instances.

Run `python sources/package_manchu.py .build/sora-mnc` to compare desktop and web outlines and refresh the [variable edition](../output/Sora-Manchu/), the website’s Manchu webfonts and the offline specimen in `dist/Sora-Manchu.zip`. Verify the ZIP and standalone HTML with `(cd dist && shasum -a 256 -c Sora-Manchu-SHA256SUMS)`.

The [production review](ManchuReview.md) records the continuous-text findings, test results and checksum of the reviewed archive. The comparison checks particular printed forms and readings. It does not establish a complete text or verify a translation.
