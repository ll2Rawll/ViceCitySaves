"""Build a self-hosted browser editor with a pinned Python runtime and a single approved starter."""

import hashlib
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = ROOT / "build_out" / "mobile"
SITE = CACHE / "site" / "mobile"
VERSION = "0.27.7"
STARTER = "968ce9e8f718e857f551f0c5d2c906ef5d81a3e422a167a56ebb44960ea6082c"


def sources(*names):
    return (
        subprocess.check_output(["git", "ls-files", "-z", *names], cwd=ROOT).decode().strip("\0").split("\0")
    )


def dependencies():
    CACHE.mkdir(parents=True, exist_ok=True)
    dist = CACHE / "node_modules/pyodide"
    if (
        not (dist / "package.json").exists()
        or json.loads((dist / "package.json").read_text())["version"] != VERSION
    ):
        for name in ["package.json", "package-lock.json"]:
            shutil.copyfile(HERE / name, CACHE / name)
        subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=CACHE, check=True)
    wheels = json.loads((dist / "pyodide-lock.json").read_text())["packages"]
    assets = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]

    def add(name):
        rec = wheels[name]
        if rec["file_name"] in assets:
            return
        source = dist / rec["file_name"]
        if not source.exists():
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "2",
                    "--max-time",
                    "80",
                    "-o",
                    str(source),
                    f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/{source.name}",
                ],
                check=True,
            )
        if hashlib.sha256(source.read_bytes()).hexdigest() != rec["sha256"]:
            raise ValueError(name)
        assets.append(source.name)
        for dep in rec["depends"]:
            add(dep)

    for pkg in ["sqlite3", "ssl", "hashlib", "cryptography", "lzma"]:
        add(pkg)
    return [dist / file for file in assets]


def build():
    if hashlib.sha256((HERE / "starter.jsav").read_bytes()).hexdigest() != STARTER:
        raise ValueError("Unexpected starter file. Review the public copy before publishing.")
    assets = dependencies()
    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "runtime").mkdir(parents=True)
    shutil.copyfile(HERE / "runtime-licenses.txt", SITE / "runtime/licenses.txt")
    for p in assets:
        shutil.copyfile(p, SITE / "runtime" / p.name)
    for icon in ("icon-256.png", "icon-512.png"):
        shutil.copyfile(ROOT / "assets" / icon, SITE / icon)
    for file in (
        "index.html",
        "manifest.webmanifest",
        "credits.html",
        "phone.css",
        "phone.js",
        "xbox.js",
        "xbox.html",
        "bridge.py",
        "worker.js",
        "starter.jsav",
    ):
        shutil.copyfile(HERE / file, SITE / file)
    for file in sources("ui"):
        p = SITE / "editor" / Path(file).relative_to("ui")
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / file, p)
    for file in ("editor-bridge.js", "editor.css"):
        shutil.copyfile(HERE / file, SITE / "editor" / file)
    page = SITE / "editor/index.html"
    html = (
        page.read_text()
        .replace('<script defer src="discord-invite.js"></script>', "")
        .replace(
            "<head>",
            """<head>
  <meta name="referrer" content="no-referrer">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src 'self' blob: https://savegarage.dev; img-src 'self' data: blob: https://savegarage.dev; style-src 'self' 'unsafe-inline'; script-src 'self' 'wasm-unsafe-eval' 'sha256-IMPORT_HASH'; worker-src 'self' blob:; form-action 'none'; object-src 'none'; base-uri 'none'">
  <script src="editor-bridge.js"></script>""",
        )
        .replace("</head>", '  <link rel="stylesheet" href="editor.css">\n</head>')
    )
    import base64

    imports = html.split('<script type="importmap">')[1].split("</script>")[0]
    html = html.replace("IMPORT_HASH", base64.b64encode(hashlib.sha256(imports.encode()).digest()).decode())
    page.write_text(html)
    with zipfile.ZipFile(SITE / "engine.zip", "w") as archive:
        for path in sources("engine", "vendor", "VICECITYSAVES.json"):
            if path.endswith((".py", ".json", ".tsv", ".dat", ".bin", ".txt", ".gz", ".csv", ".db")):
                archive.writestr(
                    zipfile.ZipInfo(path), (ROOT / path).read_bytes(), zipfile.ZIP_DEFLATED, compresslevel=6
                )
    # Ship the Windows helper as a separate download, never as browser code.
    # Only source-controlled code and the explicitly listed host files belong here.
    runtime = [name for name in sources("engine", "vendor") if name.endswith((".py", ".ps1", ".db", ".md"))]
    host = [
        "phone_host/" + file
        for file in ("host.py", "xbox_slot.py", "session.py", "Start.cmd", "requirements.txt", "README.md")
    ]
    with zipfile.ZipFile(SITE / "xbox-host.zip", "w") as archive:
        for name in runtime + host + ["LICENSE", "NOTICE", "CREDITS.md", "VICECITYSAVES.json"]:
            data = (ROOT / name).read_bytes()
            if name.endswith((".cmd", ".ps1")):
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            archive.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_DEFLATED, compresslevel=6)
    print("Built", SITE)


if __name__ == "__main__":
    build()
