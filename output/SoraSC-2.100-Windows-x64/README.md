# Sora SC 2.100 on Windows x64

**Two Windows x64 DirectWrite runs passed on December 26, 2026.** The [Windows console](DirectWrite.png) shows the results for all 16 faces and exit code zero. The [report](RESULT.TXT) records the x64 architecture, Windows version, DirectWrite version and SHA-256 digests.

| Check | Result |
| --- | --- |
| Font selection | DirectWrite chose the requested upright or italic variable TTF at weights 100 through 800 in increments of 100. The test rejected fallback and synthetic styles. |
| Han coverage | All 34,184 mapped Han characters produced visible ink when rendered individually at 64 px in Regular upright and Regular italic. |
| Weight and metrics | All 736 sample rasters passed. The sample ink count increased with each weight, and the full-width samples kept the expected advance. |
| Pinyin | All 16 faces passed checks for 11 composed and decomposed pairs and five nasal marks per face. |

## Environment

The [guest](Windows.png) ran the AMD64 edition of [Microsoft Validation OS](https://learn.microsoft.com/en-us/windows-hardware/manufacture/desktop/validation-os-overview?view=windows-11) 24H2, Windows build 10.0.26100.10068. This Windows 11 edition supports Win32 applications. The [Microsoft download and license](https://learn.microsoft.com/en-us/legal/windows/hardware/validation-os-license) provide the product validation image.

QEMU 11.2.0 emulated one x86-64 CPU on an Apple silicon Mac using TCG. The virtual machine had 2 GiB of RAM, UEFI firmware, an NVMe disk and no network adapter. The Windows kernel, test executable and system DirectWrite library all ran as x64 code. This verifies the Windows x64 software path on an emulated CPU. It does not measure performance or verify drivers on physical Intel or AMD hardware.

A guest startup script ran the x64 launcher from the [offline kit](../../dist/SoraSC-2.100-windows-test.zip). The launcher checked the process architecture and Windows version, rejected Wine and Windows PE, and verified the release fonts and [probe](../../sources/test_sc_windows.cpp). The probe used a private font collection and the guest's own `System32\DWrite.dll`, version 10.0.26100.10068.

The [Word](../SoraSC-2.100-Word/README.md) and [PowerPoint](../SoraSC-2.100-PowerPoint/README.md) tests ran separately on macOS. The Windows run covers system rendering. It leaves installation in a full Windows desktop, Office for Windows and Windows printing untested.

## Evidence

The [boot log](BOOT.TXT) identifies the AMD64 build and both zero exit codes on the same boot. The [completion record](DONE.TXT) and [verification log](Verification.txt) confirm that the launcher succeeded and the [independent repeat](RERUN.TXT) produced identical output. After shutdown, both guest font files matched the project TTFs and the release ZIP byte for byte. Both test programs matched the offline kit.

The [comparison](Comparison.txt) shows that the x64 probe output also matches the [Windows ARM64 result](../SoraSC-2.100-Windows-ARM64/fresh-boot/RERUN.TXT) byte for byte. This compares coverage and sample ink counts. It does not compare every rendered bitmap across architectures.

From the project root, check the result and all saved evidence.

```sh
python3 sources/qa/sc/windows/verify.py output/SoraSC-2.100-Windows-x64
cmp output/SoraSC-2.100-Windows-x64/RERUN.TXT output/SoraSC-2.100-Windows-ARM64/fresh-boot/RERUN.TXT
(cd output/SoraSC-2.100-Windows-x64 && shasum -a 256 -c SHA256SUMS)
```

The [test instructions](../../sources/qa/sc/windows/README.md) cover running the same offline kit on Windows PCs. The evidence folder contains no Microsoft system images or executables.

## Input digests

| Input | SHA-256 |
| --- | --- |
| SoraSC-2.100.zip | `02422a09884d3ba750fd3fd1b9b7c52caf5ebf820755366b4a496b4abdd41633` |
| SoraSC-2.100-windows-test.zip | `7311c83078f01490b1722a82082e84116bfa022b4e47a4666d2aa3e7d1ba6097` |
| ValidationOS.vhdx from Microsoft's AMD64 build 26100.10068 | `20463cd1886240ffba9340c6b22d3076e8e7b5284027458fb47f86da66437e77` |

Only the required ranges of the Microsoft ISO were retrieved. The image digest covers the extracted virtual disk.
