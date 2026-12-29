# Sora

[![Sora interactive type specimen](docs/preview.png)](docs/index.html)

Soramitsu commissioned Barnbrook to design Sora for the [SORA](https://sora.org/) project and released the typeface as open source. Jonathan Barnbrook and Julián Moncada designed this sans serif for user interfaces. Its name means sky in Japanese. A tall x-height, generous counters and details drawn from early screen typography give Sora its character.

**[Sora 2.202](https://github.com/sora-xor/sora-font/releases/tag/v2.202) is the current release.** It covers 5,756 characters across 29 script tags, adding Vietnamese, Greek, Lao, Sorani Kurdish, Uyghur and eight South Asian scripts to the languages below. [Download the variable fonts](https://github.com/sora-xor/sora-font/releases/download/v2.202/Sora-2.202-Variable.zip) or read [what is new](documentation/Coverage-2.202.md).

**This repository’s [fonts](fonts/) folder holds Sora Multilingual 2.100.** That version covers 4,349 Unicode characters across [19 scripts](documentation/Building.md#multilingual-release), with eight weights, matching italics and two variable fonts. Try Khmer, [Georgian](docs/index.html?lang=ka), Ukrainian, Kazakh and [Bashkir](docs/index.html?lang=ba) in the same fonts.

Version 2.100 corrects Khmer and Bengali spacing at punctuation, Latin accents, Armenian raised signs and Arabic and Devanagari vowel placement. It also restores localized forms and keeps surrounding numbers unchanged when fractions are enabled. Replace older copies of Sora 2.100 before installing these fonts.

## Try Sora

Use the [two-page reading proof](docs/proof.html) to compare weights, review Ukrainian, Kazakh and Bashkir text, and check financial figures. It prints on A4 paper without installing the family.

Open [docs/index.html](docs/index.html) locally to edit the sample, change weight and size, explore characters or compare OpenType features. The specimen uses the included WOFF2 files and works offline. To serve it locally, run `python3 -m http.server 8000 --directory docs` from the repository root and open [localhost:8000](http://localhost:8000/).

## Choose a format

[Browse the finished desktop and web editions](output/README.md), including the individual script families and the [four complete Sora Egyptian fonts](documentation/Egyptian.md).

Choose `Sora-Multilingual.zip` for the full family or `Sora-Multilingual-Variable.zip` for just the variable fonts. Use `Sora-Multilingual-Web.zip` to load scripts on demand. Each package includes an offline specimen. The [build instructions](documentation/Building.md#multilingual-release) explain how to reproduce and verify the downloads.

| Use | Files |
| --- | --- |
| Apps with variable font support | Install the upright and italic [variable TTFs](fonts/variable/) |
| One variable family on desktop and web | Build the [single-family kit](documentation/Multilingual-Variable.md) with two complete desktop TTFs. Each on-demand webfont is under 1 MiB |
| Desktop apps with static menus | Install one set of TTFs or OTFs from [Sora-Multilingual-Desktop.zip](documentation/Building.md#sora-desktop). Each font covers all 19 scripts, including Armenian |
| A 1 MiB limit per font | Use the [lightweight edition](documentation/Multilingual-Lightweight.md) with two complementary desktop families and complete static webfonts |
| Web | Use the [WOFF2 files](fonts/woff2/) |
| Amharic and English | Use [Sora](documentation/Amharic.md) for Ethiopic syllables, punctuation and joined numerals |
| Armenian and English | Use [Sora](documentation/Armenian.md) for Armenian text, punctuation and tabular dram amounts |
| Arabic and English | Use [Sora](documentation/Arabic.md) for joined text, vowel marks and Arabic-Indic figures |
| Bengali and English | Use [Sora](documentation/Bengali.md) for Bengali text, conjuncts and tabular taka amounts |
| Burmese and English | Use [Sora](documentation/Burmese.md) for Unicode Burmese text and matching tabular figures |
| Urdu and English | Use [Sora](documentation/Urdu.md) for joined Urdu text, vowel marks and tabular digits |
| Devanagari and English | Use [Sora](documentation/Devanagari.md) for Hindi, Marathi and Nepali text and matching tabular digits |
| Divehi and English | Try the [compact edition](output/Sora-Divehi/Sora-Divehi.html) or see the [Divehi installation guide](documentation/Divehi.md) |
| Georgian and English | Use [Sora](documentation/Georgian.md) for Mkhedruli, Mtavruli and tabular lari amounts |
| Hebrew and English | Use [Sora](documentation/Hebrew.md) for pointed or unpointed text and shekel amounts |
| Thai and English | Use [Sora](documentation/Thai.md) for loopless Thai, stacked marks and tabular baht amounts |
| Khmer and English | Use [Sora](documentation/Khmer.md) for Khmer text, lunar symbols and tabular riel amounts |
| Dzongkha and English | Choose [Sora](documentation/Dzongkha.md) and set the text language to Dzongkha |
| Tibetan and English | Use [Sora](documentation/Tibetan.md) for stacked letters, vowels and tabular Tibetan figures |
| Egyptian hieroglyphs and English | Choose [Sora Egyptian](documentation/Egyptian.md) for 5,067 signs including Extended-A |
| Mongolian and English | Use the [Mongolian edition](output/Sora-Mongolian/) for [Cyrillic](docs/index.html?lang=mn) and [traditional vertical writing](docs/index.html?lang=mn-Mong) |
| Manchu and English | Install the [Manchu edition](output/Sora-Manchu/) and try the [vertical specimen](docs/manchu.html) |
| Cuneiform with Latin text | Use [Sora](documentation/Cuneiform.md) in any current weight or italic |
| Simplified Chinese and English | Choose [Sora SC](documentation/SimplifiedChinese.md) for mainland Hanzi, Pinyin and Chinese punctuation |
| Traditional Chinese and English | Choose [Sora TC](documentation/TraditionalChinese.md) for Taiwan, Hong Kong and Macao. Add Sora TC Ext for rare characters |
| Japanese and English | [Download Sora JP 2.100](#sora-jp-2100) for kanji, hiragana, katakana and half-width forms |
| Korean and English | Choose [Sora KR](documentation/Korean.md) for modern and historical Hangul, Hanja and Sora’s Latin letters |
| Word and PowerPoint with lighter body text | See the optional [Office families](documentation/Office.md) |

Choose one installation format at a time. Remove older Sora copies before installing an update. The historical `v2.1beta` subfolder predates this release.

| Weight | Style | Italic |
| ---: | --- | --- |
| 100 | Thin | Thin Italic |
| 200 | ExtraLight | ExtraLight Italic |
| 300 | Light | Light Italic |
| 400 | Regular | Italic |
| 500 | Medium | Medium Italic |
| 600 | SemiBold | SemiBold Italic |
| 700 | Bold | Bold Italic |
| 800 | ExtraBold | ExtraBold Italic |

## Testing Ctrl+B on Windows

The optional [Office families](documentation/Office.md) pair Thin, ExtraLight, Light and Medium with real Bold and Bold Italic faces. Select the full Office family name in existing documents. [Issue #17](https://github.com/sora-xor/sora-font/issues/17) tracks the remaining checks in Word and PowerPoint for Windows.

## Bashkir · Башҡорт теле

[![Sora in Bashkir and English, with the nine Bashkir letter pairs](docs/sora-bashkir.png)](docs/index.html?lang=ba)

Sora covers all 42 Bashkir letters in both cases. Ҡҡ combines the diagonals of Sora’s K and k with a short arm at the upper left. The hooks on Ҙҙ and Ҫҫ curve to the right, leaving the bowls of Зз and Сс open. Try [Йондоҙҙар аҫтында](docs/index.html?lang=ba) or compare Ҡҡ and Ққ in the Cyrillic glyph grid.

The [core build instructions](documentation/Building.md#bashkir-package) produce an offline Bashkir tester and a ZIP with all desktop and web formats. On the web, use `lang="ba"` for Bashkir text.

## Amharic · አማርኛ

[![Sora in Amharic and English, from Thin to ExtraBold with italic and Ethiopic numerals](docs/sora-amharic.png)](docs/index.html?lang=am)

Compare **ሀ** with **U** and the four dots of **።** with the dot on **i**. Try [ሰማያዊ ሰማይ](docs/index.html?lang=am), explore the seven forms of each consonant, or switch between joined and separate bars on **፻፳፫**.

The main [Sora variable fonts](fonts/variable/) include all 523 Ethiopic characters in upright and italic. Select **Sora** for a line that mixes Amharic and English. For a smaller download with Ethiopic, Latin and Cyrillic, use the optional [Sora Amharic edition](output/Sora-Amharic/). See the [Amharic guide](documentation/Amharic.md) for web use and sources.

## Devanagari · देवनागरी

[![Sora in Devanagari and English, with matching headline weights and tabular figures](docs/sora-devanagari.png)](docs/index.html?lang=hi)

Compare the bowls of **क** and **व** with Sora’s lowercase **o**, or the danda **।** with the stem of **l**. Try [नीला आकाश](docs/index.html?lang=hi) in Hindi, [निळे आभाळ](docs/index.html?lang=mr) in Marathi or [नयाँ क्षितिज](docs/index.html?lang=ne) in Nepali.

Select **Sora** for both scripts in all eight weights and italics. The [Devanagari guide](documentation/Devanagari.md) covers language settings, web use and the optional [compact edition](output/Sora-Devanagari/).

## Armenian · Հայերեն

[![Sora Armenian and English, with four bilingual samples from Thin to ExtraBold](docs/sora-armenian.png)](docs/index.html?lang=hy)

Compare **Օօ** with **Oo**. The two scripts share those curves, and the paired bowls of **ա** follow the shoulders of Sora’s **m**. Try [Կապույտ երկինք](docs/index.html?lang=hy) and switch to *Երևան · Yerevan* to compare the italics.

The main [Sora variable fonts](fonts/variable/) and all eight static weights include Armenian in upright and italic. See the [Armenian guide](documentation/Armenian.md) for web use, optional ligatures and tabular figures. The smaller [Sora Armenian edition](output/Sora-Armenian/) includes Armenian, Latin, Cyrillic and an [offline tester](output/Sora-Armenian/Sora-Armenian.html).

## Bengali · বাংলা

[![Blue sky in Bengali and English, with weight and digit comparisons](docs/sora-bengali.png)](docs/bengali.html)

Compare **০** with Sora’s **o**, or the dot under **র** with the dot on **i**. The right arm of **ক** curves back to a flat cut. Try [নীল আকাশ](docs/index.html?lang=bn) and type **শিক্ষা** or **চাঁদের আলো** to see conjuncts and marks in context.

Read [কাগজের নৌকা · Paper boats](docs/bengali.html) at eight sizes from 12 to 48 px. Choose [Mixed text](docs/bengali.html?mixed=1) to compare Bengali and English on the same line. Turn on **Same sentence** to hold the words constant as you change the weight or slant.

The main [Sora variable fonts](fonts/variable/) and all eight static weights balance Bengali and English automatically, in upright and italic. Use one weight for both scripts, including Regular (400) for body text. Try the [Sora type tester](docs/index.html?lang=bn) or see the [Bengali guide](documentation/Bengali.md) for web settings. The optional [Sora Bengali edition](output/Sora-Bengali/) includes Bengali, Latin and Cyrillic.

## Burmese · မြန်မာစာ

In the full Sora family, `font-variant-numeric: tabular-nums` aligns ordinary Burmese, Shan and Myanmar Tai Laing digits on the same grid. It also aligns ৲, ৻ and ꠸ with currency amounts. Normal text keeps proportional spacing.

[![Burmese and English in Sora, including stacked consonants and tabular digits](docs/sora-burmese.png)](docs/index.html?lang=my)

Compare **ဝ** with the lowercase **o**. Both have broad shoulders, short straight sides and the same stroke weight. The narrower Burmese zero **၀** keeps its own shape. Try [မင်္ဂလာပါ](docs/index.html?lang=my) or see the [Burmese guide](documentation/Burmese.md) for text settings, coverage and sources.

The [compact Sora Burmese edition](output/Sora-Burmese/) includes variable and static fonts, a [web stylesheet](output/Sora-Burmese/sora-burmese.css) and an [offline tester](output/Sora-Burmese/Sora-Burmese.html). Its desktop family name is **Sora Burmese**. The full **Sora** family also includes Burmese. Compare [both editions on Android](output/Sora-Burmese-review/android-native.png) and see the [Windows, Android and macOS checks](documentation/Burmese.md).

## Arabic · العربية

[![Sora in Arabic and English, with the same words in both scripts and aligned figures](docs/sora-arabic.png)](docs/index.html?lang=ar)

Compare the dot on **i** with the dot below **ب**, or the flat ends of **l** and **ا**. The bowls of **م** and **و** echo Sora’s round **o**. Try [سماء صافية](docs/index.html?lang=ar) in the right-to-left tester or see the [Arabic guide](documentation/Arabic.md) for joining, vowel marks and figures.

Arabic is included in the main [variable fonts](fonts/variable/), [static TTFs](fonts/ttf/), [OTFs](fonts/otf/) and [webfonts](fonts/woff2/) from Thin through ExtraBold, including italics. Smaller editions are available for [Arabic](output/Sora-Arabic/) and [Arabic with Thaana](output/Sora-Arabic-Thaana/). Try the [combined offline tester](output/Sora-Arabic-Thaana/Sora-Arabic-Thaana.html).

## Urdu · اردو

[![Sora in English and Urdu across weights, with Urdu figures and letters](docs/sora-urdu.png)](docs/index.html?lang=ur)

Urdu follows a Nastaliq-inspired slope. Each connected group descends from right to left, with deep bowls, tapered tails and the round dots of Sora’s **i**. [Compare the two designs](docs/sora-urdu-before-after.png) or try [نیلا آسمان](docs/index.html?lang=ur) in the right-to-left tester.

Set the text language to **Urdu** in the main variable fonts. The [compact edition](output/Sora-Urdu/) installs as **Sora Urdu** and uses the descending forms by default. Try the [offline tester](output/Sora-Urdu/Sora-Urdu.html) or install the [variable fonts](output/Sora-Urdu/variable/) or individual [TTF](output/Sora-Urdu/ttf/) and [OTF](output/Sora-Urdu/otf/) weights. The [Urdu guide](documentation/Urdu.md) covers joining forms, vowel marks and tabular figures.

On Android 8.0 and 8.1, use the same [Sora Urdu 2.102 variable fonts](output/Sora-Urdu/variable/) directly in a standard `TextView`. [See the Android comparison](documentation/urdu-platforms/android8-variable.png) or [set a weight in Kotlin](documentation/Urdu.md#fitting-marked-words-on-mobile). The [static XML family](output/Sora-Urdu-Android/) is optional.

## Divehi · ދިވެހިބަސް

[![Sora in Divehi and English, with the ten vowels and sukun](docs/sora-divehi.png)](docs/index.html?lang=dv)

The loops of **ބ** echo Sora’s **o**, and the point of **ކ** has the same flat cut as **v**. Try [ދިވެހި ބަސް](docs/index.html?lang=dv) in the right-to-left tester or see the [Divehi guide](documentation/Divehi.md) for the full Thaana alphabet and mark placement.

## Georgian · ქართული

[![Sora Georgian and English in four weights, including Mtavruli capitals and the Georgian alphabet](docs/sora-georgian.png)](docs/index.html?lang=ka)

Compare the curves of **ბ** and **o**, or the flat tops of **ს** and **l**. The loops follow Sora’s tall lowercase, while the capitals in **ᲡᲐᲥᲐᲠᲗᲕᲔᲚᲝ** sit on the same baseline as **GEORGIA**. Try [ლურჯი ცა](docs/index.html?lang=ka) in the interactive specimen.

Georgian is part of **Sora** in all eight weights and their italics. Install the [upright](fonts/variable/Sora%5Bwght%5D.ttf) and [italic](fonts/variable/Sora-Italic%5Bwght%5D.ttf) variable fonts. The [Georgian guide](documentation/Georgian.md) covers tabular prices in lari and the optional compact edition.

## Hebrew · עברית

[![Sora in Hebrew and English, with vowel points and the Hebrew alphabet](docs/sora-hebrew.png)](docs/index.html?lang=he)

The short flag on Sora’s **i** reappears on **ו** and **י**. The broad curves of **ס** and **ש** follow the proportions of **o**, while the square corner of **ד** distinguishes it from **ר**. Try [שָׁמַיִם](docs/index.html?lang=he) in the right-to-left tester or see the [Hebrew guide](documentation/Hebrew.md) for marks, final forms and the ₪ sign.

## Dzongkha · རྫོང་ཁ

[![Sora in Dzongkha and English, with stacked letters and tabular digits](docs/sora-dzongkha.png)](docs/index.html?lang=dz)

The open bowls of ཆ echo Sora’s lowercase o. Square stroke endings and lighter horizontal bars keep the spaces in stacks such as སྤྱི clear. Try [རྫོང་ཁ](docs/index.html?lang=dz) or set the text language to `dz` to select the [Dzongkha forms](documentation/Dzongkha.md).

## Tibetan · བོད་ཡིག

[![Tibetan and English in Sora](docs/sora-tibetan.png)](docs/index.html?lang=bo)

Sora’s Tibetan letters have square-cut headlines and open counters. The ten new digits ༠༡༢༣༤༥༦༧༨༩ line up with Latin tabular figures. Try [ནམ་མཁའ་སྔོན་པོ།](docs/index.html?lang=bo) or see the [Tibetan guide](documentation/Tibetan.md) for stacking, language settings and sources.

## Thai · ภาษาไทย

[![Sora Thai and English with matching U and บ, w and พ, o and ๐, B and ฿](docs/sora-thai.png)](docs/index.html?lang=th)

The bowl of **บ** follows Sora’s **U** at the height of a lowercase letter. **พ** and **ฟ** share the flat feet of **w**, and **๐** follows the curves of **o**. Try [ท้องฟ้าสีคราม](docs/index.html?lang=th) or compare the tone mark beside the tall stem in **ฟ้า** with the stack above **น้ำ**.

The main Sora family includes Thai in all eight weights and matching italics. For a smaller download, the [Thai edition](output/Sora-Thai/) contains just Thai, Latin and Cyrillic. See the [Thai guide](documentation/Thai.md) for installation, web use and sources.

## Khmer · ភាសាខ្មែរ

[![Sora in Khmer and English with proportional lettering and tabular digits](docs/sora-khmer.png)](docs/index.html?lang=km)

The arches of ក, គ and ឝ echo Sora’s U. The Khmer zero ០ takes its curves from the lowercase o. All eight weights and their italics support stacked consonants, split vowels and mark positioning. Try [អក្សរខ្មែរ](docs/index.html?lang=km) or see the [Khmer guide](documentation/Khmer.md) for coverage, sources and typesetting tips.

## Egyptian hieroglyphs · 𓋹𓅓𓇳

[![Sora Egyptian and English across the weight range](docs/sora-egyptian.png)](docs/index.html?lang=egy)

**Sora Egyptian** pairs Sora’s Latin and Cyrillic with 5,067 hieroglyphs. The crossbar of 𓋹 echoes the flat ends of H, and the sun disk 𓇳 shares the broad curves of O. Compare the [upright and italic drawings](docs/index.html?lang=egy) or see [coverage and layout](documentation/Egyptian.md).

## Mongolian · Монгол хэл

[![Sora in three weights of traditional Mongolian alongside Cyrillic, Latin and the tugrik](docs/sora-mongolian.png)](docs/index.html?lang=mn-Mong)

Sora supports all 35 letters of [Mongolian Cyrillic](docs/index.html?lang=mn), including Өө and Үү, and the tugrik sign ₮. The [traditional script](docs/index.html?lang=mn-Mong) carries the curves of the English **o** into the joined letters and uses Sora’s square dot for punctuation. See the [Mongolian guide](documentation/Mongolian.md) for vertical typesetting and the font sources.

Compare both scripts at any of the eight named weights in the [offline paragraph proof](output/Sora-Mongolian/Sora-Mongolian-Reading.html). At 3–13 px, select Thin or ExtraBold and toggle **Optical sizing**. For apps without optical sizing, use [Sora Tiny](output/Sora-Mongolian/tiny/) at 3–4 px, [Sora Mini](output/Sora-Mongolian/mini/) at 5–6 px, [Sora Micro](output/Sora-Mongolian/micro/) at 7–9 px or [Sora Small Text](output/Sora-Mongolian/small-text/) at 10–13 px. All four include Thin and ExtraBold in upright and italic. Below 5 px, [fine details can still merge](documentation/Mongolian-tiny-detail.png) on a 1× display.

## Manchu · ᠮᠠᠨᠵᡠ

[![Sora spelling “Manchu script” in English and Manchu](docs/sora-manchu.png)](docs/manchu.html)

Sora’s 34 Manchu letters share the flat terminals, round dots and open counters of the English letters. Set the language to Manchu (`lang="mnc"`) to select the custom drawings. Compare isolated and joined letters in the [vertical specimen](docs/manchu.html), or see the [Manchu guide](documentation/Manchu.md) for web settings and build instructions.

Read [four historical excerpts](docs/manchu.html#reading-title) with loanwords, place names and variant spellings. See [Lingzhi Path beside the 1712 printing](docs/manchu.html#lingzhi-title). Compare [16 details from both volumes](docs/manchu.html#edition-title), including loanword initials and two forms of *Go*. See [loanword *h* in a 1732 primer](docs/manchu.html#primer-title) beside the corresponding *k* and *g* forms. Explore the [syllabary](docs/manchu.html#qimeng-title) and [dialogues, grammar and dictionary](docs/manchu.html#readings-title) from the same printing. See [the two forms of initial *f*](docs/manchu.html#fengse-title) in the Sanhuaitang printing and the imperial dictionary. The [Sanhuaitang syllabary](docs/manchu.html#sanhuai-title) and [later volumes](docs/manchu.html#sanwords-title) show loanword spellings and both strokes of *f* within a single word. [Compare the printed forms](docs/manchu.html#print-title) of the detached particle *i*, the two readings of *ainaha* and the single and paired points. The [production review](documentation/ManchuReview.md) covers the upright and italic variable fonts for desktop and web.

## Cuneiform 𒀭𒂗𒆠

[![Sora Latin and cuneiform type specimen](docs/sora-cuneiform.png)](docs/index.html?lang=sux)

Sora includes 1,638 characters for Sumerian, Akkadian and other cuneiform texts, including Early Dynastic signs, numbers, punctuation, archaic numerals, Ugaritic and Old Persian. The wedge heads are flat and the shafts end squarely, with more space around dense combinations.

Try the [Sumerian](docs/index.html?lang=sux) and [Akkadian](docs/index.html?lang=akk) samples or choose a cuneiform set under **Glyphs**. The [cuneiform guide](documentation/Cuneiform.md) lists coverage, sources and build instructions.

The [historical review](documentation/CuneiformReview.md) covers all six sets. Compare [eight revised signs](documentation/Sora-Cuneiform-Changes.png) or look up any character in the [sign index](documentation/CuneiformIndex.tsv).

Read [the opening of the Epic of Gilgamesh](docs/gilgamesh.html) in Akkadian and English or [download the printable proof](output/pdf/Gilgamesh-Sora.pdf). For the dedicated release, choose `Sora-Cuneiform-Variable.zip` or `Sora-Cuneiform.zip`. Install only one edition of Sora at a time.

## Simplified Chinese · 简体中文

[![Sora SC with Simplified Chinese, English and Pinyin](docs/sora-sc.png)](docs/index.html?lang=zh-CN)

**Sora SC** combines Sora’s Latin and Cyrillic with 34,184 Han characters, including all 8,105 in the 通用规范汉字表. The squared strokes of 山中日出 echo the bars of Sora’s H. Pinyin uses Sora’s own letters and accents.

Install the [upright](fonts/variable/SoraSC%5Bwght%5D.ttf) and [italic](fonts/variable/SoraSC-Italic%5Bwght%5D.ttf) variable fonts, try the [Simplified Chinese specimen](docs/index.html?lang=zh-CN) or see the [guide](documentation/SimplifiedChinese.md) for coverage, web use and sources.

## Traditional Chinese · 繁體中文

[![Sora TC with English, Traditional Chinese, regional forms and Zhuyin](docs/sora-tc.png)](docs/sora-tc.html)

**Sora TC** pairs Sora’s English letters with 34,859 Han characters, Zhuyin and centered punctuation. Compare the crossbar of **H** with **日** and the curves of **O** with **〇** and **。**. Try the [Taiwan](docs/index.html?lang=zh-Hant) and [Hong Kong](docs/index.html?lang=zh-HK) samples.

For Windows, see the [static and compact editions](documentation/TraditionalChinese.md#windows-installation). For variable weights, install the [upright](fonts/variable/SoraTC%5Bwght%5D.ttf) and [italic](fonts/variable/SoraTC-Italic%5Bwght%5D.ttf) variable fonts. [Sora TC Ext](documentation/TraditionalChinese.md) adds another 31,046 rare characters for a combined 65,905 Han characters.

## Sora JP 2.100

[**Interactive specimen ・ 試し書き**](https://sora-xor.github.io/sora-font/jp.html) · [**Kana chart ・ かな一覧**](https://sora-xor.github.io/sora-font/kana.html)

[![Sora JP weight and width comparison](docs/sora-jp-social.png)](https://sora-xor.github.io/sora-font/jp.html)

| Download ・ ダウンロード | What’s included |
| --- | --- |
| **[Desktop and complete webfonts](https://github.com/sora-xor/sora-font/releases/download/jp-v2.100/SoraJP-2.100.zip)** · 60 MiB | Two variable TTFs, full WOFF2s, printable specimens and an offline kana chart |
| **[Optimized web package](https://github.com/sora-xor/sora-font/releases/download/jp-v2.100/SoraJP-2.100-Web.zip)** · 32 MiB | CSS and WOFF2s that load kana and 2,965 common kanji in about 2 MiB per style, with additional kanji on demand |

デスクトップ版は、`Desktop` フォルダー内のフォントを両方インストールしてください。`Kana.html` を開くと、全角と半角の字形を比較できます。

[Japanese guide](documentation/Japanese.md) · [Printable kana chart](docs/sora-jp-kana.png) · [Release notes and checksums](https://github.com/sora-xor/sora-font/releases/tag/jp-v2.100)

**Sora JP** pairs Sora’s Latin and Cyrillic with 30,290 Han characters, including all 13,109 distinct kanji across JIS X 0208, 0212 and 0213. Install the [upright](fonts/variable/SoraJP%5Bwght%5D.ttf) and [italic](fonts/variable/SoraJP-Italic%5Bwght%5D.ttf) variable fonts or try the [Japanese specimen](https://sora-xor.github.io/sora-font/jp.html).

The [original hiragana and katakana](https://sora-xor.github.io/sora-font/kana.html) follow Sora’s round counters and square stroke endings in both widths. Type half-width katakana directly, as in `ｿﾗ`. Switch on **Half widths** (`hwid`) for hiragana, katakana and kanji or **Full widths** (`fwid`) to expand `ﾃﾞｻﾞｲﾝ` to デザイン. The [Japanese guide](documentation/Japanese.md) covers character sets, web use, sources and testing.

## Korean · 한국어

[![Sora KR with modern and historical Hangul, Hanja and Latin](docs/sora-kr.png)](docs/index.html?lang=ko)

**Sora KR 2.102** covers all 11,172 modern Hangul syllables, historical Hangul and 30,289 Hanja code points. Compare **o** with **ㅇ** in **강** and the historical letter **ㆁ** to see how the same curve fits different spaces. Install the [upright](fonts/variable/SoraKR%5Bwght%5D.ttf) and [italic](fonts/variable/SoraKR-Italic%5Bwght%5D.ttf) variable fonts or try [한글 · ᄒᆞᆫ글 · 漢字](docs/index.html?lang=ko). The [Korean guide](documentation/Korean.md) covers the on-demand web package and [copying historical text from PDFs](documentation/Korean.md#searchable-pdfs).

To [save historical Hangul from Chrome](documentation/Korean.md#print-from-chrome), open `SoraKR-Print.html` in either Korean download and choose **Print** → **Save as PDF**. Turn off headers and footers. Open the PDF in Chrome and use **Select All** to copy ᄒᆞᆫ글, ᄆᆞᆯ〯, repeated spaces and blank lines, including those at the start and end.

For ordinary spaces without invisible separators, choose **Copy in → Other PDF readers**. If your reader trims blank lines, choose **Download PDF** in that mode and copy from the note on the first page. Websites can load `SoraKR-print.js` beside the stylesheet for native printing.

## Use on the web

Copy the two variable webfonts beside your stylesheet or adjust the paths below. The weight axis also accepts intermediate values.

```css
@font-face {
  font-family: "Sora";
  src: url("fonts/woff2/Sora[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-style: normal;
  font-display: swap;
}
@font-face {
  font-family: "Sora";
  src: url("fonts/woff2/Sora-Italic[wght].woff2") format("woff2");
  font-weight: 100 800;
  font-style: italic;
  font-display: swap;
}
body { font-family: "Sora", sans-serif; }
.amount { font-variant-numeric: tabular-nums slashed-zero; }
```

For aligned amounts, use tabular figures (`tnum`) with the ₺ ₽ ₸ ₮ ₴ ₹ ₩ ₿ signs. The optional slashed zero (`zero`) keeps the same advance width. Try `ss01` for alternate letters, seven and the original split asterisk, `liga` for standard ligatures, `frac` for fractions and `case` for capital punctuation.

## Build and review

The [build guide](documentation/Building.md) covers generation, testing and packaging. For a quick variable build, install [requirements.txt](requirements.txt) in a Python 3.12 environment, then run the following.

```sh
sources/build.sh --variable-only --output .build/proof
python sources/check.py --fonts .build/proof --variable-only --cuneiform --khmer
```

The core sources combine two Glyphs files and generated master outlines in [sources/extensions](sources/extensions/). See [FONTLOG.txt](FONTLOG.txt) for changes. For feedback, include the font filename, version, app, platform, sample text and a screenshot in a [GitHub issue](https://github.com/sora-xor/sora-font/issues).

Sora is distributed under the [SIL Open Font License 1.1](OFL.txt).
