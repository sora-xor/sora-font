"""Share UTF-16 name strings without changing any name record."""

from struct import pack

from fontTools.ttLib.tables._n_a_m_e import table__n_a_m_e


class CompactNames(table__n_a_m_e):
    def compile(self, ttFont):
        # Each name record describes a byte span. For example, the PostScript
        # name is already present at the end of the unique identifier.
        records = sorted(self.names)
        if not all(record.getEncoding() == "utf_16_be" for record in records):
            return super().compile(ttFont)
        pool = bytearray()
        offsets = {}
        for value in sorted({record.toBytes() for record in records}, key=lambda s: (-len(s), s)):
            index = pool.find(value)
            while index >= 0 and index % 2:
                index = pool.find(value, index + 1)
            if index < 0:
                index = len(pool)
                pool.extend(value)
            offsets[value] = index
        data = bytearray(pack(">HHH", 0, len(records), 6 + 12 * len(records)))
        for record in records:
            value = record.toBytes()
            data.extend(pack(">6H", record.platformID, record.platEncID, record.langID,
                             record.nameID, len(value), offsets[value]))
        return bytes(data + pool)


def compact_names(font):
    """Use a shared string pool at the final sfnt serialization step."""
    table = CompactNames("name")
    table.names = font["name"].names
    font["name"] = table
