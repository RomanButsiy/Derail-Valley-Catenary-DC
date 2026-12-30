#!/usr/bin/env python3
"""Rebuild the 0.3.3 core with the released 0.3.2 network and unmodified Bridge 100.3.1."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import package_release as release
from package_release import ROOT, load, require, sha
from verify_network_release import verify

BASE = "a0b5bf14491d79411ee035e90f458ea1c83c6ca8375c8faed1735ff720fe5be6"
MOD = "Derail-Valley-Catenary-DC"


def build(work, managed, source):
    project = work / "CatenaryDC"
    shutil.copytree(ROOT / "src" / "CatenaryDC", project,
                    ignore=shutil.ignore_patterns("obj", "bin", ".vs", "*.user", "*.dll"))
    cmd = ["dotnet", "build", "CatenaryDC.csproj", "-c", "Release", "-p:GameManagedPath=" + str(managed),
           "-p:PathMap=" + str(project) + "=/_/CatenaryDC", "-p:NuGetAudit=false"]
    if source:
        cmd += ["--source", str(source.resolve())]
    sdk = subprocess.check_output(["dotnet", "--version"], cwd=project, text=True).strip()
    subprocess.run(cmd, cwd=project, check=True)
    dll = project / "bin" / "Release" / "net48" / "CatenaryDC.dll"
    require(sha(dll) == release.CORE_033,
            "Different CatenaryDC.dll. For the published pair use SDK 8.0.408 and the matching Managed references. "
            "For a custom build, compile a matching Bridge and use package_release.py.")
    return dll, sdk


def package(core, bridge, managed, output, source=None):
    managed = managed.resolve()
    require(sha(core) == BASE, "Expected the original 0.3.2 core ZIP.")
    require(sha(bridge) == release.BRIDGE_100_3_1, "Expected the released Bridge 100.3.1 ZIP.")
    require((managed / "Assembly-CSharp.dll").is_file(), "Game assemblies missing.")
    require(not output.resolve().is_relative_to(managed), "Choose an output directory outside Managed.")
    info = load(ROOT / "info.json")
    require(info["Version"] == "0.3.3", "This recipe targets 0.3.3 only.")
    check = verify(ROOT)
    require(check["passed"], str(check["errors"]))
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for archive in (core, bridge):
            with ZipFile(archive) as z:
                z.extractall(work)
        stage = work / MOD
        require(load(stage / "info.json") == dict(info, Version="0.3.2"), "Unexpected core identity.")
        meta = load(stage / "build-info.json")
        require(meta["network_review"]["network_sha256"] ==
                load(ROOT / "audit/network_6m.json")["canonical_network_sha256"], "Changed network.")
        dll, sdk = build(work, managed, source)
        shutil.copyfile(dll, stage / dll.name)
        for name in ["info.json", "Scenery/README.md"]:
            shutil.copyfile(ROOT / name, stage / name)
        # Separate donor provenance from the new binary and current version.
        for key in list(meta):
            if key.startswith("original_core_") or key in ("reused_core_version", "review_installer_sha256"):
                del meta[key]
        meta.update(version=info["Version"], sdk=sdk, core_sha256=sha(dll), core_recompiled=True,
                    source_base="2148cfd027da351266de6d6151d0ae1d7d5ae3fa",
                    network_archive_sha256=BASE, runtime_tested_here=False,
                    side_rails={"default_enabled": True, "stations": ["SM", "IME", "MF", "GF"],
                                "applies": "world_load"})
        (stage / "build-info.json").write_bytes((json.dumps(meta, indent=2) + "\n").encode())
        report = release.package(stage, work / (MOD + "-2WE3-Bridge"), output, bridge_archive=bridge)
        main, adapter = report["components"]
        require(adapter["sha256"] == release.BRIDGE_100_3_1, "Changed Bridge ZIP.")
        with ZipFile(core) as original, ZipFile(output / main["file"]) as packaged:
            require(sorted(original.namelist()) == sorted(packaged.namelist()), "Wrong UMM inventory.")
            changed = {p for p in original.namelist() if original.read(p) != packaged.read(p)}
            require(changed == {MOD + "/" + n for n in
                    ("CatenaryDC.dll", "info.json", "build-info.json", "Scenery/README.md")},
                    "Unexpected differences from 0.3.2.")
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, required=True, help="Original 0.3.2 core ZIP")
    parser.add_argument("--bridge", type=Path, required=True, help="Released 100.3.1 Bridge ZIP")
    parser.add_argument("--managed", type=Path, required=True, help="DerailValley_Data/Managed")
    parser.add_argument("--output", type=Path, required=True, help="New output directory outside the game")
    parser.add_argument("--source", type=Path, help="Optional offline NuGet folder")
    print(json.dumps(package(**vars(parser.parse_args())), indent=2))
