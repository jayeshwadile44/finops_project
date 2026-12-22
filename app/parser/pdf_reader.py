import pdfplumber
from typing import List
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

class PDFReader:
    @staticmethod
    def extract_text(pdf_path: str) -> str:
        """Extracts all text from a PDF file."""
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                if len(pdf.pages) > 50:
                    raise ValueError("Maximum 50 pages")
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text
        except Exception as e:
            logger.error(f"Failed to extract text from {pdf_path}: {e}")
            return ""
