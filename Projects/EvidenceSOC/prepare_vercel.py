"""Build the public site from Git, or prepare a standalone Vercel source ZIP."""
import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from generate_dataset import generate

ROOT = Path(__file__).resolve().parent
MODULES = ("anomaly_detection", "attack_catalog", "case_review", "casebook", "desk_import",
           "evidence", "evidencesoc_web", "generate_dataset", "local_llama", "rule_baseline",
           "rule_engine", "stage7_team")


def public_files():
    paths = {"public/stage7/index.html": "stage7-team.html", "public/stage7/team.css": "stage7-team.css"}
    for name in ("evidencesoc.css", "evidencesoc.js", "evidencesoc.webp"):
        paths["public/" + name] = name
    for name in ("EvidenceSOC-slides.pdf", "EvidenceSOC-slides.pptx", "EvidenceSOC-report.pdf"):
        paths["public/submission/" + name] = "submission/" + name
    files = {dst: (ROOT / src).read_bytes() for dst, src in paths.items()}
    page = (ROOT / "evidencesoc.html").read_text(encoding="utf-8").replace("Local session", "Cloud session")
    page = page.replace('<input id="dataset-zip"', '<p>Use synthetic logs. Anyone with the resulting link can open this dataset.</p>'
                        '<p><a href="/sample-dataset.zip" download>Download a sample dataset</a></p><input id="dataset-zip"')
    page = page.replace("<span>All event times in UTC</span>",
                        '<a href="/submission/EvidenceSOC-demo.html">Guided demo</a>'
                        '<a href="/submission/EvidenceSOC-report.pdf">Report</a>'
                        '<a href="/submission/EvidenceSOC-slides.pdf">Slides</a>')
    files["public/index.html"] = files["public/EvidenceSOC.html"] = page.encode()
    demo = (ROOT / "submission/EvidenceSOC-demo.html").read_text(encoding="utf-8")
    files["public/submission/EvidenceSOC-demo.html"] = demo.replace("http://127.0.0.1:8798/", "/").encode()
    for role in ("R1", "R2"):
        name = f"EvidenceSOC-{role}.zip"
        files["public/stage7/" + name] = (ROOT / name).read_bytes()
        with ZipFile(BytesIO(files["public/stage7/" + name])) as archive:
            for asset in ("index.html", "form.js", "form.css", "packet.js"):
                data = archive.read(asset)
                if asset == "index.html":
                    data = data.replace(b"<head>", f'<head><base href="/stage7/{role}/">'.encode(), 1)
                files[f"public/stage7/{role}/{asset}"] = data
    sample = BytesIO()
    with ZipFile(sample, "w", ZIP_DEFLATED) as archive:
        for name, data in generate(43).items():
            if name == "manifest.json" or name.startswith("events/"):
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    files["public/sample-dataset.zip"] = sample.getvalue()
    return files


def sources():
    files = public_files()
    runtime_files = [f"{module}.py" for module in MODULES]
    runtime_files.extend(("attack-snapshot.json", "cloud/runtime.py", "cloud/upload.js",
                          "api/index.py", "api/blob-token.mjs", "api/.python-version",
                          "api/requirements.txt", "package.json", "package-lock.json"))
    for name in runtime_files:
        files[name] = (ROOT / name).read_bytes()
    config = json.loads((ROOT / "vercel.json").read_bytes())
    # The standalone package includes the rendered public files already.
    config["buildCommand"] = "npm run build"
    files["vercel.json"] = json.dumps(config, indent=2).encode()
    files["requirements.txt"] = files["api/requirements.txt"]
    files[".python-version"] = files["api/.python-version"]
    files[".vercelignore"] = b".vercel\nnode_modules\n__pycache__\n**/__pycache__\n"
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-only", action="store_true", help="Build the static files in public/ for Git deployments.")
    if parser.parse_args().public_only:
        for name, data in public_files().items():
            dest = ROOT / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        return
    target = ROOT / "runs/vercel-project"
    target.mkdir(parents=True, exist_ok=True)
    archive_path = target.parent / "EvidenceSOC-vercel.zip"
    with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
        for name, data in sources().items():
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            archive.writestr(name, data)
    print(target)
    print(archive_path)


if __name__ == "__main__":
    main()
