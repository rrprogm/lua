"""Binary payload serialization and the Luraph-shaped byte stream."""

PREFIX = b"LPH:"
NUMERIC_CODE_TAG = 0x7FFFFFFF
TAG_NIL = 0
TAG_NUMBER = 1
TAG_STRING = 2
TAG_TRUE = 3
TAG_FALSE = 4
TAG_LAZY_STRING = 5


def put_varint(value):
    if value < 0:
        raise ValueError("varint requires a nonnegative integer")
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def get_varint(data, offset=0):
    value = 0
    factor = 1
    while True:
        if offset >= len(data):
            raise ValueError("truncated varint")
        byte = data[offset]
        offset += 1
        value += (byte & 127) * factor
        if byte < 128:
            return value, offset
        factor *= 128
        if factor > 1 << 63:
            raise ValueError("varint is too large")


def _number(value):
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("non-finite numbers are not supported")
    return repr(value).encode("ascii")


def _serialize_numeric(proto, out):
    image = proto.numeric
    length = len(image["q"])
    out += put_varint(NUMERIC_CODE_TAG)
    out += put_varint(image["mode"])
    out += put_varint(image["entry"])
    out += put_varint(length)
    for name in ("L", "K", "q", "o"):
        if len(image[name]) != length:
            raise ValueError("numeric VM arrays have different lengths")
        for value in image[name]:
            out += put_varint(value)


def serialize_program(program, lazy_strings=False):
    out = bytearray(put_varint(len(program.protos)))
    for proto in program.protos:
        if proto is None:
            raise ValueError("cannot serialize an incomplete prototype")
        if proto.numeric:
            _serialize_numeric(proto, out)
        else:
            code = [value for ins in proto.instructions for value in ins.values()]
            out += put_varint(len(code))
            for value in code:
                out += put_varint(value)
        out += put_varint(len(proto.constants))
        for constant_index, value in enumerate(proto.constants, 1):
            if value is None:
                out.append(TAG_NIL)
            elif isinstance(value, bool):
                out.append(TAG_TRUE if value else TAG_FALSE)
            elif isinstance(value, (int, float)):
                out.append(TAG_NUMBER)
                encoded = _number(value)
                out += put_varint(len(encoded))
                out += encoded
            elif isinstance(value, str):
                encoded = value.encode("utf-8")
                if lazy_strings:
                    seed = (constant_index * 37) % 255 + 1
                    out.append(TAG_LAZY_STRING)
                    out.append(seed)
                    out += put_varint(len(encoded))
                    out += crypt(encoded, seed)
                else:
                    out.append(TAG_STRING)
                    out += put_varint(len(encoded))
                    out += encoded
            else:
                raise ValueError("unsupported constant %r" % (value,))
        out += put_varint(proto.params)
        out.append(1 if proto.vararg else 0)
        out += put_varint(proto.depth)
        out += put_varint(proto.reg_count)
    return bytes(out)


def crypt(data, seed):
    if not 0 < seed < 65536:
        raise ValueError("seed must be between 1 and 65535")
    state = seed
    out = bytearray()
    for byte in data:
        state = (state * 257 + 101) % 65536
        out.append((byte + (state & 255)) & 255)
    return bytes(out)


def decrypt(data, seed):
    if not 0 < seed < 65536:
        raise ValueError("seed must be between 1 and 65535")
    state = seed
    out = bytearray()
    for byte in data:
        state = (state * 257 + 101) % 65536
        out.append((byte - (state & 255)) & 255)
    return bytes(out)


def encrypt_payload(program, seed=0x4C50, lazy_strings=False):
    plain = serialize_program(program, lazy_strings=lazy_strings)
    seed_bytes = bytes((seed >> 8, seed & 255))
    return PREFIX + seed_bytes + crypt(plain, seed)


def payload_checksum(data):
    value = 5381
    for byte in data:
        value = (value * 33 + byte) % 2147483647
    return value


def lua_bytes(data):
    return '"' + "".join("\\%03d" % byte for byte in data) + '"'


def lua_payload(data):
    if not data.startswith(PREFIX):
        raise ValueError("invalid LPH payload")
    return '"LPH:' + "".join("\\%03d" % byte for byte in data[4:]) + '"'


def decode_payload(data):
    if not data.startswith(PREFIX) or len(data) < 6:
        raise ValueError("invalid LPH payload")
    seed = (data[4] << 8) | data[5]
    plain = decrypt(data[6:], seed)
    offset = 0
    count, offset = get_varint(plain, offset)
    protos = []
    for _ in range(count):
        code_count, offset = get_varint(plain, offset)
        numeric = None
        if code_count == NUMERIC_CODE_TAG:
            mode, offset = get_varint(plain, offset)
            entry, offset = get_varint(plain, offset)
            length, offset = get_varint(plain, offset)
            numeric = {"mode": mode, "entry": entry}
            for name in ("L", "K", "q", "o"):
                values = []
                for _ in range(length):
                    value, offset = get_varint(plain, offset)
                    values.append(value)
                numeric[name] = values
            code = numeric["q"]
        else:
            code = []
            for _ in range(code_count):
                value, offset = get_varint(plain, offset)
                code.append(value)
        const_count, offset = get_varint(plain, offset)
        constants = []
        for _ in range(const_count):
            tag = plain[offset]
            offset += 1
            if tag == TAG_NIL:
                constants.append(None)
            elif tag == TAG_TRUE:
                constants.append(True)
            elif tag == TAG_FALSE:
                constants.append(False)
            elif tag in (TAG_NUMBER, TAG_STRING):
                length, offset = get_varint(plain, offset)
                raw = plain[offset:offset + length]
                if len(raw) != length:
                    raise ValueError("truncated constant")
                offset += length
                if tag == TAG_NUMBER:
                    constants.append(float(raw.decode("ascii")))
                else:
                    constants.append(raw.decode("utf-8"))
            elif tag == TAG_LAZY_STRING:
                string_seed = plain[offset]
                offset += 1
                length, offset = get_varint(plain, offset)
                raw = plain[offset:offset + length]
                if len(raw) != length:
                    raise ValueError("truncated lazy string")
                offset += length
                constants.append(decrypt(raw, string_seed).decode("utf-8"))
            else:
                raise ValueError("unknown constant tag %d" % tag)
        params, offset = get_varint(plain, offset)
        vararg = bool(plain[offset])
        offset += 1
        depth, offset = get_varint(plain, offset)
        reg_count, offset = get_varint(plain, offset)
        decoded = {
            "code": code,
            "constants": constants,
            "params": params,
            "vararg": vararg,
            "depth": depth,
            "reg_count": reg_count,
        }
        if numeric is not None:
            decoded["numeric"] = numeric
        else:
            instructions = [code[i:i + 4] for i in range(0, len(code), 4)]
            if any(len(ins) != 4 for ins in instructions):
                raise ValueError("partial instruction in payload")
        protos.append(decoded)
    if offset != len(plain):
        raise ValueError("trailing payload data")
    return protos
