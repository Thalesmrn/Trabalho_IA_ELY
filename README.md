# Chat NLQ - Sistema de Consulta em Linguagem Natural

Sistema web interativo para fazer consultas em linguagem natural sobre dados de um arquivo CSV.

## 🚀 Funcionalidades

- **Interface Web Moderna**: Chat interativo e intuitivo
- **Processamento NLQ**: Entende perguntas em português
- **Consultas Inteligentes**: Suporta contagem, média, soma, máximo, mínimo, filtros e agrupamentos
- **Visualização de Dados**: Exibe resultados em tabelas formatadas
- **API RESTful**: Backend robusto com FastAPI

## 📋 Pré-requisitos

- Python 3.8 ou superior
- Navegador web moderno

## 🔧 Instalação

1. Instale as dependências Python:
```bash
pip install -r requirements.txt
```

## 🎯 Como Usar

1. **Inicie o servidor** (ele serve tanto o backend quanto o frontend):
```bash
cd backend
python main.py
```

2. **Acesse o sistema**:
   - Abra seu navegador e acesse: **http://localhost:8000**
   - O servidor serve automaticamente o frontend e a API
   - Para ver a documentação da API: http://localhost:8000/docs

3. **Faça perguntas**:
   - "Quantos registros existem?"
   - "Mostre os primeiros 10 registros"
   - "Qual é a média de [coluna]?"
   - "Mostre dados onde [condição]"
   - "Qual é o valor máximo de [coluna]?"

## 📁 Estrutura do Projeto

```
.
├── backend/
│   └── main.py          # API FastAPI com processamento NLQ
├── frontend/
│   ├── index.html       # Interface do chat
│   ├── styles.css       # Estilos modernos
│   └── script.js        # Lógica do frontend
├── dados_anonimizados3.csv  # Arquivo de dados
├── requirements.txt     # Dependências Python
└── README.md           # Este arquivo
```

## 🔍 Tipos de Consultas Suportadas

- **Contagem**: "Quantos registros?", "Total de..."
- **Média**: "Qual é a média de...", "Média de..."
- **Soma**: "Soma de...", "Total de..."
- **Máximo/Mínimo**: "Valor máximo/mínimo de..."
- **Filtros**: "Mostre onde...", "Dados com..."
- **Listagem**: "Mostre os primeiros N registros"

## 🛠️ Tecnologias Utilizadas

- **Backend**: FastAPI, Pandas, Python
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Processamento de Dados**: Pandas

## 📝 Notas

- Certifique-se de que o arquivo `dados_anonimizados3.csv` está na raiz do projeto
- O sistema detecta automaticamente a estrutura dos dados
- As perguntas podem ser feitas em português natural

