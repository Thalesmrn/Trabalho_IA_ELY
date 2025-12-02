# ============================================================
# 1. INSTALAÇÃO DAS DEPENDÊNCIAS
# ------------------------------------------------------------
# pip install pandas pyarrow duckdb gpt4all
# ============================================================

import duckdb
import pandas as pd
import re
from gpt4all import GPT4All

# ============================================================
# 2. CARREGAR ARQUIVO PARQUET
# ============================================================

ARQUIVO_PARQUET = "titanic.parquet"   # <-- Substitua pelo seu arquivo
df = pd.read_parquet(ARQUIVO_PARQUET)

print(">>> Dados carregados com sucesso!")
estruturabd = df.head().to_string();
print(estruturabd)


# Conexão do DuckDB (em memória)
con = duckdb.connect(database=':memory:')
con.register('tabela', df)

# ============================================================
# 3. INICIALIZAR MODELO LLM LOCAL (GPT4ALL)
# ------------------------------------------------------------
# Baixe automaticamente o modelo gratuito ggml-gpt4all-j
# (baixado na primeira execução)
# ============================================================

modelo = GPT4All("Meta-Llama-3.1-8B-Instruct.Q8_0", model_path=".")

print("\n>>> Modelo GPT4All carregado!")

def extrair_primeiro_select(texto):
    # Regex que captura o primeiro SELECT até o caractere ';'
    padrao = r"(SELECT[\s\S]*?;)"
    
    match = re.search(padrao, texto, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    return None
    
# ============================================================
# 4. FUNÇÃO: CONVERTER PERGUNTA EM SQL VIA NLQ
# ============================================================

def gerar_sql(pergunta):
    prompt = f"""
    Converta para SQL no padrão do DuckDB.
    Use apenas SELECT.
    Tabela: tabela
    Colunas e exemplos de registros: {estruturabd}
    Não escreva nada além da query.
    Não explique.
    Não repita a pergunta.
    Não repita instruções.
    Escreva apenas um único comando SELECT.
    NUNCA use acentos graves (` `) em nomes de colunas. 
    
    Pergunta: {pergunta}
    """

    resposta = modelo.generate(prompt, max_tokens=200)
    
    print(f""">>>resposta da LLM: 
              {resposta}
              >>>""") 
    
    return extrair_primeiro_select(resposta)

# ============================================================
# 5. FUNÇÃO: EXECUTAR CONSULTA E RETORNAR RESULTADO
# ============================================================

def executar_sql(sql):
    try:
        print("\n>>> SQL GERADO:")
        print(sql)
        print("\n-----------------------------")
        resultado = con.execute(sql).fetchdf()
        print("\n>>> RESULTADO:")
        print(resultado)
        return resultado
    except Exception as e:
        print("\n!!! ERRO AO EXECUTAR SQL:", e)
        return None

# ============================================================
# 6. LOOP DE NLQ (O ALUNO DIGITA E RECEBE RESULTADOS)
# ============================================================

print("\n=== SISTEMA NLQ ATIVO ===")
print("Faça perguntas em linguagem natural sobre os dados.")
print("Digite 'sair' para encerrar.\n")

while True:
    pergunta = input("Digite sua pergunta: ")

    if pergunta.lower() in ["sair", "exit", "quit"]:
        print("Encerrando NLQ...")
        break

    # 1. gerar SQL
    sql = gerar_sql(pergunta)

    # 2. executar SQL
    executar_sql(sql)
    
    
