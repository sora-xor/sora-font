Sora · complete static webfonts

Each of the 16 files contains the entire 4,349-character repertoire.
Use this kit for text in multiple scripts or pages combining isolated
marks and joiners. Each style uses its own file. The CSS offers eight
weights from 100 through 800 in upright and italic.

Keep fonts/ and OFL.txt next to sora.css. In your document head, include

    <link rel="stylesheet" href="sora.css">
    <style>body { font-family: "Sora", sans-serif; }</style>

Use the appropriate lang and dir attributes in the document. Use vertical-lr
for traditional Mongolian and Manchu. Enable tabular figures with
font-variant-numeric: tabular-nums on a column of monetary values.

Load one Sora stylesheet at a time. The browser requests only the styles
used on the page. Specimen.html deliberately uses all 16 styles. For a
continuous weight slider, use the separate variable kit.

See OFL.txt for the credits and license. SHA256SUMS covers the contents.
