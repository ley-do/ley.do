#!/usr/bin/env python3
"""Local, restartable PDF text extraction/OCR for LEY.DO. No LLM or network calls."""
from __future__ import annotations
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
import pymupdf

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def atomic_text(path, value):
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(value, encoding="utf-8", newline="\n")
    temp.replace(path)

def usable(text):
    letters = sum(ch.isalpha() for ch in text)
    return letters >= 60 and "\ufffd" not in text and "\x00" not in text

def run_document(pdf, output, tesseract, tessdata, *, dpi=300, mode="auto", language="spa"):
    pdf = pdf.resolve()
    model = tessdata / (language + ".traineddata")
    if not model.is_file():
        raise FileNotFoundError(model)
    engine = subprocess.run([str(tesseract), "--version"], capture_output=True, text=True,
                            check=True, timeout=15).stdout.splitlines()[0]
    identity_source = sha(pdf)
    identity = hashlib.sha256((identity_source+"|"+str(dpi)+"|"+mode+"|"+language+"|"+sha(model)+"|"+engine+"|"+pymupdf.__version__).encode()).hexdigest()
    job = output / identity
    job.mkdir(parents=True, exist_ok=True)
    manifest = job / "manifest.json"
    if manifest.exists():
        info = json.loads(manifest.read_text(encoding="utf-8"))
        if (info.get("state") == "complete" and info.get("job_id") == identity
                and (job / "text.txt").is_file()
                and info.get("text_sha256") == sha(job / "text.txt")):
            return info
    pages = []
    with pymupdf.open(pdf) as doc:
        if doc.needs_pass:
            raise ValueError("PDF protegido: revisión manual")
        for index, page in enumerate(doc, 1):
            checkpoint = job / f"page-{index:04}.json"
            if checkpoint.exists():
                row = json.loads(checkpoint.read_text(encoding="utf-8"))
                if (row.get("job_id") == identity and row.get("page") == index
                        and isinstance(row.get("text"), str)
                        and row.get("text_sha256") == hashlib.sha256(row["text"].encode()).hexdigest()):
                    pages.append(row)
                    continue
            native = page.get_text("text").strip()
            if mode == "auto" and usable(native):
                method, text = "native", native
            else:
                image = job / f"page-{index:04}.png"
                try:
                    page.get_pixmap(dpi=dpi, alpha=False).save(image)
                    result = subprocess.run(
                        [str(tesseract), str(image), "stdout", "--tessdata-dir", str(tessdata),
                         "-l", language, "--psm", "3"],
                        capture_output=True, encoding="utf-8", errors="replace", timeout=180)
                    if result.returncode:
                        raise RuntimeError(f"Tesseract failed on page {index}: {result.stderr[:300]}")
                    method, text = "ocr", result.stdout.strip()
                finally:
                    image.unlink(missing_ok=True)
            row = {"job_id": identity, "page": index, "method": method,
                   "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                   "needs_review": not usable(text) or method == "ocr"}
            atomic_text(checkpoint, json.dumps(row, ensure_ascii=False, indent=2))
            pages.append(row)
            print(f"{pdf.name}: page {index}/{len(doc)} {method} {len(text)} chars", flush=True)
    if not pages or sha(pdf) != identity_source:
        raise RuntimeError("PDF changed during processing or document is empty")
    sidecar = "\n\n".join(f"### Página {p['page']} del PDF\n\n{p['text']}" for p in pages) + "\n"
    atomic_text(job / "text.txt", sidecar)
    info = {"job_id": identity, "state": "complete", "source_name": pdf.name,
            "source_sha256": identity_source, "engine": engine, "pymupdf": pymupdf.__version__, "language": language,
            "model_sha256": sha(model), "dpi": dpi, "mode": mode,
            "pages": len(pages), "ocr_pages": sum(p["method"] == "ocr" for p in pages),
            "manual_review_required": True, "text_sha256": sha(job / "text.txt"),
            "created_utc": datetime.now(timezone.utc).isoformat()}
    atomic_text(manifest, json.dumps(info, ensure_ascii=False, indent=2))
    return info

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inbox", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tesseract", type=Path, required=True)
    parser.add_argument("--tessdata", type=Path, required=True)
    parser.add_argument("--mode", choices=["auto", "ocr"], default="auto")
    parser.add_argument("--dpi", type=int, choices=[200, 250, 300, 350, 400], default=300)
    args = parser.parse_args()
    if not args.inbox.is_dir():
        raise SystemExit("Inbox does not exist")
    args.output.mkdir(parents=True, exist_ok=True)
    failed = 0
    for pdf in sorted(args.inbox.glob("*.pdf")):
        try:
            info = run_document(pdf, args.output, args.tesseract, args.tessdata,
                                dpi=args.dpi, mode=args.mode)
            print(json.dumps(info, ensure_ascii=False))
        except Exception as exc:
            failed += 1
            print(f"ERROR {pdf.name}: {exc}", file=sys.stderr)
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
