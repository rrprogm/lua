"""Recovered Luraph archive headers and independent block transforms."""

from dataclasses import dataclass

BINARY_TAG = 0x3F
STRING_TAG = 0xB8
STANDARD_GROUP_ORDER = None
READER_GROUP_ORDERS = {
    1: (0,),
    2: (0, 1),
    3: (0, 2, 1),
    4: (3, 1, 0, 2),
}
DEFAULT_GROUP_ORDER = "reader"
WIDE_GROUP_ORDER = READER_GROUP_ORDERS[3]


@dataclass(frozen=True)
class ArchiveHeader:
    tag: int
    length: int
    data_offset: int

    @property
    def kind(self):
        if self.tag == BINARY_TAG:
            return "binary"
        if self.tag == STRING_TAG:
            return "string"
        raise ValueError("unknown archive entry tag %d" % self.tag)


def _groups(value):
    groups = []
    while value >= 128:
        groups.append(value & 127)
        value >>= 7
    groups.append(value)
    return list(reversed(groups))


def _resolve_order(groups, group_order):
    if group_order == "reader":
        if len(groups) not in READER_GROUP_ORDERS:
            raise ValueError("reader varint supports at most four bytes")
        return READER_GROUP_ORDERS[len(groups)]
    return group_order


def _order(groups, group_order):
    group_order = _resolve_order(groups, group_order)
    if group_order is None:
        return groups
    if len(group_order) != len(groups) or set(group_order) != set(range(len(groups))):
        raise ValueError("group order does not match varint width")
    return [groups[index] for index in group_order]


def put_archive_varint(value, group_order=DEFAULT_GROUP_ORDER):
    if not isinstance(value, int) or value < 0:
        raise ValueError("archive varint requires a nonnegative integer")
    groups = _order(_groups(value), group_order)
    return bytes(
        group | (0x80 if index + 1 < len(groups) else 0)
        for index, group in enumerate(groups)
    )


def get_archive_varint(data, offset=0, group_order=DEFAULT_GROUP_ORDER):
    groups = []
    while True:
        if offset >= len(data):
            raise ValueError("truncated archive varint")
        if len(groups) >= 10:
            raise ValueError("archive varint is too large")
        byte = data[offset]
        offset += 1
        groups.append(byte & 127)
        if byte < 128:
            break
    group_order = _resolve_order(groups, group_order)
    if group_order is not None:
        if len(group_order) != len(groups) or set(group_order) != set(range(len(groups))):
            raise ValueError("group order does not match varint width")
        natural = [0] * len(groups)
        for transmitted_index, natural_index in enumerate(group_order):
            natural[natural_index] = groups[transmitted_index]
        groups = natural
    value = 0
    for group in groups:
        value = (value << 7) | group
    if value >= 1 << 63:
        raise ValueError("archive varint is too large")
    return value, offset


def read_archive_header(data, offset=0, expected_length=None, group_order=DEFAULT_GROUP_ORDER):
    if offset >= len(data):
        raise ValueError("truncated archive header")
    tag = data[offset]
    if tag not in (BINARY_TAG, STRING_TAG):
        raise ValueError("unknown archive entry tag %d" % tag)
    length, data_offset = get_archive_varint(data, offset + 1, group_order)
    if expected_length is not None and length != expected_length:
        raise ValueError("archive entry length does not match header")
    return ArchiveHeader(tag, length, data_offset)


def crypt_block(data, key, c0, y):
    if not all(isinstance(value, int) and 0 <= value <= 255 for value in (key, c0, y)):
        raise ValueError("archive block parameters must be bytes")
    state = c0
    out = bytearray()
    for byte in data:
        state = (15 + 133 * state) & 255
        out.append(byte ^ key ^ state ^ y)
    return bytes(out)


def decode_entry(data, header, key, c0, y):
    end = header.data_offset + header.length
    if end > len(data):
        raise ValueError("truncated archive entry")
    return header.kind, crypt_block(data[header.data_offset:end], key, c0, y)


def encode_entry(plain, tag, key, c0, y, group_order=DEFAULT_GROUP_ORDER):
    if tag not in (BINARY_TAG, STRING_TAG):
        raise ValueError("unknown archive entry tag %d" % tag)
    header = bytes((tag,)) + put_archive_varint(len(plain), group_order)
    return header + crypt_block(plain, key, c0, y)
