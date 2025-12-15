from transformers import pipeline
from sentence_transformers import SentenceTransformer
import logging
from typing import List, Dict, Any
import numpy as np

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self):
        # Carregamento lazy para subir o servidor rápido; modelos são carregados no primeiro uso.
        self.summarizer = None
        self.embedder = None
        self.summarizer_model = "sshleifer/distilbart-cnn-12-6"
        self.embedder_model = "paraphrase-multilingual-MiniLM-L12-v2"
        logger.info("LLMService inicializado em modo lazy (modelos carregados no primeiro uso).")

    def _ensure_summarizer(self):
        if self.summarizer is not None:
            return
        try:
            self.summarizer = pipeline(
                "summarization",
                model=self.summarizer_model,
                device=-1,
                model_kwargs={"torch_dtype": "auto"}
            )
            logger.info(f"Modelo de sumarização carregado com sucesso: {self.summarizer_model}")
        except Exception as e:
            logger.warning(f"Erro ao carregar modelo de sumarização: {str(e)}")
            logger.info("Fallback para sumarização simples baseada em keywords.")
            self.summarizer = None

    def _ensure_embedder(self):
        if self.embedder is not None:
            return
        try:
            self.embedder = SentenceTransformer(self.embedder_model)
            logger.info(f"Modelo de embeddings carregado com sucesso: {self.embedder_model}")
        except Exception as e:
            logger.error(f"Erro ao carregar modelo de embeddings: {str(e)}")
            self.embedder = None

    def _chunk_text(self, text: str, chunk_size: int = 1200, overlap: int = 200) -> List[str]:
        """
        Quebra texto longo em blocos com sobreposição para cobrir o currículo inteiro no ranking.
        """
        if not text:
            return []
        chunks = []
        start = 0
        length = len(text)
        while start < length:
            end = min(start + chunk_size, length)
            chunks.append(text[start:end])
            if end == length:
                break
            start = end - overlap  # sobreposição para não perder contexto
        return chunks
    
    async def generate_summaries(self, texts: List[str], filenames: List[str]) -> List[Dict[str, Any]]:
        """
        Gera sumários individuais para cada currículo.
        
        Args:
            texts: Lista de textos extraídos dos currículos
            filenames: Lista de nomes dos arquivos
        
        Returns:
            Lista de dicionários com filename e summary
        """
        summaries = []
        
        for text, filename in zip(texts, filenames):
            try:
                if not text or not text.strip():
                    summaries.append({
                        "filename": filename,
                        "summary": "Não foi possível extrair texto deste documento."
                    })
                    continue
                
                self._ensure_summarizer()
                if self.summarizer:
                    try:
                        # Considera mais texto (até ~6000 chars) para sumário mais completo.
                        text_for_summary = text[:6000]
                        word_count = len(text_for_summary.split())
                        if word_count == 0:
                            raise ValueError("Texto vazio após split.")
                        max_length = min(220, max(word_count // 2, 60))
                        min_length = max(30, max_length // 3)
                        
                        summary = self.summarizer(
                            text_for_summary,
                            max_length=max_length,
                            min_length=min_length,
                            do_sample=False
                        )[0]['summary_text']
                    except Exception as se:
                        logger.warning(f"Summarizer falhou para {filename}: {se}. Usando fallback simples.")
                        summary = self._simple_summary(text)
                else:
                    summary = self._simple_summary(text)
                
                summaries.append({
                    "filename": filename,
                    "summary": summary
                })
            except Exception as e:
                logger.error(f"Erro ao gerar sumário para {filename}: {str(e)}")
                summaries.append({
                    "filename": filename,
                    "summary": f"Erro ao processar: {str(e)}"
                })
        
        return summaries
    
    async def answer_query(self, texts: List[str], filenames: List[str], query: str) -> Dict[str, Any]:
        """
        Responde uma query sobre os currículos e retorna os que melhor se enquadram.
        
        Args:
            texts: Lista de textos extraídos dos currículos
            filenames: Lista de nomes dos arquivos
            query: Query sobre os currículos
        
        Returns:
            Dicionário com matching_cvs e justification
        """
        try:
            if not texts or not any(text.strip() for text in texts):
                return {
                    "matching_cvs": [],
                    "justification": "Nenhum texto válido encontrado nos documentos."
                }
            
            self._ensure_embedder()
            if not self.embedder:
                return {
                    "matching_cvs": [],
                    "justification": "Modelo de embeddings não pôde ser carregado."
                }

            query_embedding = self.embedder.encode(query, convert_to_numpy=True)
            
            scores = []
            previews = []
            for text in texts:
                if text and text.strip():
                    chunks = self._chunk_text(text, chunk_size=1200, overlap=200)
                    if not chunks:
                        scores.append(0.0)
                        previews.append("")
                        continue
                    best_score = -1.0
                    best_chunk = chunks[0]
                    for chunk in chunks:
                        chunk_emb = self.embedder.encode(chunk, convert_to_numpy=True)
                        sim = np.dot(query_embedding, chunk_emb) / (
                            np.linalg.norm(query_embedding) * np.linalg.norm(chunk_emb)
                        )
                        if sim > best_score:
                            best_score = sim
                            best_chunk = chunk
                    scores.append(float(best_score))
                    # preview mais generoso, mostra o melhor bloco
                    previews.append(best_chunk[:800] + "..." if len(best_chunk) > 800 else best_chunk)
                else:
                    scores.append(0.0)
                    previews.append("")
            
            ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
            
            matching_cvs = []
            for idx in ranked_indices[:3]:
                matching_cvs.append({
                    "filename": filenames[idx],
                    "relevance_score": round(scores[idx], 3),
                    "preview": previews[idx] if previews[idx] else (texts[idx][:800] + "..." if len(texts[idx]) > 800 else texts[idx])
                })
            
            justification = self._generate_justification(matching_cvs, query)
            
            return {
                "matching_cvs": matching_cvs,
                "justification": justification
            }
        except Exception as e:
            logger.error(f"Erro ao processar query: {str(e)}")
            return {
                "matching_cvs": [],
                "justification": f"Erro ao processar query: {str(e)}"
            }
    
    def _simple_summary(self, text: str, max_sentences: int = 5) -> str:
        """Gera um sumário simples quando o modelo de sumarização não está disponível."""
        sentences = text.split('.')
        important_sentences = []
        
        keywords = ['experiência', 'experiencia', 'formação', 'formacao', 'habilidades', 
                   'competências', 'competencias', 'projetos', 'tecnologias', 'anos']
        
        for sentence in sentences:
            if any(keyword in sentence.lower() for keyword in keywords):
                important_sentences.append(sentence.strip())
                if len(important_sentences) >= max_sentences:
                    break
        
        if important_sentences:
            return '. '.join(important_sentences) + '.'
        else:
            return text[:300] + "..." if len(text) > 300 else text
    
    def _generate_justification(self, matching_cvs: List[Dict[str, Any]], query: str) -> str:
        """Gera uma justificativa para os currículos selecionados."""
        if not matching_cvs:
            return "Nenhum currículo encontrado que corresponda significativamente à query fornecida."
        
        filenames = [cv['filename'] for cv in matching_cvs]
        scores = [cv['relevance_score'] for cv in matching_cvs]
        
        justification = f"Com base na query '{query}', os seguintes currículos foram identificados como mais relevantes:\n\n"
        
        for i, cv in enumerate(matching_cvs, 1):
            justification += f"{i}. {cv['filename']} (relevância: {cv['relevance_score']:.1%})\n"
        
        max_score = max(scores)
        if max_score > 0.7:
            justification += "\nEstes currículos apresentam alta correspondência com os requisitos solicitados."
        elif max_score > 0.5:
            justification += "\nEstes currículos apresentam correspondência moderada com os requisitos solicitados."
        elif max_score > 0.2:
            justification += "\nEstes currículos apresentam correspondência baixa; considere ajustar a query para termos mais específicos."
        else:
            justification += "\nA correspondência é muito baixa; refine a query (ex.: inclua tecnologias, senioridade, língua, localização)."
        
        return justification

