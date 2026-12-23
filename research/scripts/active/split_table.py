import re
import sys

path = sys.argv[1]
src = open(path, encoding="latin-1").read()

# find "return setmetatable({" and match the table braces
start = src.index("return setmetatable({") + len("return setmetatable(")
assert src[start] == "{"
depth = 0
i = start
in_str = None
in_comment = False
fields = []
field_start = start + 1
n = len(src)
while i < n:
    c = src[i]
    if in_comment:
        if c == "\n":
            in_comment = False
        i += 1
        continue
    if in_str:
        if c == "\\":
            i += 2
            continue
        if src.startswith(in_str, i):
            i += len(in_str)
            in_str = None
            continue
        i += 1
        continue
    # long string [==[ ... ]==]
    m = re.match(r"\[(=*)\[", src[i:])
    if m:
        eq = m.group(1)
        close = "]" + eq + "]"
        j = src.index(close, i + len(eq) + 2)
        i = j + len(close)
        continue
    if src.startswith("--", i):
        in_comment = True
        i += 2
        continue
    if c in "\"'":
        in_str = c
        i += 1
        continue
    if c == "{":
        depth += 1
    elif c == "}":
        depth -= 1
        if depth == 0:
            fields.append(src[field_start:i])
            break
    elif c == "," and depth == 1:
        fields.append(src[field_start:i])
        field_start = i + 1
    i += 1

print("total top-level fields:", len(fields))
kinds = {}
for f in fields:
    f = f.strip()
    if not f:
        continue
    m = re.match(r"\[(\d+)\]=(.*)", f, re.S)
    if m:
        key, val = m.group(1), m.group(2)
        if val.startswith("function"):
            kind = "numeric:function"
        elif re.match(r"^[A-Za-z_][\w.]*$", val):
            kind = "numeric:global"
        else:
            kind = "numeric:other"
        kinds.setdefault(kind, []).append((key, val[:60]))
        continue
    m = re.match(r"([A-Za-z_]\w*)=(.*)", f, re.S)
    if m:
        key, val = m.group(1), m.group(2)
        if val.startswith("function"):
            kind = "named:function"
        elif val.startswith("[==[") or val.startswith("[=[") or val.startswith("[["):
            kind = "named:longstring"
        elif re.match(r"^[\"']", val):
            kind = "named:string"
        elif re.match(r"^(true|false|nil|-?\d)", val):
            kind = "named:const"
        else:
            kind = "named:other"
        kinds.setdefault(kind, []).append((key, val[:60]))
        continue
    kinds.setdefault("other", []).append(("?", f[:60]))

for k, v in sorted(kinds.items()):
    print(k, len(v))

print("\n--- named functions ---")
for k, v in kinds.get("named:function", []):
    print(k, v)
print("\n--- named non-function ---")
for kind in ("named:longstring", "named:string", "named:const", "named:other", "other"):
    for k, v in kinds.get(kind, []):
        print(kind, k, v)
print("\n--- numeric functions ---")
for k, v in kinds.get("numeric:function", []):
    print(k, v)
