import uuid
import re
from pathlib import Path
from typing import Dict, Any, List
from pypdf import PdfReader
from docx import Document as DocxDocument
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

MAX_FILE_SIZE_MB = 50
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


class DocumentIngestor:
    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP

    def ingest_file(self, file_path: str, user_id: str) -> Dict[str, Any]:
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {file_path.suffix}")
        
        size_mb = file_path.stat().st_size / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            raise ValueError(f"File too large: {size_mb:.1f}MB (max {MAX_FILE_SIZE_MB}MB)")

        text = self._extract_text(file_path)
        text = self._clean_text(text)
        
        chunks = self._chunk_text(text)
        
        version, module = self._parse_metadata(file_path.name)
        
        metadatas = []
        for i, chunk in enumerate(chunks):
            metadatas.append({
                "source": file_path.name,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "version": version,
                "module": module,
            })
        
        logger.info("document_ingested", 
                   user_id=user_id,
                   filename=file_path.name, 
                   chunks=len(chunks),
                   version=version,
                   module=module)
        
        return {
            "chunks": chunks,
            "metadatas": metadatas,
            "version": version,
            "module": module,
        }

    def _extract_text(self, file_path: Path) -> str:
        ext = file_path.suffix.lower()
        
        if ext == ".pdf":
            return self._extract_pdf(file_path)
        elif ext == ".txt":
            return self._extract_txt(file_path)
        elif ext == ".docx":
            return self._extract_docx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    def _extract_pdf(self, file_path: Path) -> str:
        reader = PdfReader(str(file_path))
        text_parts = []
        for page in reader.pages:
            text_parts.append(page.extract_text())
        return "\n\n".join(text_parts)

    def _extract_txt(self, file_path: Path) -> str:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()

    def _extract_docx(self, file_path: Path) -> str:
        doc = DocxDocument(str(file_path))
        return "\n\n".join([para.text for para in doc.paragraphs])

    def _clean_text(self, text: str) -> str:
        text = re.sub(r'\s+', ' ', text)
        
        words = text.split()
        cleaned = []
        for i, word in enumerate(words):
            if i >= 3 and word == words[i-1] == words[i-2] == words[i-3]:
                continue
            cleaned.append(word)
        
        return ' '.join(cleaned)

    def _chunk_text(self, text: str) -> List[str]:
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + self.chunk_size
            
            if end < text_len:
                last_space = text.rfind(' ', start, end)
                if last_space > start:
                    end = last_space
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - self.chunk_overlap if end < text_len else end
        
        return chunks

    def _parse_metadata(self, filename: str) -> tuple[str, str]:
        version_match = re.search(r'v?(\d+\.\d+)', filename)
        version = version_match.group(1) if version_match else "unversioned"
        
        module_patterns = {
            "api": r'\bapi\b',
            "deployment": r'\b(deploy|deployment)\b',
            "configuration": r'\b(config|configuration)\b',
            "authentication": r'\b(auth|authentication)\b',
        }
        
        module = "general"
        for mod_name, pattern in module_patterns.items():
            if re.search(pattern, filename, re.IGNORECASE):
                module = mod_name
                break
        
        return version, module


document_ingestor = DocumentIngestor()
