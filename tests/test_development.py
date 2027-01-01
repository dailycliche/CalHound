# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Deterministic structural development checks. Use Python -I -B -S."""

import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import calhound_core as core


def exhaustive(blob, lo, hi):
    """Enumerate each possible first word then expand its maximal strict segment."""
    results = []
    for order in ("big", "little"):
        for start in range(lo, hi - 15):

            def word(i):
                return int.from_bytes(blob[i : i + 2], order)

            for direction in (1, -1):
                if start >= lo + 2 and direction * (word(start) - word(start - 2)) > 0:
                    continue
                stop = start + 2
                while stop + 2 <= hi and direction * (word(stop) - word(stop - 2)) > 0:
                    stop += 2
                if stop - start >= 16:
                    results.append(
                        (start, stop, order, "increasing" if direction == 1 else "decreasing")
                    )
    return sorted(results, key=lambda item: (item[0] - item[1], item[0], item[2]))


def main():
    rnd = random.Random(908)
    ties = 0
    for j in range(480):
        order = ["big", "little"][j % 2]
        numbers = sorted(rnd.sample(range(65536), 8 + j % 17), reverse=bool(j % 3))
        if j % 4 == 0:
            numbers += numbers[::-1][1:]
        if j % 5 == 0:
            numbers.insert(5, numbers[5])
        data = (
            rnd.randbytes(j % 8)
            + b"".join(n.to_bytes(2, order) for n in numbers)
            + rnd.randbytes(9)
        )
        lo, hi, limit = j % 4, len(data) - j % 7, j % 5 + 1
        runs = exhaustive(data, lo, hi)
        result = core.run(data, "runs", start=lo, end=hi, limit=limit)
        got = [(x["start"], x["end"], x["order"], x["direction"]) for x in result["leads"]]
        assert got == runs[:limit] and result["total"] == len(runs)
        assert result["truncated"] == (len(runs) > limit)
        tied = len(runs) > limit and (
            runs[limit][1] - runs[limit][0] == runs[limit - 1][1] - runs[limit - 1][0]
        )
        assert result["ties"] == tied
        ties += tied
        other = bytes(b ^ (1 if rnd.random() < 0.18 else 0) for b in data)
        r = core.run(data, "compare", sibling=other, start=lo, end=hi, limit=limit)
        groups = [
            list(v)
            for key, v in itertools.groupby(range(lo, hi), lambda i: data[i] != other[i])
            if key
        ]
        assert r["total"] == len(groups) and len(r["leads"]) == min(len(groups), limit)
        for lead, group in zip(r["leads"], groups):
            a, b = group[0], group[-1] + 1
            assert (lead["start"], lead["end"]) == (a, b)
            assert lead["preview"] == data[a : min(b, a + 32)].hex()
            assert lead["sibling_preview"] == other[a : min(b, a + 32)].hex()
            neighbors = list(range(a - 16, a)) + list(range(b, b + 16))
            anchored = (
                min(neighbors) >= lo
                and max(neighbors) < hi
                and all(data[i] == other[i] for i in neighbors)
                and len({data[i] for i in neighbors}) >= 4
            )
            assert lead["anchored"] == anchored
    data = bytes(range(128))
    assert core.run(data, "identity")["primary"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert core.run(data, "inspect", offset=127, width=1)["leads"][0]["preview"] == "7f"
    assert core.run(bytes(32), "runs")["total"] == 0
    assert core.run(data, "compare", sibling=data)["total"] == 0
    t = dict(
        schema=1,
        image_sha256=hashlib.sha256(data).hexdigest(),
        reads=[dict(pc=i, offset=4, raw="0405") for i in (42, 1, 42)],
    )
    assert core.run(data, "trace", trace=t)["leads"][0]["pcs"] == [1, 42]
    print(json.dumps(dict(runs=480, compare=480, examples=5, cap_ties=ties)))


if __name__ == "__main__":
    main()
