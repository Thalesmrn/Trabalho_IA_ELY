# 🔧 Guia de Solução de Problemas

## Erro de Conexão com o Servidor

### 1. Verificar se o servidor está rodando

No terminal do VS Code, você deve ver algo como:
```
🚀 Servidor NLQ Chat iniciado!
==================================================
📊 Acesse o frontend em: http://localhost:8000
```

Se não aparecer, execute:
```bash
cd backend
python main.py
```

### 2. Verificar se a porta 8000 está livre

Se aparecer erro de "porta já em uso":
- Feche outros programas usando a porta 8000
- Ou altere a porta no código (linha final do `backend/main.py`)

### 3. Verificar o arquivo CSV

Certifique-se de que o arquivo `dados_anonimizados3.csv` está na **raiz do projeto** (mesmo nível que as pastas `backend` e `frontend`).

### 4. Acessar o frontend

Agora você pode acessar tudo em um único lugar:
- **Frontend**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### 5. Testar a conexão

Abra o navegador e acesse: http://localhost:8000/health

Você deve ver um JSON com informações sobre os dados carregados.

## Erros Comuns

### "ModuleNotFoundError: No module named 'fastapi'"
**Solução**: Instale as dependências:
```bash
pip install -r requirements.txt
```

### "Erro ao carregar dados"
**Solução**: 
- Verifique se o arquivo CSV existe na raiz do projeto
- Verifique se o arquivo não está corrompido
- Tente abrir o arquivo CSV para verificar

### "CORS error" ou "Failed to fetch"
**Solução**: 
- Agora o servidor serve o frontend também, então acesse http://localhost:8000 diretamente
- Não abra o HTML via `file://`, sempre use `http://localhost:8000`

### Porta 8000 já em uso
**Solução**: 
1. Encontre o processo usando a porta:
   ```bash
   netstat -ano | findstr :8000
   ```
2. Encerre o processo ou altere a porta no código

## Verificação Rápida

Execute estes comandos para verificar:

```bash
# 1. Verificar se Python está instalado
python --version

# 2. Verificar se as dependências estão instaladas
pip list | findstr fastapi

# 3. Verificar se o arquivo CSV existe
dir dados_anonimizados3.csv

# 4. Iniciar o servidor
cd backend
python main.py
```

## Ainda com problemas?

1. Verifique os logs no terminal onde o servidor está rodando
2. Abra o console do navegador (F12) e veja os erros
3. Teste a API diretamente em http://localhost:8000/docs


