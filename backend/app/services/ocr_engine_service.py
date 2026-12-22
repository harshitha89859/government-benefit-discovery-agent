import logging
import os
import shutil
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class OCREngineUnavailableError(RuntimeError):
    """Raised when the configured OCR engine binary or package is unavailable."""


@dataclass
class OcrEngineOutput:
    text: str
    confidence: float | None
    engine_name: str
    warnings: list[str] = field(default_factory=list)


def resolve_tesseract_command(configured_cmd: str = "") -> str | None:
    """Locate the Tesseract executable via explicit configuration, PATH, or standard install paths."""
    if configured_cmd and configured_cmd.strip():
        candidate = configured_cmd.strip()
        if os.path.isfile(candidate) or shutil.which(candidate):
            return candidate
        return None

    in_path = shutil.which("tesseract")
    if in_path:
        return in_path

    common_windows_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for path in common_windows_paths:
        if os.path.isfile(path):
            return path
    return None


class OcrEngineService:
    """Runs local OCR on preprocessed page images using Tesseract OCR (primary) or optional EasyOCR."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def extract_text_from_images(self, images: list[Image.Image]) -> OcrEngineOutput:
        if not images:
            return OcrEngineOutput(
                text="",
                confidence=0.0,
                engine_name=self.settings.OCR_PRIMARY_ENGINE,
                warnings=["No image frames were available for OCR extraction."],
            )

        engine_choice = (self.settings.OCR_PRIMARY_ENGINE or "tesseract").strip().lower()
        if engine_choice == "easyocr":
            return self._run_easyocr(images)
        return self._run_tesseract(images)

    def _run_tesseract(self, images: list[Image.Image]) -> OcrEngineOutput:
        try:
            import pytesseract
            from pytesseract import Output, TesseractNotFoundError
        except ImportError as exc:  # pragma: no cover
            raise OCREngineUnavailableError(
                "pytesseract Python package is not installed. Install pytesseract to run OCR."
            ) from exc

        cmd = resolve_tesseract_command(self.settings.TESSERACT_CMD)
        if not cmd:
            raise OCREngineUnavailableError(
                "Tesseract OCR executable was not found on this host. Install Tesseract OCR "
                "and set TESSERACT_CMD in backend/.env, or upload a digital searchable PDF."
            )
        pytesseract.pytesseract.tesseract_cmd = cmd

        page_texts: list[str] = []
        confidences: list[float] = []
        warnings: list[str] = []

        try:
            for idx, img in enumerate(images, start=1):
                data = pytesseract.image_to_data(img, config="--psm 6", output_type=Output.DICT)
                page_confs: list[float] = []
                for raw_conf, raw_word in zip(
                    data.get("conf", []), data.get("text", []), strict=False
                ):
                    if not str(raw_word).strip():
                        continue
                    try:
                        val = float(raw_conf)
                    except (TypeError, ValueError):
                        continue
                    if val >= 0:
                        page_confs.append(val)

                text = pytesseract.image_to_string(img, config="--psm 6") or ""
                cleaned = text.strip()

                # Sparse/textured ID cards (like Aadhaar) often yield much better recall in --psm 11
                if len(cleaned) < 120:
                    sparse_text = (pytesseract.image_to_string(img, config="--psm 11") or "").strip()
                    if len(sparse_text) > len(cleaned):
                        if cleaned:
                            existing_lines = {ln.strip() for ln in cleaned.splitlines() if ln.strip()}
                            extra_lines = [
                                ln.strip()
                                for ln in sparse_text.splitlines()
                                if ln.strip() and ln.strip() not in existing_lines
                            ]
                            cleaned = (cleaned + "\n" + "\n".join(extra_lines)).strip()
                        else:
                            cleaned = sparse_text
                        sparse_data = pytesseract.image_to_data(
                            img, config="--psm 11", output_type=Output.DICT
                        )
                        sparse_confs = []
                        for raw_conf, raw_word in zip(
                            sparse_data.get("conf", []),
                            sparse_data.get("text", []),
                            strict=False,
                        ):
                            if not str(raw_word).strip():
                                continue
                            try:
                                v = float(raw_conf)
                            except (TypeError, ValueError):
                                continue
                            if v >= 0:
                                sparse_confs.append(v)
                        if sparse_confs:
                            page_confs = sparse_confs

                if page_confs:
                    confidences.extend(page_confs)

                if not cleaned:
                    warnings.append(f"No readable text was detected on page {idx}.")
                else:
                    page_texts.append(cleaned)
        except TesseractNotFoundError as exc:
            raise OCREngineUnavailableError(
                "Tesseract OCR executable could not be executed. Check TESSERACT_CMD in backend/.env."
            ) from exc
        except Exception as exc:
            raise RuntimeError(f"Tesseract OCR processing failed: {exc}") from exc

        avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else None
        if avg_conf is not None and avg_conf < self.settings.OCR_MIN_CONFIDENCE:
            warnings.append(
                f"Low OCR confidence ({avg_conf}%). Please review every extracted field carefully."
            )

        return OcrEngineOutput(
            text="\n\n".join(page_texts).strip(),
            confidence=avg_conf,
            engine_name="tesseract",
            warnings=warnings,
        )

    def _run_easyocr(self, images: list[Image.Image]) -> OcrEngineOutput:
        try:
            import easyocr  # type: ignore
        except ImportError as exc:
            raise OCREngineUnavailableError(
                "EasyOCR is configured as primary engine but is not installed. "
                "Install easyocr or set OCR_PRIMARY_ENGINE=tesseract."
            ) from exc

        reader = easyocr.Reader(["en"], gpu=False)
        page_texts: list[str] = []
        confidences: list[float] = []
        warnings: list[str] = []

        for idx, img in enumerate(images, start=1):
            results = reader.readtext(np.array(img))
            lines: list[str] = []
            for _bbox, txt, prob in results:
                if str(txt).strip():
                    lines.append(str(txt).strip())
                try:
                    confidences.append(float(prob) * 100.0)
                except (TypeError, ValueError):
                    pass
            joined = "\n".join(lines).strip()
            if not joined:
                warnings.append(f"No readable text detected by EasyOCR on page {idx}.")
            else:
                page_texts.append(joined)

        avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else None
        return OcrEngineOutput(
            text="\n\n".join(page_texts).strip(),
            confidence=avg_conf,
            engine_name="easyocr",
            warnings=warnings,
        )
