# Sora SC 2.100 on Windows ARM64

**Four native DirectWrite runs passed across two fresh Windows boots on December 26, 2026.** All four probes produced identical output. The test used the upright and italic variable TTFs from the release ZIP. The [Windows console](DirectWrite.png) shows the per-weight results and exit status.

| Check | Result |
| --- | --- |
| Weight and style | DirectWrite selected the requested variable font file and style at each weight from 100 to 800 in increments of 100. All 16 faces passed without fallback or synthetic styling. |
| Han coverage | Each Regular face rendered 34,184 Han characters individually at 64 px. Each glyph had visible ink. |
| Sample rendering | All 736 sample rasters passed. Total sample ink increased at every weight step in both styles. |
| Pinyin | Each face passed 11 normalization pairs and five nasal mark checks. |

## Environment

The [guest](Windows.png) ran [Microsoft Validation OS](https://learn.microsoft.com/en-us/windows-hardware/manufacture/desktop/validation-os-overview?view=windows-11) 24H2, ARM64 build 10.0.26100.10068. This Windows 11 edition supports Win32 applications. Microsoft's [license and ARM64 download](https://learn.microsoft.com/en-us/legal/windows/hardware/validation-os-license) cover product validation.

QEMU 11.2 used Apple's Hypervisor Framework on this Mac with one native ARM64 CPU, 2 GiB of RAM, UEFI and a virtual NVMe disk. The guest had no network adapter. A startup script ran the unmodified ARM64 launcher from the offline kit. It checked the native architecture, Windows version, absence of Wine and MiniNT, and SHA-256 digests. The [probe](../../sources/test_sc_windows.cpp) used a private font collection and Windows' own `System32\DWrite.dll` version 10.0.26100.10068.

This result covers native ARM64 system rendering. Testing x64 Windows, installing the fonts in a desktop session, and using Office, design applications or Windows print drivers would be separate checks.

## Evidence

- [First run](RESULT.TXT) and [completion status](DONE.TXT) came from the kit's launcher. The guest then started the same probe in a new process. Its [second run](RERUN.TXT) matched the first probe's output byte for byte.
- The [startup log](BOOT.TXT) records the Windows build, system DLL, installed fonts and both zero exit codes. On the first boot Windows interpreted the virtual clock as Pacific local time. The UTC timestamp in the original report is about eight hours ahead of the Mac's UTC clock.
- [Independent verification](Verification.txt) ran after shutdown. The two TTFs on the Windows disk matched the font package. The TTFs, native launcher and probe matched the offline test kit.
- The [second boot](fresh-boot/BOOT.TXT) started from a fresh copy of the same disk with the virtual hardware clock set to Pacific local time. The [launcher report](fresh-boot/RESULT.TXT) shows the correct UTC time of 10:04:52. Only the timestamp differs between the two launcher reports. The [status](fresh-boot/DONE.TXT), [repeat output](fresh-boot/RERUN.TXT) and [verification record](fresh-boot/Verification.txt) confirm both passes on this boot.

From the project root, check both reports and their companion status files.

```sh
python3 sources/qa/sc/windows/verify.py output/SoraSC-2.100-Windows-ARM64
python3 sources/qa/sc/windows/verify.py output/SoraSC-2.100-Windows-ARM64/fresh-boot
```

The [offline kit instructions](../../sources/qa/sc/windows/README.md) explain how to repeat the test on a Windows PC. Only logs, screenshots and verification data are included here.

## SHA-256 of input archives

| Input | SHA-256 |
| --- | --- |
| SoraSC-2.100.zip | `02422a09884d3ba750fd3fd1b9b7c52caf5ebf820755366b4a496b4abdd41633` |
| SoraSC-2.100-windows-test.zip | `7311c83078f01490b1722a82082e84116bfa022b4e47a4666d2aa3e7d1ba6097` |
| Microsoft ARM64 Validation OS ISO, build 26100.10068 | `c55ce94ed72c637f5aaf5f0e90a95b0e5f16c4df24cdef5d3673e377d649f378` |
| ValidationOS.vhdx extracted from the ISO | `1c0ac687acab2336e450a9e93560870ebb772c6a39c819abec28f91b31d541bb` |
