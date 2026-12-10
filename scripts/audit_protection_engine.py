#!/usr/bin/env python3
"""Check published engine-source anchors without executing game code.

Input: a GitHub source tarball for the pinned q8j-dev/gta-6-decompile commit.
This checks text and provenance, not native semantics or Xbox gameplay.
No archive members are extracted and no player saves are read or changed.
"""

import argparse
import hashlib
import json
import tarfile
from pathlib import Path


COMMIT = "63a8050170fcc8ce56dbbf81d8b141711d4eca4a"
ROOT = f"gta-6-decompile-{COMMIT}/"
GAME = "src/americas/src/sub_story/game/"
CHECKS = {
    "player_native_wrapper": (
        GAME + "vehicles/vehicles_144508020.c",
        ["0x7fb384f8dd8f14df", "sub_1445109e0("],
    ),
    "player_runtime_write": (
        GAME + "vehicles/vehicles_14450f5e0.c",
        ["void sub_1445109e0(", "v2->f0x1078_64", "v3->f0x14c_8 = a2;"],
    ),
    "candidate_component_allocation": (
        GAME + "peds/peds_143cb18c0.cpp",
        ["class_1465a7470", "self->f0x1078_64 = (uint64_t)v42;"],
    ),
    "candidate_component_initial_value": (
        GAME + "audio/audio_145de5f50.cpp",
        ["class_1465a7470::ctor()", "this->f0x14c_8 = 0;"],
    ),
    "wanted_native_wrapper": (
        GAME + "peds/peds_143e91e30.c",
        ["0xbd98cf676638b3a1", "sub_143e952a0("],
    ),
    "wanted_runtime_write": (
        GAME + "peds/peds_143e952a0.c",
        ["g_14a1e8940", "a1 << 7", "0x7f"],
    ),
    "wanted_initial_value": (
        GAME + "peds/peds_145d19e50.c",
        ["*(uint8_t *)&g_14a1e8940 = 0;"],
    ),
    "initializer_call": (
        GAME + "streaming/streaming_142ee7970.cpp",
        ["sub_145d19e50();"],
    ),
}


def audit(archive: Path) -> dict:
    wanted = {path for path, _ in CHECKS.values()}
    records = {}
    # Streaming also handles the compressed codeload archive. Only selected
    # regular files under the pinned root are read; archive paths are not used
    # as filesystem destinations.
    with tarfile.open(archive, "r|*") as source:
        for member in source:
            if not member.isfile() or not member.name.startswith(ROOT):
                continue
            relative = member.name[len(ROOT):]
            if relative not in wanted:
                continue
            if relative in records or member.size > 2_000_000:
                raise ValueError(f"Unexpected archive member: {relative}")
            with source.extractfile(member) as stream:
                data = stream.read()
            records[relative] = data

    evidence = []
    for name, (path, needles) in CHECKS.items():
        if path not in records:
            raise ValueError(f"Missing pinned source member: {path}")
        data = records[path]
        lines = data.decode("utf-8").splitlines()
        anchors = []
        for needle in needles:
            matches = [i for i, line in enumerate(lines, 1) if needle in line]
            if not matches:
                raise ValueError(f"Source anchor changed: {path}: {needle}")
            anchors.append({"text": needle, "lines": matches})
        evidence.append({
            "check": name,
            "path": path,
            "url": f"https://github.com/q8j-dev/gta-6-decompile/blob/{COMMIT}/{path}",
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "anchors": anchors,
        })

    return {
        "repository": "q8j-dev/gta-6-decompile",
        "commit": COMMIT,
        "method": "Read-only source-text anchor checks; no game code executed",
        "source_anchor_checks_passed": True,
        "native_labels_independently_verified": False,
        "save_to_protection_path_verified": False,
        "gameplay_or_reload_verified": False,
        "limitations": [
            "The input is an imperfect reconstructed source tree, not original source.",
            "Matching offsets or generated struct aliases alone do not prove object identity.",
            "Initialization values do not rule out later restoration by a load handler.",
            "These runtime addresses and offsets are not identified JSAV fields.",
        ],
        "evidence": evidence,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tar", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.source_tar)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Checked {len(result['evidence'])} source anchors; no gameplay claim made.")


if __name__ == "__main__":
    main()
