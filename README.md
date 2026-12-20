# Fastest Run-Length Encoder

[![make.fun](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/skwanz001/makefun-rle-encoder-1220/rank.svg)](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/skwanz001/makefun-rle-encoder-1220/reward.svg)](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Entry for the make.fun bounty [Fastest Run-Length Encoder](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58): `main.py` (Python 3.13, standard library only) reads the one input file in `/input` (or `$MAKEFUN_INPUT_DIR`) and writes its run-length encoding — `aaabbc` becomes `a3b2c1` — to the matching file in `/output` (or `$MAKEFUN_OUTPUT_DIR`).

Instead of looping over letters or runs in Python, it makes a handful of C-level passes over the line: a big-int XOR builds a run-boundary mask, `bytes.split` plus `map(len, ...)` yields every run length, a masked big-int AND compacts the run letters, and strided slice writes interleave letters and digits. Runs of 10 or more are spliced in afterwards, once per long run.
