"""Render the same verified build information in the QA file and release body."""

import re
from hashlib import sha256

from compare import FONTS, LABELS, MANIFEST
from release import PACKAGES, SUMS, TABLE, report_name

QA = "Sora-Cuneiform-QA.md"
NOTES = "release-notes.md"  # Preview in Actions only. GitHub displays this as the release body.
START = "<!-- cuneiform-verification:start -->"
END = "<!-- cuneiform-verification:end -->"
HEADING = "## Clean rebuild verification"


def replace_section(text, section, *, qa):
    """Replace only our block. Migrate the original unmarked verification text once."""
    text = text.replace("\r\n", "\n")
    block = f"{START}\n{section.strip()}\n{END}"
    if START in text or END in text:
        if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
            raise ValueError("Invalid cuneiform verification markers")
        return text[:text.index(START)] + block + text[text.index(END) + len(END):]

    if qa:
        # The first QA file had one verification paragraph and a separate checksum list.
        text = re.sub(r"(?m)^\[Four clean builds\]\(https://github\.com/[^ )]+/actions/runs/\d+\)"
                      r" tested both GitHub source archives [^\n]+font-comparison\.tsv\)[^\n]*\n\n", "", text)
        text = re.sub(r"to verify the \d+ accompanying downloads in one folder",
                      "to verify all accompanying downloads in one folder", text)
        old = re.search(r"(?m)^```text\n(?:[a-f0-9]{64}  [\w.+-]+\n)+```$", text)
        if old and "  Sora-Cuneiform.zip\n" in old[0] and "  font-comparison.tsv\n" in old[0]:
            return text[:old.start()] + block + text[old.end():]
    elif HEADING in text:
        old = re.search(r"(?ms)^## Clean rebuild verification\n\n\[Four clean builds\].*?(?=^## |\Z)", text)
        if not old or text.count(HEADING) != 1 or "font-comparison.tsv" not in old[0]:
            raise ValueError("Cannot safely migrate the unmarked verification section")
        return text[:old.start()] + block + "\n\n" + text[old.end():]

    return (text.rstrip("\n") + "\n\n" if text else "") + block + "\n"


def section(info, hashes, *, qa):
    tag = info["tag"]
    repo = info["release"].split("/releases/")[0]
    download = f"{repo}/releases/download/{tag}/"
    run = info["github_run"]
    commit = info["commit"]
    report = report_name(tag)
    builds = dict(zip(LABELS, info["builds"], strict=True))
    count = len(FONTS)
    rows = []
    for host in ("Linux", "macOS"):
        arch = builds[host + "-zip"]["source"]["machine"]
        links = [f"[{count}/{count}]({builds[host + '-' + ext]['job']})" for ext in ("zip", "tar.gz")]
        rows.append(f"| {host} {arch} | {' | '.join(links)} |")
    files = sorted(hashes.keys() - {QA, SUMS}) if qa else [report, TABLE, MANIFEST, *PACKAGES, QA, SUMS]
    checks = "\n".join(f"{hashes[name]}  {name}" for name in files)
    details = (f"See the [release notes]({info['release']}) for the SHA-256 of this QA file and the checksum list."
               if qa else f"[QA report]({download}{QA}) · [Run the verification workflow]({repo}/actions/workflows/cuneiform-reproducibility.yml)")
    return f"""{HEADING}

[Verification run {run.rsplit('/', 1)[-1]}]({run}) rebuilt all {count} fonts from the GitHub source archives for [commit {commit[:7]}]({repo}/commit/{commit}). Each runner excluded precompiled fonts. **All {count * len(builds)} byte comparisons passed.**

| Platform | GitHub source ZIP | GitHub source tar.gz |
| --- | --- | --- |
{chr(10).join(rows)}

[Verification report (ZIP)]({download}{report}) · [Individual SHA-256 comparisons (TSV)]({download}{TABLE}) · [Font checksums]({download}{MANIFEST})

[Release checksums]({download}{SUMS}) · {details}

### SHA-256 for verified downloads

```text
{checks}
```"""


def write_documents(info, hashes, body, qa_text, output):
    """Hash the QA file before the checksum list. Only the release body can quote both."""
    def save(name, text):
        data = text.encode("utf-8")
        (output / name).write_bytes(data)
        hashes[name] = sha256(data).hexdigest()

    if not qa_text.strip():
        qa_text = f"# Sora Cuneiform {info['tag'].removeprefix('cuneiform-v')} QA\n"
    save(QA, replace_section(qa_text, section(info, hashes, qa=True), qa=True))
    save(SUMS, "".join(f"{hashes[n]}  {n}\n" for n in sorted(hashes) if n != SUMS))
    notes = replace_section(body, section(info, hashes, qa=False), qa=False)
    (output / NOTES).write_text(notes, encoding="utf-8")
