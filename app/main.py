from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import uuid
from datetime import datetime
import logging

from app.services.ocr_service import OCRService
from app.services.llm_service import LLMService
from app.services.log_service import LogService
from app.models.schemas import ProcessResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="TechMatch CV Analyzer API",
    description="API para análise inteligente de currículos usando OCR e LLM",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    ocr_service = OCRService()
    llm_service = LLMService()
    log_service = LogService()
except Exception as e:
    logger.error(f"Erro ao inicializar serviços: {str(e)}")
    raise


@app.get("/", tags=["Health"])
async def root():
    return {"message": "TechMatch CV Analyzer API", "status": "running"}


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.post("/api/v1/process", response_model=ProcessResponse, tags=["CV Analysis"])
async def process_documents(
    files: List[UploadFile] = File(...),
    query: Optional[str] = Form(None),
    request_id: str = Form(...),
    user_id: str = Form(...)
):
    """
    Processa múltiplos documentos (PDFs ou imagens) e retorna sumários ou respostas a queries.
    
    - **files**: Lista de arquivos (PDF, JPG, PNG)
    - **query**: Query opcional sobre os currículos. Se não informado, retorna sumários individuais
    - **request_id**: UUID único para rastreamento da requisição
    - **user_id**: Identificador do usuário solicitante
    
    Retorna:
    - Se query não informada: JSON com sumário individual de cada currículo
    - Se query informada: JSON com currículos que melhor se enquadram e justificativas
    """
    try:
        if not files:
            raise HTTPException(status_code=400, detail="Nenhum arquivo fornecido")
        
        if not request_id or not request_id.strip():
            raise HTTPException(status_code=400, detail="request_id é obrigatório")
        
        if not user_id or not user_id.strip():
            raise HTTPException(status_code=400, detail="user_id é obrigatório")
        
        logger.info(f"Processando {len(files)} arquivo(s) para user_id={user_id}, request_id={request_id}")
        
        extracted_texts = []
        file_names = []
        
        for file in files:
            if file.content_type not in ["application/pdf", "image/jpeg", "image/png", "image/jpg"]:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Tipo de arquivo não suportado: {file.content_type}. Use PDF, JPG ou PNG."
                )
            
            content = await file.read()
            text = await ocr_service.extract_text(file.filename, content, file.content_type)
            extracted_texts.append(text)
            file_names.append(file.filename)
        
        timestamp = datetime.utcnow()
        
        if query:
            result = await llm_service.answer_query(extracted_texts, file_names, query)
            response_data = {
                "request_id": request_id,
                "user_id": user_id,
                "timestamp": timestamp.isoformat(),
                "query": query,
                "result": result,
                "files_processed": file_names
            }
        else:
            summaries = await llm_service.generate_summaries(extracted_texts, file_names)
            response_data = {
                "request_id": request_id,
                "user_id": user_id,
                "timestamp": timestamp.isoformat(),
                "summaries": summaries,
                "files_processed": file_names
            }
        
        await log_service.save_log(
            request_id=request_id,
            user_id=user_id,
            timestamp=timestamp,
            query=query,
            result=response_data.get("result") or response_data.get("summaries")
        )
        
        return ProcessResponse(**response_data)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao processar documentos: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Erro ao processar documentos: {str(e)}")


@app.get("/api/v1/logs", tags=["Logs"])
async def get_logs(
    user_id: Optional[str] = None,
    request_id: Optional[str] = None,
    limit: int = 100
):
    """
    Retorna logs de uso da ferramenta.
    
    - **user_id**: Filtrar por usuário (opcional)
    - **request_id**: Filtrar por request_id específico (opcional)
    - **limit**: Limite de resultados (padrão: 100)
    """
    try:
        logs = await log_service.get_logs(user_id=user_id, request_id=request_id, limit=limit)
        return {"logs": logs, "count": len(logs)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao buscar logs: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

