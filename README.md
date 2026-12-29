# CalHound Core • offline development preview

Bring a local flat image that you have permission to examine. Work on a copy. Requires CPython 3.11, tested on Windows x64, no runtime dependencies. This private source preview also supports an offline wheel build. Run the following from src with Python on PATH. The commands read the file and print JSON. Replace the example filenames with local inputs.

~~~text
python -B -S -m calhound_core identity image.bin
python -B -S -m calhound_core inspect image.bin --offset 0 --width 16
python -B -S -m calhound_core runs image.bin --limit 5
python -B -S -m calhound_core compare image.bin --sibling other.bin
python -B -S -m calhound_core trace image.bin --trace reads.json
~~~

Identity reports length and SHA256. Inspection reads 1–32 bytes. Runs searches both byte orders at even and odd alignments for strictly increasing or decreasing sequences of eight or more unsigned 16-bit words. Longest sequences appear first. Equal lengths sort by offset then big-endian first. A turn shares one endpoint. A flat step breaks a run. A tie across the shortlist boundary sets ties to true. Comparison reports contiguous differences at equal offsets in equal-length files. Anchored means 16 unchanged bytes on either side with at least four distinct values in those combined neighbors. It cannot establish alignment or kinship.

A trace file is a JSON object containing schema (integer 1), image_sha256 (lowercase hex), and reads (1–4096 objects). Each read has only pc (unsigned 64-bit integer), offset (integer) and raw (1–32 bytes as hex without spaces). Every supplied byte must match inside the requested range. Exact repeated spans combine distinct PCs. Addresses and translation are supplied assumptions. No firmware is executed.

Offsets are zero based, with the end excluded. Optional --start and --end restrict the region. Identity needs the full image. --limit takes 1–100. Images must contain 1 byte to 8 MiB, JSON at most 1 MiB. Errors give a nonzero status. An empty lead list is valid. A lead is a structural observation. Never infer calibration meaning or safe editing from it. Treat returned bytes and hashes as private.

For Python use run(data, operation, **options) with bytes and a string operation. Supply sibling as bytes or trace as a parsed dictionary. To check a receipt, call verify(receipt, trusted_code, data, operation, **options) or repeat the original command with --verify receipt.json --trusted-code HEX. Obtain the module SHA256 independently from the reviewed source. Use a trusted interpreter, import path and source tree. Review the environment separately. Verification checks exact reproduction of the record and returns its summary. It cannot authenticate the producer or certify the installation.

Run python -I -B -S tests/test_development.py and python -I -B -S tests/test_receipts.py from the project root. The latter creates temporary synthetic inputs in the configured scratch directory. These are development checks only.


## Reproducible local build

Use CPython 3.11.9. From the root run python -I -B -S build_core.py to create a wheel and source archive in dist. Install the wheel in a fresh local virtual environment with python -m pip install --no-index --no-deps followed by its path. Use calhound-core or python -m calhound_core from outside the source tree. The installed module exposes the same five operations. Run calhound-core --help to check resolution. Use python -m pip uninstall calhound-core to remove it. See NOTICE.md and CONTRIBUTING.md. Only Windows x64 has been exercised.

This development revision rejects conflicting evidence options before opening input files. The observation version and code pin identify src/calhound_core/core.py. Validate the complete archive separately. The module pin does not cover packaging or the interpreter.

## License and contributions

Maintained by LSxHunter (@dailycliche). This private development snapshot uses the [Mozilla Public License 2.0](LICENSE). See [credits](AUTHORS.md), [notices](NOTICE.md), [dependencies](THIRD_PARTY_NOTICES.md), [contributing](CONTRIBUTING.md) and [reporting concerns](SECURITY.md). No physical validation or public release is implied.
