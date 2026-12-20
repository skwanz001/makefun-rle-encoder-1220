# Fastest run-length encoder.
#
# Strategy, in one idea: never loop over letters or runs in Python.
# Every step below is a single C-level pass over the whole line
# (big-int arithmetic, bytes.translate, bytes.split, map with a
# builtin), so a 900,000-letter line costs a handful of linear
# scans instead of ~200,000 iterations of a Python loop.
#
# 1. Boundary mask.  Reading the line as a little-endian integer x,
#    byte i of x ^ (x >> 8) is d[i] ^ d[i+1] (and d[-1] for the last
#    byte), which is zero exactly where a run continues.  Translating
#    zero -> 0 and anything else -> 1 gives a mask with 1 at the last
#    letter of every run and 0 elsewhere.
# 2. Run lengths.  Splitting the mask on b"\x01" leaves one chunk of
#    zeros per run, whose length is run_length - 1, so
#    bytes(map(len, chunks)) is every count-minus-one as one byte
#    (the map/bytes loop runs in C).  A translation table turns
#    those into the digit bytes '1'..'9', with '?' as a placeholder
#    for counts of 10 or more, patched in step 4.
# 3. Run letters.  mask_int * 255 expands each mask 1 to a 0xFF byte
#    (no carries: 255 fits in one byte), so x & (mask_int * 255)
#    keeps only the last letter of each run and zeroes the rest;
#    deleting the zero bytes compacts that to the run letters.
#    Interleaving letters and digits is two strided slice writes.
# 4. Long runs.  A second translation marks counts >= 10; splitting
#    that marker gives the gaps between long runs, so the patch loop
#    runs once per long run only, splicing the real decimal count
#    over its placeholder digit.  Runs over 256 letters overflow the
#    one-byte counts, so those take an array('I') detour that keeps
#    the full count for the same splicing step.
# Two shapes short-circuit before all that: a line of one repeated
# letter, and a line where every run has length 1 (no zero in the
# mask), which is just the line interleaved with '1's.
from os import environ, listdir

# Translation tables, built with C-level repetition rather than a
# 256-iteration generator: mask (0 -> 0, else 1), digit for a
# count-minus-one byte (0..8 -> '1'..'9', else '?'), and the
# long-run marker (count-minus-one >= 9 -> 1, else 0).
MASK = b"\x00" + b"\x01" * 255
DIGIT = bytes(range(49, 58)) + b"?" * 247
LONG = b"\x00" * 9 + b"\x01" * 247


def encode(d):
    n = len(d)
    if n == 0:
        return b""
    # One run (letter + total length).  The count() scan is gated on
    # the first, middle and last letters matching, so ordinary lines
    # do not pay for a scan that only this shape can win.
    if d[:1] == d[-1:] == d[n // 2:n // 2 + 1] and d.count(d[:1]) == n:
        return d[:1] + str(n).encode()
    x = int.from_bytes(d, "little")
    mask = (x ^ (x >> 8)).to_bytes(n, "little").translate(MASK)
    if b"\x00" not in mask:  # every run has length 1
        base = bytearray(2 * n)
        base[::2] = d
        base[1::2] = b"1" * n
        return bytes(base)
    chunks = mask.split(b"\x01")
    letters = (x & (int.from_bytes(mask, "little") * 255)).to_bytes(
        n, "little"
    ).translate(None, b"\x00")
    r = len(letters)
    try:
        counts = bytes(map(len, chunks))  # count-1 per run, + trailing 0
    except ValueError:
        counts = None  # some run is longer than 256 letters
    if counts is not None:
        base = bytearray(2 * r)
        base[::2] = letters
        base[1::2] = memoryview(counts.translate(DIGIT))[:r]
        marker = counts.translate(LONG)
        if b"\x01" not in marker:
            return bytes(base)
        gaps = marker.split(b"\x01")
        parts = []
        prev = 0
        idx = -1
        if len(gaps) > 300:  # many long runs: table beats str() each time
            table = [str(i).encode() for i in range(257)]
            for gap in gaps[:-1]:
                idx += len(gap) + 1
                parts.append(base[prev:2 * idx + 1])
                parts.append(table[counts[idx] + 1])
                prev = 2 * idx + 2
        else:
            for gap in gaps[:-1]:
                idx += len(gap) + 1
                parts.append(base[prev:2 * idx + 1])
                parts.append(str(counts[idx] + 1).encode())
                prev = 2 * idx + 2
        parts.append(base[prev:])
        return b"".join(parts)
    # Rare path: at least one run over 256 letters.  Keep counts in
    # a C array of 32-bit ints; its low bytes still give the digit
    # placeholders, and a long run is one whose low byte is >= 9 or
    # whose higher bytes are nonzero.
    from array import array

    arr = array("I", map(len, chunks))
    del arr[r:]
    raw = arr.tobytes()
    low = raw[::4]
    base = bytearray(2 * r)
    base[::2] = letters
    base[1::2] = low.translate(DIGIT)
    high = (
        int.from_bytes(raw[1::4].translate(MASK), "little")
        | int.from_bytes(raw[2::4].translate(MASK), "little")
        | int.from_bytes(raw[3::4].translate(MASK), "little")
    )
    marker = (int.from_bytes(low.translate(LONG), "little") | high).to_bytes(
        r, "little"
    )
    gaps = marker.split(b"\x01")
    parts = []
    prev = 0
    idx = -1
    for gap in gaps[:-1]:
        idx += len(gap) + 1
        parts.append(base[prev:2 * idx + 1])
        parts.append(str(arr[idx] + 1).encode())
        prev = 2 * idx + 2
    parts.append(base[prev:])
    return b"".join(parts)


# The harness mounts one case file in the input directory and wants
# the answer under the same id in the output directory; grade-local
# passes those directories through the environment instead.
in_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
out_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
name = listdir(in_dir)[0]
data = open(in_dir + "/" + name, "rb").read()
if data and data[-1] < 97:  # strip LF / CRLF, never count it as a run
    data = data.rstrip(b"\r\n")
out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
open(out_dir + "/" + out_name, "wb").write(encode(data))
