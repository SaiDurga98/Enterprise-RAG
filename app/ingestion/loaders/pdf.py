import logfire
from pypdf import PdfReader


def parse_pdf(file_path: str) -> str:
    """
    Extract text from a PDF using pypdf, with pdfplumber
    fallback for blank pages. Preserves page order.
    """
    with logfire.span("PDF Parsing (local)", filename=file_path):
        try:
            reader = PdfReader(file_path)
            total_pages = len(reader.pages)
            logfire.info(f"PDF has {total_pages} pages.")

            # Dict keyed by page number keeps order fixable
            pages_text: dict[int, str] = {}
            blank_pages: list[int] = []

            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    pages_text[i + 1] = text
                else:
                    blank_pages.append(i + 1)

            if blank_pages:
                logfire.info(f"pypdf blank on pages {blank_pages} - retrying with pdfplumber.")
                try:
                    import pdfplumber
                    with pdfplumber.open(file_path) as pdf:
                        for page_num in blank_pages:
                            fallback_text = pdf.pages[page_num - 1].extract_text() or ""
                            if fallback_text.strip():
                                pages_text[page_num] = fallback_text
                except Exception as plumber_err:
                    logfire.warning(f"pdfplumber fallback failed: {plumber_err}")

            # Sort by page number so text is in reading order
            full_text = "\n".join(pages_text[n] for n in sorted(pages_text))

            if not full_text.strip():
                logfire.warning(f"No text extracted from {file_path}. File may be fully image-based (scanned) - consider OCR.")
            else:
                logfire.info(f"Extracted {len(full_text)} characters from {sorted(pages_text)} of {total_pages} pages.")

            return full_text

        except Exception as e:
            logfire.error(f"PDF Parse Failed for {file_path}: {e}")
            raise 