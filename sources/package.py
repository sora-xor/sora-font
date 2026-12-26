"""Write reproducible release archives with a fixed timestamp and file mode."""

import os
import time
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

STAMP = time.gmtime(int(os.environ.get("SOURCE_DATE_EPOCH", "1798243200")))[:6]


def archive(path, entries):
    with ZipFile(path, "w") as z:
        for target, data in sorted(entries.items()):
            info = ZipInfo(target, STAMP)
            info.external_attr = 0o100644 << 16
            z.writestr(info, data if isinstance(data, bytes) else data.read_bytes(),
                       compress_type=ZIP_DEFLATED, compresslevel=9)
    print(f"Created {path}")
