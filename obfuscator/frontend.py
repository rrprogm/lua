"""Luau source frontend using the official luau-ast JSON tool."""
import json
import os
import shutil
import subprocess


class FrontendError(RuntimeError):
    pass


def find_luau_ast(explicit=None):
    candidate = explicit or os.environ.get("LUAU_AST") or shutil.which("luau-ast")
    if candidate and not os.path.isfile(candidate):
        candidate = shutil.which(candidate)
    if not candidate:
        raise FrontendError(
            "luau-ast not found; set LUAU_AST or pass --luau-ast to the Luau 0.739+ binary"
        )
    if not os.path.isfile(candidate) or not os.access(candidate, os.X_OK):
        raise FrontendError("luau-ast is not executable: %s" % candidate)
    return candidate


def parse_file(path, explicit=None):
    exe = find_luau_ast(explicit)
    try:
        result = subprocess.run([exe, path], capture_output=True, check=False)
    except OSError as exc:
        raise FrontendError("could not run luau-ast: %s" % exc) from exc
    if result.returncode:
        message = result.stderr.decode("latin-1", "replace").strip()
        raise FrontendError("Luau parse failed: %s" % message)
    try:
        return json.loads(result.stdout.decode("latin-1"))["root"]
    except (ValueError, KeyError) as exc:
        raise FrontendError("luau-ast returned invalid JSON") from exc


def parse_text(text, explicit=None):
    import tempfile

    fd, path = tempfile.mkstemp(suffix=".lua")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(text.encode("utf-8"))
        return parse_file(path, explicit)
    finally:
        os.unlink(path)
