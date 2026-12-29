# Sora 2.202 on Windows

**All 34 main desktop files passed on ARM64 and x64.** Both offline guests ran Microsoft Validation OS 10.0.26100.10068 with system DirectWrite. QEMU used Hypervisor.framework for ARM64 and CPU emulation for x64. Each guest opened the fonts directly without installation, fallback or simulated styles. Office and application font selection were outside the scope.

| Guest | System and results | Native proof sheets |
| --- | --- | --- |
| ARM64 | [Windows](ARM64/boot.txt) · [Engine](ARM64/engine.txt) · [Results](ARM64/summary.json) · [Font hashes](ARM64/fonts.sha256) | [Endings](ARM64/Endings.png) · [Letters and spacing](ARM64/Optional.png) · [Upright](ARM64/Upright-400.png) · [Italic](ARM64/Italic-800.png) |
| x64 | [Windows](x64/boot.txt) · [Engine](x64/engine.txt) · [Results](x64/summary.json) · [Font hashes](x64/fonts.sha256) | [Endings](x64/Endings.png) · [Letters and spacing](x64/Optional.png) · [Upright](x64/Upright-400.png) · [Italic](x64/Italic-800.png) |

The [cross-architecture comparison](Architecture.json) found byte-identical positions, advances, captured masks and proof sheets.

**The results match 2.201.** Glyph positions, widths and all 160 captures per system are byte for byte the same as in the internal 2.201 run. Only the font hashes and the title on one sheet differ. The captures come from the variable fonts. The static fonts passed the shaping and texture checks without captured images.

The tests used the same compiled programs as 2.201. The [runner record](Runner.json) lists their hashes. [Repeat or replay the tests](../../../sources/qa/coverage_windows/README.md#sora-2202).
