"""Read the one pinned MIT-licensed BIT-EIS data object as records, not as Python.

This is a narrow, data-only parser, not a general unpickler. It neither resolves
globals nor calls REDUCE functions. Reject any bytes other than the named data.
"""

import hashlib
import pickletools
import struct
from pathlib import Path

SHA = "44d9c185fc17d918df7d15ee26b36e1c2d5d962ff7daf6a4a93bc73324f1f9e6"
COMMIT = "86391c2a8bec9f64a256baef891c6585c69eab84"


def read_archive(path: Path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Expected the pinned BIT-EIS archive")
    stack, memo, mark = [], [], object()

    def unmark():
        n = len(stack) - 1
        while stack[n] is not mark:
            n -= 1
        entries = stack[n + 1 :]
        del stack[n:]
        return entries

    for op, value, at in pickletools.genops(raw):
        tag = op.name
        if tag in ("PROTO", "FRAME"):
            continue
        if tag in (
            "BINFLOAT",
            "BININT1",
            "BININT",
            "SHORT_BINUNICODE",
            "SHORT_BINBYTES",
            "BINBYTES",
            "NONE",
        ):
            stack.append(value)
        elif tag == "MARK":
            stack.append(mark)
        elif tag == "MEMOIZE":
            memo.append(stack[-1])
        elif tag == "BINGET":
            stack.append(memo[value])
        elif tag == "EMPTY_LIST":
            stack.append([])
        elif tag == "EMPTY_DICT":
            stack.append({})
        elif tag in ("NEWTRUE", "NEWFALSE"):
            stack.append(tag == "NEWTRUE")
        elif tag == "APPENDS":
            entries = unmark()
            stack[-1].extend(entries)
        elif tag == "SETITEMS":
            entries = unmark()
            stack[-1].update(zip(entries[::2], entries[1::2], strict=True))
        elif tag == "TUPLE":
            stack.append(tuple(unmark()))
        elif tag in ("TUPLE1", "TUPLE3"):
            n = int(tag[-1])
            stack[-n:] = [tuple(stack[-n:])]
        elif tag == "STACK_GLOBAL":
            pair = tuple(stack[-2:])
            if pair not in (
                ("numpy", "dtype"),
                ("numpy", "ndarray"),
                ("numpy.core.multiarray", "_reconstruct"),
            ):
                raise ValueError(pair)
            stack[-2:] = [pair[1]]
        elif tag == "REDUCE":
            kind, args = stack[-2:]
            if kind == "_reconstruct" and args[0] == "ndarray":
                stack[-2:] = [[]]
            elif kind == "dtype" and args[0] == "f8":
                stack[-2:] = ["double"]
            else:
                raise ValueError(kind)
        elif tag == "BUILD":
            state = stack.pop()
            if stack[-1] == "double" and state[1] == "<":
                continue
            ver, (n,), dtype, order, payload = state
            if not (ver == 1 and dtype == "double" and not order and len(payload) == 8 * n):
                raise ValueError("Not a 1D vector of doubles")
            stack[-1].extend(struct.unpack(f"<{n}d", payload))
        elif tag == "STOP":
            if len(stack) != 1:
                raise ValueError("Unexpected trailing content")
            return stack[0]
        else:
            raise ValueError(tag, at)
    raise ValueError("Missing STOP")


if __name__ == "__main__":
    import sys

    d = read_archive(Path(sys.argv[1]))
    print(d.keys(), d["eis"].keys())
    s = d["info"]
    for i, t in enumerate(s["cell_type"]):
        f = d["eis"]["frequency/Hz"][i]
        print(i, t, s["cell_serial"][i], len(f), len(f[0]), min(f[0]), max(f[0]))
