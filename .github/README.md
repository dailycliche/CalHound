# CalHound Core

Find where two binary files differ, inspect the changed bytes and check recorded reads against a local file. CalHound works offline and leaves the input files unchanged.

**In the example below, two adjacent edits form one changed range.** CalHound reports offsets 24 and 25 together. It also rejects a receipt after the example changes one result in it.

## Try it without a firmware file

From the repository root, run the example with CPython 3.11 on Windows x64. It needs no installed packages.

```text
python -I -B -S examples/quickstart.py
```

The [example](../examples/quickstart.py) generates 64 bytes with values from 0 through 63. It keeps the original as a control and changes two bytes in a copy.

| Look for | Expected result | Meaning |
| --- | --- | --- |
| `compare` | Start 24, end 26 | The end is excluded. Only offsets 24 and 25 changed. |
| `preview` and `sibling_preview` | `1819` and `fffe` | The original bytes were `18 19`. The copy contains `ff fe`. |
| `anchored` | `true` | The 16 bytes on each side match and contain enough distinct values to pass the local check. |
| Last line | `Changed receipt rejected: receipt mismatch` | Repeating the calculation detected a deliberately altered count. |

A receipt records the inputs and result of an operation. You can use it to check whether a calculation repeats. A matching receipt cannot establish who produced it or what the bytes control.

## What the tests cover

Version 0.1.dev7 matched the reference calculations on all 480 generated sequence searches and all 480 comparisons using the same 480 inputs. The checks cover both byte orders and include changes near the edges of a search range. These results describe the generated cases only. Performance on unseen vehicle files remains unmeasured.

See the [command guide and test results](../README.md) for the test design, limits and steps to repeat the checks. Core reads file offsets. It cannot execute firmware, connect to a vehicle or flash a controller.

## Project

Maintained by [LSxHunter](https://github.com/dailycliche). See [credits](../AUTHORS.md), [contribution guidelines](../CONTRIBUTING.md) and [private reporting](../SECURITY.md).

[Mozilla Public License 2.0](../LICENSE) · [Notices](../NOTICE.md) · [Dependencies](../THIRD_PARTY_NOTICES.md)
