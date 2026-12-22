"""Regression tests for the local OCR queue (synthetic PDFs only)."""
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pymupdf
from scripts.ocr_queue import run_document

NATIVE = "Documento sintetico de prueba con texto nativo. Numero de control: 123456. No publicar."
OCR = "Documento sintetico reconocido por OCR local. Numero de control: 123456. No publicar."

class OCRQueueTests(unittest.TestCase):
    def test_native_scanned_and_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            tessdata = base / "tessdata"
            tessdata.mkdir()
            (tessdata / "spa.traineddata").write_bytes(b"test-only")
            out = base / "out"
            native = base / "native.pdf"
            scanned = base / "scanned.pdf"
            doc = pymupdf.open()
            page = doc.new_page()
            page.insert_text((40, 50), NATIVE)
            doc.save(native)
            pix = page.get_pixmap()
            scan = pymupdf.open()
            scan_page = scan.new_page(width=page.rect.width, height=page.rect.height)
            scan_page.insert_image(scan_page.rect, pixmap=pix)
            scan.save(scanned)
            scan.close()
            doc.close()
            before = hashlib.sha256(scanned.read_bytes()).hexdigest()
            calls = []
            def fake(args, **kwargs):
                if args[-1] == "--version":
                    return subprocess.CompletedProcess(args, 0, "tesseract synthetic\n", "")
                calls.append(args)
                return subprocess.CompletedProcess(args, 0, OCR, "")
            with patch("scripts.ocr_queue.subprocess.run", side_effect=fake):
                first = run_document(native, out, base/"tesseract", tessdata)
                self.assertEqual(first["ocr_pages"], 0)
                second = run_document(scanned, out, base/"tesseract", tessdata)
                self.assertEqual(second["ocr_pages"], 1)
                self.assertEqual(second["source_sha256"], before)
                self.assertTrue(second["manual_review_required"])
                self.assertIn("123456", (out/second["job_id"]/"text.txt").read_text(encoding="utf-8"))
                self.assertEqual(len(calls), 1)
                self.assertEqual(run_document(scanned, out, base/"tesseract", tessdata), second)
                self.assertEqual(len(calls), 1)
                self.assertEqual(hashlib.sha256(scanned.read_bytes()).hexdigest(), before)
                # Changing PDF bytes invalidates cached page OCR even for the same filename.
                replacement = pymupdf.open()
                replacement.new_page()
                replacement.save(base/"other.pdf")
                replacement.close()
                (base/"other.pdf").replace(scanned)
                new = run_document(scanned, out, base/"tesseract", tessdata)
                self.assertNotEqual(new["job_id"], second["job_id"])
                self.assertEqual(len(calls), 2)

if __name__ == "__main__":
    unittest.main()
