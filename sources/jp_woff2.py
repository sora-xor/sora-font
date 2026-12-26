"""WOFF2 encoding and CSS generation for the optimized web distribution."""

from io import BytesIO
from itertools import groupby

import brotli
import uharfbuzz as hb
from fontTools.ttLib.woff2 import WOFF2FlavorData, WOFF2Writer, pad


class WebWriter(WOFF2Writer):
    """Encode HarfBuzz's packed tables directly, choosing a moderate Brotli effort."""

    def encode(self):
        # The pinned fontTools writer's close() always uses Brotli quality 11.
        # Reuse its directory, table handling and checksum logic without changing
        # the global encoder or reprocessing the TrueType outlines in Python.
        self._setHeadTransformFlag()
        self.totalSfntSize = self._calcSFNTChecksumsLengthsAndOffsets()
        data = brotli.compress(self._transformTables(), mode=brotli.MODE_FONT, quality=6)
        self.totalCompressedSize = len(data)
        self.length = self._calcTotalSize()
        self.majorVersion, self.minorVersion = self._getVersion()
        self.reserved = 0
        return pad(self._packTableDirectory() + data, size=4)


def encode(face):
    writer = WebWriter(BytesIO(), len(face.table_tags), flavorData=WOFF2FlavorData(transformedTables=set()))
    for tag in sorted(face.table_tags):
        writer[tag] = face.reference_table(tag).data
    return writer.encode()


def ranges(codes):
    """Coalesce consecutive Unicode scalars. Keep rare and common ranges disjoint."""
    for _, run in groupby(enumerate(sorted(codes)), lambda item: item[1] - item[0]):
        values = [cp for _, cp in run]
        first, last = values[0], values[-1]
        yield f"U+{first:X}" if first == last else f"U+{first:X}-{last:X}"


def face_rule(family, italic, filename, codes):
    return f"""@font-face {{
  font-family: "{family}";
  src: url("{filename}") format("woff2");
  font-weight: 100 800;
  font-style: {"italic" if italic else "normal"};
  font-display: swap;
  unicode-range: {','.join(ranges(codes))};
}}
"""


def subset_plan(face, codes):
    request = hb.SubsetInput()
    for items in (request.layout_feature_tag_set, request.name_id_set, request.name_lang_id_set):
        items.clear()
        items.invert()
    request.unicode_set.update(codes)
    request.flags = (hb.SubsetFlags.NOTDEF_OUTLINE | hb.SubsetFlags.GLYPH_NAMES |
                     hb.SubsetFlags.NO_BIDI_CLOSURE | hb.SubsetFlags.PASSTHROUGH_UNRECOGNIZED)
    return hb.SubsetPlan(face, request)
