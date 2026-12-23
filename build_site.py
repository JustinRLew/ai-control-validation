"""Build a public synthetic site or an isolated local review, with no model calls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from agent import assess

root = Path(__file__).resolve().parent


def build(case=None):
    src = root / "web"
    target = root / ("local-site" if case else "_site")
    raw = (case or root / "demo.json").read_bytes()
    data = json.loads(raw)
    bundle = dict(input=data, demo=case is None, rows=assess(data),
                  digest=hashlib.sha256(raw).hexdigest())
    with tempfile.TemporaryDirectory(dir=root) as folder:
        out = Path(folder)
        for name in ["index.html", "desk.css"]:
            shutil.copy(src / name, out)
        (out / "case.json").write_text(json.dumps(bundle), encoding="utf8")
        packages = root / "node_modules"
        for name in ["pdf.min.mjs", "pdf.worker.min.mjs"]:
            shutil.copy(packages / "pdfjs-dist" / "build" / name, out)
        for package, name in [("pdfjs-dist", "pdf"), ("@orama/orama", "orama")]:
            shutil.copy(packages / package / ("LICENSE.md" if name == "orama" else "LICENSE"), out / (name + "-license.txt"))
        subprocess.run([shutil.which("npx") or "npx", "--no-install", "esbuild", str(src / "desk.js"),
                        "--format=esm", "--bundle", "--external:./pdf.min.mjs",
                        "--outfile=" + str(out / "desk.js")], check=True)
        if target.exists():
            raise FileExistsError(f"Choose a clean build directory. Move {target} first.")
        out.rename(target)
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, help="Write a local-only build with this case")
    build(parser.parse_args().case)
