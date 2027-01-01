# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Read-only byte discovery. File offsets are zero based and ends are exclusive."""

import argparse
import hashlib
import heapq
import struct
import json
import re
from pathlib import Path

VERSION = "0.1.dev7"
MAX_IMAGE = 8 * 1024 * 1024
MAX_JSON = 1024 * 1024
OPERATIONS = ("identity", "inspect", "trace", "runs", "compare")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "invalid integer or bounds")
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


_LOADED_SOURCE = digest(Path(__file__).read_bytes())


def code_hash():
    require(digest(Path(__file__).read_bytes()) == _LOADED_SOURCE, "module changed since import")
    return _LOADED_SOURCE


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fields(obj, names):
    require(
        type(obj) is dict and set(obj) == set(names) and all(type(k) is str for k in obj),
        "unexpected or missing fields",
    )


def identify(data):
    require(type(data) is bytes and 0 < len(data) <= MAX_IMAGE, "invalid image")
    return {"size": len(data), "sha256": digest(data)}


def project(trace, data, image_hash, start, end):
    fields(trace, ("schema", "image_sha256", "reads"))
    integer(trace["schema"], 1, 1)
    require(
        type(trace["image_sha256"]) is str and trace["image_sha256"] == image_hash,
        "trace does not match primary",
    )
    events = trace["reads"]
    require(type(events) is list and 1 <= len(events) <= 4096, "invalid read count")
    spans = {}
    for event in events:
        fields(event, ("pc", "offset", "raw"))
        pc = integer(event["pc"], 0, 2**64 - 1)
        pos = integer(event["offset"], start, end - 1)
        raw = event["raw"]
        require(
            type(raw) is str and re.fullmatch(r"(?:[0-9a-fA-F]{2}){1,32}", raw),
            "invalid read encoding",
        )
        blob = bytes.fromhex(raw)
        stop = pos + len(blob)
        require(stop <= end and data[pos:stop] == blob, "read mismatch")
        spans.setdefault((pos, stop), set()).add(pc)
    return [
        {"start": a, "end": b, "pcs": sorted(spans[a, b]), "reason": "supplied read matches bytes"}
        for a, b in sorted(spans)
    ]


def ordered_sequences(data, start, end):
    """Yield maximal strict runs. A turn shares its pivot with the next run."""
    view = memoryview(data)
    for order, fmt in (("big", ">H"), ("little", "<H")):
        for first in (start, start + 1):
            stop = end - (end - first) % 2
            if stop - first < 16:
                continue
            words = struct.iter_unpack(fmt, view[first:stop])
            (previous,) = next(words)
            begin = first
            direction = 0
            for index, (word,) in enumerate(words, 1):
                step = (word > previous) - (word < previous)
                if step != direction:
                    pos = first + 2 * index
                    if direction and pos - begin >= 16:
                        yield begin, pos, order, direction
                    begin = pos - 2
                    direction = step
                previous = word
            if direction and stop - begin >= 16:
                yield begin, stop, order, direction


def rank_runs(data, start, end, limit):
    # One extra result detects ties across the display boundary.
    best = []
    count = 0
    for a, b, order, sign in ordered_sequences(data, start, end):
        count += 1
        key = ((b - a) // 2, -a, order == "big", sign)
        if len(best) <= limit:
            heapq.heappush(best, key)
        elif key > best[0]:
            heapq.heapreplace(best, key)
    best.sort(reverse=True)
    tied = count > limit and best[limit][0] == best[limit - 1][0]
    leads = [
        dict(
            start=-pos,
            end=2 * size - pos,
            words=size,
            order="big" if big else "little",
            direction="increasing" if sign > 0 else "decreasing",
            reason="strict unsigned 16-bit run",
        )
        for size, pos, big, sign in best[:limit]
    ]
    return count, leads, tied


def compare(data, other, start, end, limit):
    total = 0
    leads = []
    pos = start
    while pos < end:
        if data[pos] == other[pos]:
            pos += 1
            continue
        a = pos
        while pos < end and data[pos] != other[pos]:
            pos += 1
        total += 1
        if total > limit:
            continue
        anchored = False
        if a - start >= 16 and end - pos >= 16:
            context = data[a - 16 : a] + data[pos : pos + 16]
            anchored = (
                context == other[a - 16 : a] + other[pos : pos + 16] and len(set(context)) >= 4
            )
        leads.append(
            dict(
                start=a,
                end=pos,
                anchored=anchored,
                sibling_preview=other[a : min(pos, a + 32)].hex(),
                reason="unequal bytes at equal offsets",
            )
        )
    return total, leads


def run(
    data,
    operation,
    *,
    sibling=None,
    trace=None,
    offset=None,
    width=None,
    start=0,
    end=None,
    limit=5,
):
    """Return structural observations only. Never infer an address map."""
    primary = identify(data)
    require(type(operation) is str and operation in OPERATIONS, "unsupported operation")
    require((trace is not None) == (operation == "trace"), "incompatible trace")
    require((sibling is not None) == (operation == "compare"), "incompatible sibling")
    if operation != "inspect":
        require(offset is None and width is None, "incompatible inspection")
    integer(limit, 1, 100)
    integer(start, 0, len(data) - 1)
    end = integer(len(data) if end is None else end, start + 1, len(data))
    leads = []
    total = 0
    tied = False
    secondary = evidence = None
    checked = ["primary digest", "bounds"]
    supplied = []
    if operation == "identity":
        require(start == 0 and end == len(data), "identity requires full image")
    elif operation == "inspect":
        integer(width, 1, 32)
        integer(offset, start, end - width)
        leads = [dict(start=offset, end=offset + width, reason="requested window")]
        total = 1
    elif operation == "trace":
        spans = project(trace, data, primary["sha256"], start, end)
        total = len(spans)
        leads = spans[:limit]
        evidence = digest(canonical(trace))
        supplied = ["pc", "file offset translation"]
        checked.append("all supplied bytes")
    elif operation == "runs":
        total, leads, tied = rank_runs(data, start, end, limit)
    elif operation == "compare":
        secondary = identify(sibling)
        require(len(data) == len(sibling), "unequal lengths")
        checked.append("equal file length")
        total, leads = compare(data, sibling, start, end, limit)
    for item in leads:
        a = item["start"]
        item["preview"] = data[a : min(item["end"], a + 32)].hex()
    return dict(
        schema=1,
        version=VERSION,
        code_sha256=code_hash(),
        operation=operation,
        mode="supplied-trace" if trace is not None else "generic",
        provider=None,
        family=None,
        primary=primary,
        sibling=secondary,
        region=[start, end],
        arguments=dict(limit=limit, offset=offset, width=width),
        supplied=supplied,
        checked=checked,
        trace_sha256=evidence,
        total=total,
        truncated=total > limit,
        ties=tied,
        leads=leads,
        physical_meaning="unresolved",
        normal_reachability="unresolved",
    )


def same_json(actual, expected):
    """Match the JSON data model without Python numeric coercion."""
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return (
            all(type(k) is str for k in actual)
            and actual.keys() == expected.keys()
            and all(same_json(actual[k], v) for k, v in expected.items())
        )
    if type(expected) is list:
        return len(actual) == len(expected) and all(
            same_json(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def verify(receipt, trusted_code, data, operation, **options):
    """Compare with a fresh observation under a separately trusted code pin."""
    require(type(trusted_code) is str and trusted_code == code_hash(), "untrusted code")
    require(type(receipt) is dict, "receipt object required")
    expected = run(data, operation, **options)
    require(same_json(receipt, expected), "receipt mismatch")
    return {k: v for k, v in expected.items() if k != "leads"}


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), "duplicate key or option")
    return obj


def load_file(path, maximum):
    p = Path(path)
    require(p.is_file(), "regular file required")
    with p.open("rb") as stream:
        data = stream.read(maximum + 1)
    require(0 < len(data) <= maximum, "invalid file length")
    return data


def document(path):
    value = json.loads(load_file(path, MAX_JSON).decode("utf-8"), object_pairs_hook=unique)
    require(type(value) is dict, "JSON object required")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=OPERATIONS)
    parser.add_argument("image")
    for name in ("sibling", "trace", "verify", "trusted-code"):
        parser.add_argument("--" + name, action="append")
    for name in ("offset", "width", "limit", "start", "end"):
        parser.add_argument("--" + name, type=int, action="append")
    args = vars(parser.parse_args(argv))
    operation = args.pop("operation")
    image = args.pop("image")
    try:
        require(all(v is None or len(v) == 1 for v in args.values()), "duplicate option")
        opts = {k: v[0] for k, v in args.items() if v is not None}
        receipt = opts.pop("verify", None)
        pin = opts.pop("trusted_code", None)
        require((pin is None) == (receipt is None), "verification requires receipt and pin")
        # Reject incompatible evidence before opening any user-supplied path.
        required = {
            "inspect": {"offset", "width"},
            "trace": {"trace"},
            "compare": {"sibling"},
            "identity": set(),
            "runs": set(),
        }
        selected = opts.keys() & {"offset", "width", "trace", "sibling"}
        require(selected == required[operation], "incompatible or missing evidence options")
        if "sibling" in opts:
            opts["sibling"] = load_file(opts["sibling"], MAX_IMAGE)
        if "trace" in opts:
            opts["trace"] = document(opts["trace"])
        data = load_file(image, MAX_IMAGE)
        result = (
            run(data, operation, **opts)
            if receipt is None
            else verify(document(receipt), pin, data, operation, **opts)
        )
        print(canonical(result).decode())
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        parser.exit(1, "input rejected: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
