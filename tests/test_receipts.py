# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Nested argument and cross-directory controls for the development schema."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

src = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(src))
import calhound_core as core

pin = hashlib.sha256((src / "calhound_core/core.py").read_bytes()).hexdigest()
data = bytes(range(64))
trace = dict(
    schema=1, image_sha256=hashlib.sha256(data).hexdigest(), reads=[dict(pc=50, offset=0, raw="00")]
)
cases = {
    "identity": {},
    "inspect": dict(offset=0, width=1),
    "runs": {},
    "compare": dict(sibling=data[::-1]),
    "trace": dict(trace=trace),
}
failures = 0
with tempfile.TemporaryDirectory() as work:
    for op, opts in cases.items():
        r = core.run(data, op, **opts)
        for key in ("limit", "offset", "width"):
            changed = r["arguments"].copy()
            changed.pop(key)
            for version in [changed, dict(changed, **{key: True})]:
                try:
                    core.verify(dict(r, arguments=version), pin, data, op, **opts)
                except ValueError:
                    failures += 1
                else:
                    raise AssertionError((op, key))
        for label in ("plain", "alias and spaces"):
            cwd = Path(work) / label
            cwd.mkdir(exist_ok=True)
            image = cwd / (label + ".bin")
            image.write_bytes(data)
            cmd = [
                sys.executable,
                "-I",
                "-B",
                "-S",
                str(src / "calhound_core/core.py"),
                op,
                image.name,
            ]
            for key, value in opts.items():
                if key == "sibling":
                    (cwd / key).write_bytes(value)
                    value = key
                elif key == "trace":
                    (cwd / key).write_text(json.dumps(value))
                    value = key
                cmd.extend(["--" + key, str(value)])
            result = subprocess.run(cmd, cwd=cwd, capture_output=True, check=True, timeout=60)
            assert result.stdout.rstrip() == core.canonical(r)
            assert image.read_bytes() == data
assert failures == 30
# Reject conflicting options before opening a file, even when the path does not exist.
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch
import calhound_core.core as implementation

invalid = [
    ("inspect", "--offset", "0", "--width", "1", "--trace", "trace"),
    ("trace", "--trace", "trace", "--offset", "0", "--width", "1"),
    ("trace", "--trace", "trace", "--sibling", "other"),
    ("compare", "--sibling", "other", "--trace", "trace"),
    ("inspect", "--sibling", "other", "--offset", "0", "--width", "1"),
    ("compare", "--sibling", "other", "--width", "1"),
    ("identity", "--trace", "trace"),
    ("runs", "--sibling", "other"),
    ("inspect", "--width", "1"),
    ("trace",),
    ("compare",),
]
for operation, *options in invalid:
    err, out = StringIO(), StringIO()
    with patch.object(
        implementation, "load_file", side_effect=AssertionError("early read")
    ) as load:
        with redirect_stderr(err), redirect_stdout(out):
            try:
                core.main([operation, "absent", *options])
            except SystemExit as exc:
                assert exc.code == 1
            else:
                raise AssertionError(operation)
        load.assert_not_called()
    assert not out.getvalue() and "evidence options" in err.getvalue()
print(json.dumps(dict(nested_refusals=30, path_checks=10, preflight=len(invalid))))
