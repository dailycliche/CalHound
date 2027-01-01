# CalHound Core

A binary comparison tells you where two files differ. CalHound also previews the changed bytes and checks whether a supplied read matches the file at the stated offset. Each command returns a JSON receipt you can verify offline.

## Two bytes, one change

Run the example from the repository root with Python 3.11. It uses 64 bytes generated in memory, so you can try it without a firmware file or any installed packages.

```text
python -I -B -S examples/quickstart.py
```

Look for the `compare` line. The example replaces `18 19` with `ff fe` at offsets 24 and 25. CalHound groups those bytes into a single interval, with an exclusive end of 26. The 16 bytes on each side match, and the surrounding pattern has enough variation to mark the interval as anchored.

The last line reads `Changed receipt rejected: receipt mismatch`. The example deliberately changes a count to show how verification catches a result that no longer matches the input.

## Working with a file

The [command guide](../README.md) covers inspection, ordered sequences, comparisons, read traces and receipt verification. Core runs locally on Windows x64 with CPython 3.11 and the standard library.

This read-only preview works with file offsets. A sequence of increasing values might be a useful lead, but it cannot tell you what a calibration controls. Core does not execute firmware, connect to a vehicle or write an image.

## Project

Maintained by [LSxHunter](https://github.com/dailycliche). See [credits](../AUTHORS.md), [contribution guidelines](../CONTRIBUTING.md) and [private reporting](../SECURITY.md).

[Mozilla Public License 2.0](../LICENSE) · [Notices](../NOTICE.md) · [Dependencies](../THIRD_PARTY_NOTICES.md)
