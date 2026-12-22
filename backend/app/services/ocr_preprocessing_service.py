import io
import logging
from dataclasses import dataclass, field

import cv2
import fitz  # PyMuPDF
import numpy as np
from PIL import Image, ImageOps

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class PreprocessedDocument:
    """Result of PDF text extraction / PDF-to-image rendering / image preprocessing."""

    is_digital_pdf: bool
    digital_text: str | None
    page_count: int
    images: list[Image.Image] = field(default_factory=list)
    preprocessing_steps: list[str] = field(default_factory=list)
    extraction_method: str = "image_ocr"
    warnings: list[str] = field(default_factory=list)


class OcrPreprocessingService:
    """Prepares PDF and image documents securely in-memory for OCR or direct text extraction."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def preprocess_image_bytes(self, image_bytes: bytes) -> tuple[Image.Image, list[str]]:
        """Decode an image and enhance contrast/clarity using OpenCV and Pillow."""
        steps: list[str] = []
        with Image.open(io.BytesIO(image_bytes)) as pil_img:
            pil_rgb = ImageOps.exif_transpose(pil_img).convert("RGB")
            steps.append("pillow_decode_exif_orient")

        np_img = np.array(pil_rgb)
        try:
            gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
            steps.append("opencv_grayscale")

            h, w = gray.shape[:2]
            if w < 1500 or h < 900:
                scale = max(1600 / max(w, 1), 1000 / max(h, 1), 1.33)
                scale = min(scale, 2.5)
                gray = cv2.resize(
                    gray,
                    (int(w * scale), int(h * scale)),
                    interpolation=cv2.INTER_CUBIC,
                )
                steps.append("opencv_upscale")

            return Image.fromarray(gray), steps
        except Exception as exc:  # pragma: no cover - safe fallback for unusual image arrays
            logger.warning("OpenCV preprocessing fallback to Pillow grayscale: %s", exc)
            gray_pil = ImageOps.autocontrast(pil_rgb.convert("L"))
            steps.append("pillow_autocontrast_fallback")
            return gray_pil, steps

    def prepare_document(self, *, file_bytes: bytes, mime_type: str) -> PreprocessedDocument:
        """
        Inspect MIME format:
        - PDF: extract embedded text via PyMuPDF; if scanned/empty, render pages to preprocessed images.
        - Image (JPG/JPEG/PNG): preprocess via OpenCV/Pillow.
        """
        normalized_mime = (mime_type or "").split(";")[0].strip().lower()

        if normalized_mime == "application/pdf":
            return self._prepare_pdf(file_bytes)

        if normalized_mime in {"image/jpeg", "image/jpg", "image/png"}:
            processed_img, steps = self.preprocess_image_bytes(file_bytes)
            return PreprocessedDocument(
                is_digital_pdf=False,
                digital_text=None,
                page_count=1,
                images=[processed_img],
                preprocessing_steps=steps,
                extraction_method="image_ocr",
            )

        raise ValueError(f"Unsupported MIME type for OCR preprocessing: {mime_type}")

    def _prepare_pdf(self, pdf_bytes: bytes) -> PreprocessedDocument:
        warnings: list[str] = []
        with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf_doc:
            total_pages = pdf_doc.page_count
            if total_pages == 0:
                raise ValueError("Uploaded PDF contains zero pages.")

            page_texts: list[str] = []
            max_pages = min(total_pages, self.settings.OCR_MAX_PDF_PAGES)
            if total_pages > max_pages:
                warnings.append(
                    f"PDF has {total_pages} pages; processed the first {max_pages} pages."
                )

            for idx in range(max_pages):
                page = pdf_doc.load_page(idx)
                page_texts.append((page.get_text("text") or "").strip())

            combined_text = "\n\n".join(t for t in page_texts if t).strip()
            non_ws_len = len("".join(combined_text.split()))

            if non_ws_len >= self.settings.OCR_MIN_PDF_TEXT_CHARS:
                return PreprocessedDocument(
                    is_digital_pdf=True,
                    digital_text=combined_text,
                    page_count=total_pages,
                    images=[],
                    preprocessing_steps=["pymupdf_text_extraction"],
                    extraction_method="pymupdf_text",
                    warnings=warnings,
                )

            # Scanned / image-only PDF: render each page via PyMuPDF and preprocess
            rendered_images: list[Image.Image] = []
            steps_recorded: list[str] = ["pymupdf_page_render"]
            for idx in range(max_pages):
                page = pdf_doc.load_page(idx)
                pix = page.get_pixmap(dpi=self.settings.OCR_PDF_DPI, alpha=False)
                img_bytes = pix.tobytes("png")
                processed_img, img_steps = self.preprocess_image_bytes(img_bytes)
                rendered_images.append(processed_img)
                if idx == 0:
                    steps_recorded.extend(img_steps)

            warnings.append(
                "PDF contained minimal selectable text; rendered pages as images for OCR."
            )
            return PreprocessedDocument(
                is_digital_pdf=False,
                digital_text=None,
                page_count=total_pages,
                images=rendered_images,
                preprocessing_steps=steps_recorded,
                extraction_method="pdf_scanned_ocr",
                warnings=warnings,
            )
