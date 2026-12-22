import hashlib
import io
import ipaddress
import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.core.config import get_settings
from app.rag.text_cleaner import clean_extracted_text


@dataclass
class ExtractedDocument:
    """Normalized document extracted from PDF, HTML, or structured JSON."""

    title: str
    content: str
    source_url: str
    document_type: str
    content_hash: str


def compute_content_hash(content: str) -> str:
    """Compute SHA-256 digest for duplicate document/chunk detection."""
    return hashlib.sha256(content.strip().encode("utf-8")).hexdigest()


def is_approved_source_url(url: str, approved_domains: list[str] | None = None) -> bool:
    """
    Validate that an external source URL uses HTTPS/HTTP and belongs to an
    approved government domain, blocking SSRF to private/loopback addresses.
    """
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False

    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        return False

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in {"localhost", "127.0.0.1", "::1"}:
        return False

    try:
        ip_obj = ipaddress.ip_address(hostname)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            return False
    except ValueError:
        pass

    domains = approved_domains or get_settings().approved_domains_list
    return any(hostname == domain or hostname.endswith(f".{domain}") for domain in domains)


def extract_text_from_pdf_bytes(pdf_bytes: bytes, source_url: str, title: str = "") -> ExtractedDocument:
    """Extract and clean text from PDF bytes using PyPDF."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages_text: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages_text.append(page_text)

    cleaned = clean_extracted_text("\n".join(pages_text))
    doc_title = title.strip() or (reader.metadata.title if reader.metadata and reader.metadata.title else "") or "Official Scheme Document"
    return ExtractedDocument(
        title=doc_title[:255],
        content=cleaned,
        source_url=source_url,
        document_type="official_guideline_pdf",
        content_hash=compute_content_hash(cleaned),
    )


def extract_text_from_html(html_content: str, source_url: str) -> ExtractedDocument:
    """Parse permitted HTML pages via BeautifulSoup and extract main textual content."""
    soup = BeautifulSoup(html_content, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "aside"]):
        tag.decompose()

    title_tag = soup.find("title")
    title = clean_extracted_text(title_tag.get_text(" ", strip=True)) if title_tag else "Official Government Portal Page"

    main_node = soup.find("main") or soup.find("article") or soup.body or soup
    raw_text = main_node.get_text("\n", strip=True)
    cleaned = clean_extracted_text(raw_text)

    return ExtractedDocument(
        title=title[:255] or "Official Government Portal Page",
        content=cleaned,
        source_url=source_url,
        document_type="official_webpage",
        content_hash=compute_content_hash(cleaned),
    )


def load_schemes_from_json(json_payload: str | list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Parse structured official scheme JSON data."""
    if isinstance(json_payload, str):
        parsed = json.loads(json_payload)
    else:
        parsed = json_payload

    if not isinstance(parsed, list):
        raise ValueError("Scheme JSON payload must be a list of scheme objects.")
    return parsed


def fetch_approved_source_document(url: str, timeout_seconds: float = 15.0) -> ExtractedDocument:
    """Fetch an approved official scheme URL (HTML or PDF) safely."""
    if not is_approved_source_url(url):
        raise ValueError(
            f"Source URL '{url}' is not on the approved government domain allowlist."
        )

    with httpx.Client(timeout=timeout_seconds, follow_redirects=False) as client:
        response = client.get(
            url,
            headers={"User-Agent": "GovBenefitDiscoveryAssistant/1.0"},
        )
        response.raise_for_status()

    content_type = response.headers.get("content-type", "").lower()
    if "application/pdf" in content_type or url.lower().endswith(".pdf"):
        return extract_text_from_pdf_bytes(response.content, source_url=url)
    return extract_text_from_html(response.text, source_url=url)
