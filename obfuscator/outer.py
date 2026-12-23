"""Luraph outer payload encoding and its Luau decoder."""

PREFIX = b"LPH%"
DEFAULT_SUBTRACT = 38
DEFAULT_DIGIT_ORDER = (4, 1, 0, 3, 2)
MODULUS = 1 << 32


def _validate(subtract, digit_order):
    if not 0 <= subtract <= 171:
        raise ValueError("outer subtract must be between 0 and 171")
    if len(digit_order) != 5 or set(digit_order) != set(range(5)):
        raise ValueError("outer digit order must be a permutation of 0..4")


def encode_outer(data, subtract=DEFAULT_SUBTRACT, digit_order=DEFAULT_DIGIT_ORDER, pad=True):
    _validate(subtract, digit_order)
    if len(data) % 4:
        if not pad:
            raise ValueError("outer input must contain complete 32-bit words")
        data += b"\0" * (-len(data) % 4)
    out = bytearray()
    for offset in range(0, len(data), 4):
        word = int.from_bytes(data[offset:offset + 4], "little")
        digits = [0] * 5
        for index in range(4, -1, -1):
            digits[index] = word % 85
            word //= 85
        if word:
            raise ValueError("outer word does not fit in five base-85 digits")
        encoded = [0] * 5
        for sequence_index, digit_index in enumerate(digit_order):
            encoded[digit_index] = digits[sequence_index]
        out.extend(digit + subtract for digit in encoded)
    return bytes(out)


def decode_outer(data, subtract=DEFAULT_SUBTRACT, digit_order=DEFAULT_DIGIT_ORDER, length=None):
    _validate(subtract, digit_order)
    if len(data) % 5:
        raise ValueError("outer input must contain complete five-byte groups")
    out = bytearray()
    for offset in range(0, len(data), 5):
        digits = [value - subtract for value in data[offset:offset + 5]]
        if any(not 0 <= digit <= 84 for digit in digits):
            raise ValueError("outer digit is outside the base-85 range")
        word = 0
        for index in digit_order:
            word = (word * 85 + digits[index]) % MODULUS
        out.extend(word.to_bytes(4, "little"))
    if length is not None:
        if not 0 <= length <= len(out):
            raise ValueError("outer decoded length is out of range")
        return bytes(out[:length])
    return bytes(out)


def wrap_payload(data, subtract=DEFAULT_SUBTRACT, digit_order=DEFAULT_DIGIT_ORDER):
    return PREFIX + encode_outer(data, subtract, digit_order)


def lua_long_string(data):
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as error:
        raise ValueError("long-bracket payload must be ASCII") from error
    for count in range(32):
        equals = "=" * count
        closing = "]" + equals + "]"
        if (text + closing).find(closing) == len(text):
            return "[" + equals + "[" + text + closing
    raise ValueError("could not find a safe long-bracket delimiter")


def decoder_function(subtract=DEFAULT_SUBTRACT, digit_order=DEFAULT_DIGIT_ORDER):
    _validate(subtract, digit_order)
    lines = [
        "function(K,s)",
        "local data=string.sub(s,5)",
        "local out={}",
        "for p=1,#data,5 do",
    ]
    for index in range(5):
        lines.append("local d%d=string.byte(data,p+%d)-%d" % (index, index, subtract))
    lines.append("local word=0")
    for index in digit_order:
        lines.append("word=(word*85+d%d)%%%d" % (index, MODULUS))
    lines.extend([
        "local b0=word%256",
        "word=(word-b0)/256",
        "local b1=word%256",
        "word=(word-b1)/256",
        "local b2=word%256",
        "word=(word-b2)/256",
        "local b3=word%256",
        "out[#out+1]=string.char(b0,b1,b2,b3)",
        "end",
        "local decoded=table.concat(out)",
        "return string.sub(decoded,1,K.PayloadLength)",
        "end",
    ])
    return "\n".join(lines)
