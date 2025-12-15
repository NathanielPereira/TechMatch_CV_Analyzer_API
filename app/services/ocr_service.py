import easyocr
import io
from PIL import Image
from PyPDF2 import PdfReader
from pdf2image import convert_from_bytes
import logging

# Compatibilidade Pillow >=10 (ANTIALIAS removido)
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS

logger = logging.getLogger(__name__)


class OCRService:
    def __init__(self):
        # Carregamento lazy para evitar bloquear a subida do servidor.
        self.reader = None
        logger.info("OCRService inicializado em modo lazy (EasyOCR carregado no primeiro uso).")

    def _ensure_reader(self):
        if self.reader is not None:
            return
        logger.info("Inicializando EasyOCR...")
        self.reader = easyocr.Reader(['pt', 'en'], gpu=False)
        logger.info("EasyOCR inicializado com sucesso")

    async def extract_text(self, filename: str, content: bytes, content_type: str) -> str:
        """
        Extrai texto de um arquivo PDF ou imagem usando OCR.
        
        Args:
            filename: Nome do arquivo
            content: Conteúdo binário do arquivo
            content_type: Tipo MIME do arquivo
        
        Returns:
            Texto extraído do documento
        """
        try:
            self._ensure_reader()
            if content_type == "application/pdf":
                return await self._extract_from_pdf(content)
            elif content_type in ["image/jpeg", "image/png", "image/jpg"]:
                return await self._extract_from_image(content)
            else:
                raise ValueError(f"Tipo de arquivo não suportado: {content_type}")
        except Exception as e:
            logger.error(f"Erro ao extrair texto de {filename}: {str(e)}")
            raise
    
    async def _extract_from_pdf(self, content: bytes) -> str:
        """Extrai texto de um PDF."""
        try:
            self._ensure_reader()
            pdf_reader = PdfReader(io.BytesIO(content))
            text_parts = []
            
            for page_num, page in enumerate(pdf_reader.pages):
                text = page.extract_text()
                if text.strip():
                    text_parts.append(text)
                else:
                    try:
                        images = convert_from_bytes(content, first_page=page_num+1, last_page=page_num+1)
                        if images:
                            image_bytes = io.BytesIO()
                            images[0].save(image_bytes, format='PNG')
                            image_bytes.seek(0)
                            ocr_text = self.reader.readtext(image_bytes.getvalue())
                            page_text = ' '.join([item[1] for item in ocr_text])
                            text_parts.append(page_text)
                    except Exception as e:
                        logger.warning(f"Erro ao processar página {page_num+1} com OCR: {str(e)}")
                        continue
            
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f"Erro ao processar PDF: {str(e)}")
            raise
    
    async def _extract_from_image(self, content: bytes) -> str:
        """Extrai texto de uma imagem usando OCR."""
        try:
            self._ensure_reader()
            image = Image.open(io.BytesIO(content))
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            image_bytes = io.BytesIO()
            image.save(image_bytes, format='PNG')
            image_bytes.seek(0)
            
            results = self.reader.readtext(image_bytes.getvalue())
            text = ' '.join([item[1] for item in results])
            
            return text
        except Exception as e:
            logger.error(f"Erro ao processar imagem: {str(e)}")
            raise

