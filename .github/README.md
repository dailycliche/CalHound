# CalHound Core

Explore a binary file offline. CalHound Core can identify a file, inspect a byte range, rank ordered sequences, compare two equal-length files and check supplied read records against the bytes. Every operation returns a JSON observation you can reproduce locally.

**Development preview · Windows x64 · CPython 3.11 · MPL-2.0**

This repository contains the read-only Python core. It has no vehicle connection, firmware execution, writing or flashing capability. It cannot identify a calibration table from a pattern or establish whether an edit is safe. Performance on unseen vehicle files remains unqualified.

## Try it without a vehicle file

From the repository root, run the following with Python 3.11 on your path. The example uses the checkout directly and needs no installation, network or external files.

```text
python -I -B -S examples/quickstart.py
```

The example creates 64 bytes in memory and changes two bytes in a second copy. Look for one changed interval starting at 24 and ending just before 26. The matching neighbors give the interval an anchor. They cannot tell you what those bytes mean. The example also checks a supplied read and shows why a changed receipt fails verification.

## Inspect your own input

Use a copy you have permission to examine. From the repository root, enter the source directory and replace the example path with a local path.

```text
cd src
python -B -S -m calhound_core identity "sample.bin"
python -B -S -m calhound_core inspect "sample.bin" --offset 0 --width 8
```

The second command requires at least eight bytes. Offsets start at zero. The end of a range is excluded. Receipts can include previews of the original bytes, so keep them private along with any input files.

See the [package guide](../README.md) for all five commands, limits, receipt verification, tests and offline builds. The package guide describes the original private build of 0.1.dev6. This repository guide and example ship separately from the reproducible Python packages.

## Feedback

Share a small generated case, your Python version, the command and the result you expected. Keep vehicle files, proprietary definitions and identifying information out of reports. Follow the [contribution guide](../CONTRIBUTING.md) and [private reporting instructions](../SECURITY.md).

Maintained by LSxHunter (@dailycliche). See the [license](../LICENSE), [notices](../NOTICE.md) and [dependencies](../THIRD_PARTY_NOTICES.md).
