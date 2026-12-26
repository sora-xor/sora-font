"""Encode the static TrueType faces reproducibly with the pinned WOFF2 writer."""

from io import BytesIO

import brotli
from fontTools.ttLib.woff2 import WOFF2Writer, pad


class StaticWriter(WOFF2Writer):
    def encode(self):
        # The pinned fontTools writer fixes the quality at 11. With identical
        # transformed bytes the native encoders can choose different streams
        # at that setting. Keep fontTools' normal transforms and checksums.
        self._normaliseGlyfAndLoca(padding=4)
        self._setHeadTransformFlag()
        self.totalSfntSize = self._calcSFNTChecksumsLengthsAndOffsets()
        data = brotli.compress(self._transformTables(), mode=brotli.MODE_FONT, quality=9)
        self.totalCompressedSize = len(data)
        self.length = self._calcTotalSize()
        self.majorVersion, self.minorVersion = self._getVersion()
        self.reserved = 0
        return pad(self._packTableDirectory() + data, size=4)


def encode_static(font):
    """Read the finalized TTF tables in tag order without touching the hinter."""
    tags = sorted(font.reader.keys())
    writer = StaticWriter(BytesIO(), len(tags))
    for tag in tags:
        writer[tag] = font.reader[tag]
    return writer.encode()
