# CalHound Core command guide

CalHound reads flat binary files and reports what it found as JSON. Use a copy you have permission to inspect. Receipts can include original bytes, so keep them with the input files.

## Inspect a file

Run these commands from `src` with CPython 3.11 on Windows x64. Replace the filenames with paths to local files. If you installed the wheel, run the commands outside the checkout and omit `-S`.

```text
python -B -S -m calhound_core identity image.bin
python -B -S -m calhound_core inspect image.bin --offset 0 --width 16
python -B -S -m calhound_core runs image.bin --limit 5
python -B -S -m calhound_core compare image.bin --sibling other.bin
python -B -S -m calhound_core trace image.bin --trace reads.json
```

| Command | How to read the result |
| --- | --- |
| `identity` | File size and SHA-256 for the whole image. |
| `inspect` | A window of 1 to 32 bytes at the requested file offset. |
| `runs` | Strictly increasing or decreasing sequences of at least eight unsigned 16-bit words. Both byte orders and both alignments are checked. |
| `compare` | Contiguous differences at equal offsets in two files of the same length. |
| `trace` | Supplied reads whose raw bytes agree with the file. One mismatch rejects the trace. |

Offsets start at zero. The end is exclusive, so `--start 24 --end 26` selects two bytes. Identity requires the full file. Images can range from 1 byte to 8 MiB. JSON inputs are limited to 1 MiB. Use `--limit` from 1 to 100 to cap the returned leads. An empty list is valid. Rejected inputs return a nonzero exit status.

## Interpret a lead

Runs appear longest first. At equal length the lower offset comes first, then big-endian order. A change of direction shares one endpoint. Equal adjacent values break a run. If the cutoff splits a group of equal lengths, `ties` is true.

A difference is anchored when the 16 bytes on each side match in both files and the combined neighbors contain at least four distinct values. This local test cannot establish that the two files share the same layout.

## Supply a trace

Use a JSON object with integer `schema` set to 1, the lowercase `image_sha256` from the identity result and a `reads` array of 1 to 4,096 entries. Each entry has exactly three fields.

```json
{"pc": 100, "offset": 24, "raw": "1819"}
```

Here the reported program counter is 100 and the two bytes at file offset 24 must be `18 19`. The counter must be an unsigned 64-bit integer. Write 1 to 32 raw bytes as hexadecimal without spaces. Repeated spans group distinct counters. Core checks the bytes within the requested range. It cannot verify how a device address was translated into a file offset.

## Verify a receipt

Repeat the original command with `--verify receipt.json --trusted-code HEX`. Replace HEX with the SHA-256 of a separately reviewed copy of `src/calhound_core/core.py`. A digest supplied only by the receipt cannot establish trust.

In Python, call `run(data, operation, **options)` with bytes and an operation name. Pass the sibling as bytes or the trace as a parsed dictionary. Call `verify(receipt, trusted_code, data, operation, **options)` with the same inputs. The result checks reproduction under that module digest. It does not authenticate the producer, interpreter or package.

## Build and test

From the root of the source tree, run the following with CPython 3.11.9.

```text
python -I -B -S tests/test_development.py
python -I -B -S tests/test_receipts.py
python -I -B -S build_core.py
```

The build writes a wheel and a source archive to `dist`. In a fresh virtual environment, run `python -m pip install --no-index --no-deps` followed by the wheel path. Check `calhound-core --help` outside the checkout. Remove the package with `python -m pip uninstall calhound-core`.

Version 0.1.dev7 includes the author and dependency notices in the wheel. The module digest changed. Keep earlier receipts with the corresponding source version.

Maintained by LSxHunter (@dailycliche). See [credits](AUTHORS.md), [dependencies](THIRD_PARTY_NOTICES.md), [contributing](CONTRIBUTING.md) and [private reporting](SECURITY.md).

[Mozilla Public License 2.0](LICENSE) · [Notices](NOTICE.md)
