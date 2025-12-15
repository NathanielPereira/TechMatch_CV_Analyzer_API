# TechMatch CV Analyzer API

API para análise inteligente de currículos usando OCR e LLM, desenvolvida para automatizar o processo de análise de currículos em PDFs e imagens.

## Funcionalidades

- Extração de texto de PDFs e imagens (JPG/PNG) usando OCR (EasyOCR)
- Geração automática de sumários para cada currículo
- Resposta a queries sobre os currículos com ranking de relevância
- Logging de todas as requisições em MongoDB para auditoria
- API REST documentada com Swagger/OpenAPI

## Requisitos

- Docker e Docker Compose instalados
- Python 3.11+ (para desenvolvimento local)

## Instalação e Execução

### Usando Docker Compose (Recomendado)

1. Clone o repositório ou navegue até o diretório do projeto

2. Execute o comando para construir e iniciar os containers:

```bash
docker-compose up --build
```

3. A API estará disponível em `http://localhost:8000`

4. A documentação interativa (Swagger) estará disponível em `http://localhost:8000/docs`

### Execução Local (Desenvolvimento)

1. Instale as dependências:

```bash
pip install -r requirements.txt
```

2. Certifique-se de que o MongoDB está rodando localmente ou configure as variáveis de ambiente:

```bash
export MONGODB_HOST=localhost
export MONGODB_PORT=27017
export MONGODB_DB=cvanalyzer
```

3. Execute a aplicação:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Uso da API

### Endpoint Principal: `/api/v1/process`

Processa múltiplos documentos e retorna sumários ou responde a queries.

**Método:** POST

**Content-Type:** multipart/form-data

**Parâmetros:**
- `files`: Lista de arquivos (PDF, JPG, PNG) - obrigatório
- `query`: Query sobre os currículos - opcional
- `request_id`: UUID único para rastreamento - obrigatório
- `user_id`: Identificador do usuário - obrigatório

**Exemplo 1: Gerar sumários (sem query)**

```bash
curl -X POST "http://localhost:8000/api/v1/process" \
  -F "files=@curriculo1.pdf" \
  -F "files=@curriculo2.jpg" \
  -F "request_id=550e8400-e29b-41d4-a716-446655440000" \
  -F "user_id=fabio123"
```

**Resposta:**

```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "fabio123",
  "timestamp": "2024-01-15T10:30:00",
  "summaries": [
    {
      "filename": "curriculo1.pdf",
      "summary": "Resumo do currículo 1..."
    },
    {
      "filename": "curriculo2.jpg",
      "summary": "Resumo do currículo 2..."
    }
  ],
  "files_processed": ["curriculo1.pdf", "curriculo2.jpg"]
}
```

**Exemplo 2: Responder query**

```bash
curl -X POST "http://localhost:8000/api/v1/process" \
  -F "files=@curriculo1.pdf" \
  -F "files=@curriculo2.pdf" \
  -F "query=Qual desses currículos se enquadra melhor para a vaga de Engenheiro de Software com requisitos: Python, Django, PostgreSQL, 3+ anos de experiência?" \
  -F "request_id=550e8400-e29b-41d4-a716-446655440001" \
  -F "user_id=fabio123"
```

**Resposta:**

```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440001",
  "user_id": "fabio123",
  "timestamp": "2024-01-15T10:35:00",
  "query": "Qual desses currículos se enquadra melhor para a vaga de Engenheiro de Software...",
  "result": {
    "matching_cvs": [
      {
        "filename": "curriculo1.pdf",
        "relevance_score": 0.85,
        "preview": "Texto extraído do currículo..."
      }
    ],
    "justification": "Com base na query, os seguintes currículos foram identificados..."
  },
  "files_processed": ["curriculo1.pdf", "curriculo2.pdf"]
}
```

### Endpoint de Logs: `/api/v1/logs`

Retorna logs de uso da ferramenta.

**Método:** GET

**Parâmetros de Query:**
- `user_id`: Filtrar por usuário (opcional)
- `request_id`: Filtrar por request_id específico (opcional)
- `limit`: Limite de resultados (padrão: 100)

**Exemplo:**

```bash
curl "http://localhost:8000/api/v1/logs?user_id=fabio123&limit=50"
```

## Estrutura do Projeto

```
.
├── app/
│   ├── __init__.py
│   ├── main.py                 # Aplicação FastAPI principal
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py          # Modelos Pydantic
│   └── services/
│       ├── __init__.py
│       ├── ocr_service.py      # Serviço de OCR
│       ├── llm_service.py       # Serviço de LLM
│       └── log_service.py       # Serviço de logging
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Tecnologias Utilizadas

- **FastAPI**: Framework web moderno e rápido para Python
- **EasyOCR**: Biblioteca de OCR para extração de texto de imagens
- **PyPDF2**: Extração de texto de PDFs
- **Transformers (Hugging Face)**: Modelos de LLM para sumarização
- **Sentence Transformers**: Embeddings para busca semântica
- **MongoDB**: Banco de dados não relacional para logs
- **Docker**: Containerização da aplicação

## Documentação da API

A documentação interativa da API está disponível em:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Notas Importantes

- Os documentos enviados não são armazenados permanentemente, apenas os logs de uso
- O primeiro uso pode demorar alguns segundos para carregar os modelos de ML
- Para melhor performance, recomenda-se usar GPU (configurar no Dockerfile se disponível)
- Os modelos de LLM são carregados na memória, então o consumo de RAM pode ser alto

## Troubleshooting

### Erro ao conectar ao MongoDB

Verifique se o serviço MongoDB está rodando:

```bash
docker-compose ps
```

### Erro ao processar PDFs

Certifique-se de que o poppler-utils está instalado (já incluído no Dockerfile).

### Modelos não carregam

Os modelos são baixados automaticamente na primeira execução. Verifique sua conexão com a internet.

## Licença

Este projeto foi desenvolvido como teste técnico.

