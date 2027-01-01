# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Offline PEP 517 backend for this single-module source tree."""

import ast
import base64
import gzip
import hashlib
import io
from pathlib import Path
import tarfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent
FILES = (
    "LICENSE",
    "AUTHORS.md",
    "SECURITY.md",
    "THIRD_PARTY_NOTICES.md",
    "README.md",
    "NOTICE.md",
    "CONTRIBUTING.md",
    "pyproject.toml",
    "build_core.py",
    "src/calhound_core/core.py",
    "src/calhound_core/__init__.py",
    "src/calhound_core/__main__.py",
    "tests/test_development.py",
    "tests/test_receipts.py",
)
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
NAME = PROJECT["name"].replace("-", "_")
VERSION = PROJECT["version"]
BASE = NAME + "-" + VERSION


def content(name):
    path = ROOT / name
    if path.resolve() != path or not path.is_file():
        raise ValueError("Expected regular source file")
    return path.read_bytes()


def check():
    tree = ast.parse(content("src/calhound_core/core.py"))
    versions = [
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "VERSION"
    ]
    if (
        versions != [VERSION]
        or NAME != "calhound_core"
        or PROJECT["dependencies"]
        or PROJECT["license"] != "MPL-2.0"
        or PROJECT["license-files"] != ["LICENSE"]
        or PROJECT["scripts"] != {"calhound-core": "calhound_core:main"}
    ):
        raise ValueError("Package metadata mismatch")


def metadata():
    return (
        "Metadata-Version: 2.4\nName: "
        + PROJECT["name"]
        + "\nVersion: "
        + VERSION
        + "\nAuthor: "
        + PROJECT["authors"][0]["name"]
        + "\nLicense-Expression: "
        + PROJECT["license"]
        + "\nLicense-File: LICENSE"
        + "\nSummary: "
        + PROJECT["description"]
        + "\nRequires-Python: "
        + PROJECT["requires-python"]
        + "\nDescription-Content-Type: text/markdown\n\n"
    ).encode() + content("README.md")


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    check()
    folder = BASE + ".dist-info/"
    payload = {
        "calhound_core/__init__.py": content("src/calhound_core/__init__.py"),
        "calhound_core/__main__.py": content("src/calhound_core/__main__.py"),
        "calhound_core/core.py": content("src/calhound_core/core.py"),
        folder + "METADATA": metadata(),
        folder + "licenses/LICENSE": content("LICENSE"),
        folder + "NOTICE.md": content("NOTICE.md"),
        folder + "AUTHORS.md": content("AUTHORS.md"),
        folder + "THIRD_PARTY_NOTICES.md": content("THIRD_PARTY_NOTICES.md"),
        folder
        + "WHEEL": b"Wheel-Version: 1.0\nGenerator: build_core\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        folder + "entry_points.txt": b"[console_scripts]\ncalhound-core = calhound_core:main\n",
    }
    record = ""
    for name, data in sorted(payload.items()):
        token = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        record += f"{name},sha256={token},{len(data)}\n"
    payload[folder + "RECORD"] = (record + folder + "RECORD,,\n").encode()
    path = Path(wheel_directory) / (BASE + "-py3-none-any.whl")
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in sorted(payload.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return path.name


def build_sdist(sdist_directory, config_settings=None):
    check()
    path = Path(sdist_directory) / (BASE + ".tar.gz")
    with (
        path.open("wb") as stream,
        gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as gz,
    ):
        with tarfile.open(mode="w", fileobj=gz, format=tarfile.PAX_FORMAT) as archive:
            for name in sorted((*FILES, "PKG-INFO")):
                data = metadata() if name == "PKG-INFO" else content(name)
                member = tarfile.TarInfo(BASE + "/" + name)
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))
    return path.name


if __name__ == "__main__":
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    print(build_wheel(output))
    print(build_sdist(output))
