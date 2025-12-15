import requests
import uuid

API_URL = "http://localhost:8000/api/v1/process"

def exemplo_sumarios():
    """Exemplo de uso para gerar sumários sem query"""
    request_id = str(uuid.uuid4())
    user_id = "fabio123"
    
    files = [
        ('files', ('curriculo1.pdf', open('curriculo1.pdf', 'rb'), 'application/pdf')),
        ('files', ('curriculo2.jpg', open('curriculo2.jpg', 'rb'), 'image/jpeg'))
    ]
    
    data = {
        'request_id': request_id,
        'user_id': user_id
    }
    
    response = requests.post(API_URL, files=files, data=data)
    print(f"Status: {response.status_code}")
    print(f"Resposta: {response.json()}")
    
    for file_tuple in files:
        file_tuple[1][1].close()

def exemplo_query():
    """Exemplo de uso com query"""
    request_id = str(uuid.uuid4())
    user_id = "fabio123"
    
    query = "Qual desses currículos se enquadra melhor para a vaga de Engenheiro de Software com requisitos: Python, Django, PostgreSQL, 3+ anos de experiência?"
    
    files = [
        ('files', ('curriculo1.pdf', open('curriculo1.pdf', 'rb'), 'application/pdf')),
        ('files', ('curriculo2.pdf', open('curriculo2.pdf', 'rb'), 'application/pdf'))
    ]
    
    data = {
        'request_id': request_id,
        'user_id': user_id,
        'query': query
    }
    
    response = requests.post(API_URL, files=files, data=data)
    print(f"Status: {response.status_code}")
    print(f"Resposta: {response.json()}")
    
    for file_tuple in files:
        file_tuple[1][1].close()

if __name__ == "__main__":
    print("Exemplo 1: Gerar sumários")
    exemplo_sumarios()
    
    print("\nExemplo 2: Responder query")
    exemplo_query()

