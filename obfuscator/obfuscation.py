"""Source-level name randomization that preserves Lua token boundaries."""
import random
import string


STANDARD_GLOBALS = {
    "table", "string", "math", "bit32", "buffer", "unpack", "tonumber", "error", "rawset",
    "setmetatable", "getmetatable", "next", "select", "type", "typeof", "pcall", "xpcall", "print",
    "pairs", "ipairs", "require", "assert", "warn", "task", "coroutine", "game", "workspace", "script",
    "plugin", "Vector3", "Rect", "UDim2", "Enum",
}


NAMES = {
    "K", "P", "U", "S", "h", "s", "t", "i", "n", "p", "k", "v", "b", "c", "f", "r", "d", "e", "g", "m", "w", "x", "y", "z",
    "code", "const", "regs", "pc", "op", "call_results", "frames", "decoded", "plain", "text", "state", "pos", "count", "result",
    "constants", "lazy", "nonces", "params", "vararg", "depth", "reg_count", "data", "out", "value", "raw", "length", "seed", "tag",
    "cn", "hash", "next_state", "encrypted", "Oo",
}


def _fresh_names(seed, preserve=()):
    rng = random.Random(seed)
    used = set(NAMES) | set(preserve) | {
        "and", "break", "do", "else", "elseif", "end", "false", "for", "function", "if", "in", "local", "nil", "not", "or",
        "repeat", "return", "then", "true", "until", "while",
    }
    result = {}
    for name in sorted(NAMES):
        while True:
            candidate = "v_" + "".join(rng.choice(string.ascii_letters + string.digits) for _ in range(6))
            if candidate not in used:
                used.add(candidate)
                result[name] = candidate
                break
    return result


def randomize_identifiers(source, seed, preserve=()):
    preserve = set(preserve) | STANDARD_GLOBALS
    names = _fresh_names(seed, preserve)
    out = []
    i = 0
    length = len(source)
    while i < length:
        if source.startswith("--", i):
            end = source.find("\n", i)
            if end < 0:
                end = length
            out.append(source[i:end])
            i = end
            continue
        char = source[i]
        if char in ("'", '"'):
            quote = char
            start = i
            i += 1
            while i < length:
                if source[i] == "\\":
                    i += 2
                    continue
                if source[i] == quote:
                    i += 1
                    break
                i += 1
            out.append(source[start:i])
            continue
        if char == "[":
            cursor = i + 1
            while cursor < length and source[cursor] == "=":
                cursor += 1
            if cursor < length and source[cursor] == "[":
                equals = source[i + 1:cursor]
                closing = "]" + equals + "]"
                end = source.find(closing, cursor + 1)
                end = length if end < 0 else end + len(closing)
                out.append(source[i:end])
                i = end
                continue
        if char.isalpha() or char == "_":
            end = i + 1
            while end < length and (source[end].isalnum() or source[end] == "_"):
                end += 1
            word = source[i:end]
            previous = i - 1
            while previous >= 0 and source[previous].isspace():
                previous -= 1
            property_access = (
                previous >= 0
                and source[previous] == "."
                and (previous == 0 or source[previous - 1] != ".")
                and (previous + 1 >= length or source[previous + 1] != ".")
            )
            if property_access:
                out.append(word)
            elif word in preserve:
                out.append(word)
            else:
                out.append(names.get(word, word))
            i = end
            continue
        out.append(char)
        i += 1
    return "".join(out)
