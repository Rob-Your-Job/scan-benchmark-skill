"""Compare DocRes dewarping and DocTr geometry on identical RGB inputs."""
import argparse
import csv
import hashlib
import html
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

from PIL import Image, ImageOps


def doctr_entry(repo, work):
    # In the project's CPU port the position tensors still request CUDA.
    # Adapt the two original expressions in a temporary copy for either device.
    for source in repo.glob("*.py"):
        shutil.copyfile(source, work / source.name)
    mask = "torch.ones(imgf.shape[0], imgf.shape[2], imgf.shape[3]).bool()"
    index = "torch.arange(self.num_pos_feats, dtype=torch.float32)"
    for name, expression, device in [("GeoTr.py", mask, "imgf"), ("position_encoding.py", index, "mask")]:
        path = work / name
        source = path.read_text(encoding="utf-8")
        path.write_text(source.replace(expression + ".cuda()", expression + f".to({device}.device)"), encoding="utf-8")
    return work / "inference.py"


def model_output(model, project, interpreter, original, dest):
    repo = project / model
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        inputs = work / "input"
        inputs.mkdir()
        shutil.copyfile(original, inputs / "page.png")
        output = work / "out"
        output.mkdir()
        entry = repo / "inference.py"
        if model == "DocRes":
            args = ["--im_path", str(inputs / "page.png"), "--out_folder", str(output),
                    "--task", "dewarping"]
            expected = output / "page_dewarping.png"
        else:
            entry = doctr_entry(repo, work)
            args = ["--distorrted_path", inputs.as_posix() + "/",
                    "--gsave_path", output.as_posix() + "/",
                    "--isave_path", (work / "illum").as_posix() + "/"]
            expected = output / "page_geo.png"
        with dest.with_suffix(".log").open("wb") as log:
            start = time.perf_counter()
            subprocess.run([interpreter, str(entry), *args], cwd=repo,
                           stdout=log, stderr=subprocess.STDOUT, check=True)
            seconds = time.perf_counter() - start
        with Image.open(expected) as im:
            im.load()
            size = im.size
        shutil.copyfile(expected, dest)
        return round(seconds, 3), size


def normalize(s):
    return " ".join(unicodedata.normalize("NFC", s).split())


def cer(reference, observed):
    previous = list(range(len(observed) + 1))
    for i, a in enumerate(reference, 1):
        current = [i]
        for j, b in enumerate(observed, 1):
            current.append(min(current[-1] + 1, previous[j] + 1,
                               previous[j - 1] + (a != b)))
        previous = current
    return previous[-1] / len(reference)


def score(image, truth, lang):
    if not truth.is_file():
        return "", "missing reference"
    ref = normalize(truth.read_text(encoding="utf-8-sig"))
    if not ref:
        return "", "empty reference"
    result = subprocess.run(["tesseract", str(image), "stdout", "-l", lang],
                            capture_output=True, check=True)
    observed = result.stdout.decode("utf-8")
    image.with_suffix(".ocr.txt").write_text(observed, encoding="utf-8")
    return round(cer(ref, normalize(observed)), 6), "ok"


def report(run, rows):
    with (run / "results.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    sections = []
    for row in rows:
        if row["model"] == "original":
            sections.append("<h2>" + html.escape(row["input"]) + "</h2>")
        label = html.escape(row["model"])
        if row["image"]:
            path = row["image"]
            sections.append(f'<figure><figcaption>{label}</figcaption><a href="{path}"><img src="{path}" alt="{label}"></a></figure>')
        else:
            sections.append(f'<p>{label} · {html.escape(row["status"])}</p>')
    (run / "comparison.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Scan benchmark</title>'
        '<style>figure{display:inline-block;margin:4px}img{width:min(29vw,480px)}</style>'
        + "".join(sections), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="Parent of DocRes and DocTr")
    parser.add_argument("--inputs", type=Path, required=True, help="Directory of JPG/PNG photos")
    parser.add_argument("--out", type=Path, required=True, help="New run directory")
    parser.add_argument("--models", nargs="+", choices=["DocRes", "DocTr"], default=["DocRes", "DocTr"])
    parser.add_argument("--python", default=sys.executable, help="Python with model dependencies")
    parser.add_argument("--truth", type=Path, help="UTF-8 references named <full image filename>.txt")
    parser.add_argument("--lang", default="kor+eng")
    args = parser.parse_args()
    photos = sorted(p for p in args.inputs.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not photos:
        parser.error("no JPG/PNG input")
    interpreter = shutil.which(args.python)
    if not interpreter:
        parser.error("model interpreter missing")
    interpreter = str(Path(interpreter).resolve())
    run = args.out.resolve()
    if run.exists():
        parser.error("choose a new --out directory")
    run.mkdir(parents=True)
    models = list(dict.fromkeys(args.models))
    (run / "settings.json").write_text(json.dumps(dict(models=models, project=str(args.project.resolve()),
        inputs=str(args.inputs.resolve()), interpreter=interpreter, platform=platform.platform(),
        ocr_lang=args.lang if args.truth else None, task="dewarping"), indent=2), encoding="utf-8")
    rows = []
    failed = False
    for i, photo in enumerate(photos, 1):
        folder = run / f"{i:04d}"
        folder.mkdir()
        original = folder / "original.png"
        digest = hashlib.sha256(photo.read_bytes()).hexdigest()
        for model in ["original", *models]:
            image = folder / f"{model}.png"
            row = dict(input=photo.name, sha256=digest, model=model, status="ok", seconds="",
                       width="", height="", image="", cer="", ocr_status="disabled")
            try:
                if model == "original":
                    with Image.open(photo) as im:
                        rgb = ImageOps.exif_transpose(im).convert("RGB")
                        rgb.save(original)
                        size = rgb.size
                else:
                    row["seconds"], size = model_output(model, args.project.resolve(), interpreter, original, image)
                row["width"], row["height"] = size
                row["image"] = image.relative_to(run).as_posix()
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                row["status"] = str(exc)
                failed = True
            if args.truth and row["image"]:
                try:
                    row["cer"], row["ocr_status"] = score(image, args.truth / (photo.name + ".txt"), args.lang)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    row["ocr_status"] = str(exc)
                    failed = True
            rows.append(row)
            report(run, rows)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
