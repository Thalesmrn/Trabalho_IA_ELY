from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import pandas as pd
import numpy as np
import os
from typing import Optional, List, Dict, Any
import re

app = FastAPI(title="NLQ Chat API")

# Caminho para o frontend
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Carregar dados do CSV
DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "dados_anonimizados3.csv")
df = None

def load_data():
    """Carrega os dados do arquivo CSV"""
    global df
    try:
        # Tentar diferentes encodings e separadores comuns
        encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
        separators = [',', ';', '\t']
        
        for encoding in encodings:
            for sep in separators:
                try:
                    df = pd.read_csv(DATA_FILE, encoding=encoding, sep=sep, na_values=['', 'NA', 'N/A', 'null', 'NULL'])
                    if not df.empty:
                        print(f"Dados carregados com sucesso (encoding: {encoding}, separador: '{sep}')")
                        return True
                except (UnicodeDecodeError, pd.errors.EmptyDataError):
                    continue
                except Exception:
                    continue
        
        # Se nenhum encoding/separador funcionou, tentar padrão
        df = pd.read_csv(DATA_FILE, na_values=['', 'NA', 'N/A', 'null', 'NULL'])
        return True
    except Exception as e:
        print(f"Erro ao carregar dados: {e}")
        return False

# Carregar dados na inicialização
load_data()

class ChatMessage(BaseModel):
    message: str
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    data: Optional[List[Dict[str, Any]]] = None
    query_type: str

def parse_nlq_query(query: str) -> Dict[str, Any]:
    """
    Processa uma pergunta em linguagem natural e retorna informações sobre a consulta
    Versão melhorada com detecção mais inteligente de padrões
    """
    query_lower = query.lower().strip()
    
    # Detectar tipo de consulta
    query_info = {
        "type": "unknown",
        "columns": [],
        "filters": {},
        "aggregation": None,
        "group_by": None,  # Coluna para agrupamento
        "limit": None,
        "order_by": None,  # Ordenação
        "order_direction": "desc"  # asc ou desc
    }
    
    # Mapeamento de sinônimos para colunas (mais abrangente)
    column_synonyms = {
        "venda": ["venda", "vendas", "sale", "sales", "transação", "transações"],
        "valor": ["valor", "valores", "value", "preço", "preco", "price", "total", "valor_total"],
        "mês": ["mes", "mês", "month", "meses"],
        "vendedor": ["vendedor", "vendedores", "seller", "sellers", "representante"],
        "cliente": ["cliente", "clientes", "client", "customers", "comprador"],
        "produto": ["produto", "produtos", "product", "products", "item", "items"],
        "marca": ["marca", "marcas", "brand", "brands"],
        "status": ["status", "estado", "state", "situação", "situacao"],
        "categoria": ["categoria", "categorias", "category", "categories", "tipo", "tipos"],
        "unidade": ["unidade", "unidades", "unit", "units", "filial", "filiais"]
    }
    
    # Detectar agrupamento ANTES de outras detecções (prioridade alta)
    # Padrões melhorados: "em cada", "por", "agrupado por", "por mês", "por categoria", etc.
    group_patterns = [
        r"em cada\s+(\w+)",
        r"por\s+(\w+)",
        r"agrupado por\s+(\w+)",
        r"agrupadas por\s+(\w+)",
        r"agrupados por\s+(\w+)",
        r"por cada\s+(\w+)",
        r"para cada\s+(\w+)",
        r"de cada\s+(\w+)",
        r"separado por\s+(\w+)",
        r"dividido por\s+(\w+)"
    ]
    
    group_by_column = None
    for pattern in group_patterns:
        match = re.search(pattern, query_lower)
        if match:
            group_by_column = match.group(1).strip()
            query_info["type"] = "group"
            break
    
    # Detectar TOP/BOTTOM/RANKING antes de outras detecções
    if any(phrase in query_lower for phrase in ["top ", "maiores", "maior", "melhores", "melhor", "ranking"]):
        query_info["order_direction"] = "desc"
        query_info["type"] = "ranking"
        # Extrair número se houver
        top_match = re.search(r"top\s+(\d+)", query_lower)
        if top_match:
            query_info["limit"] = int(top_match.group(1))
        elif "primeiros" in query_lower or "primeiro" in query_lower:
            numbers = re.findall(r'\d+', query_lower)
            if numbers:
                query_info["limit"] = int(numbers[0])
    
    if any(phrase in query_lower for phrase in ["menores", "menor", "piores", "pior", "bottom"]):
        query_info["order_direction"] = "asc"
        query_info["type"] = "ranking"
    
    # Se detectou agrupamento, verificar se é contagem, soma, média, etc.
    if query_info["type"] == "group":
        if any(word in query_lower for word in ["quantos", "quantas", "contar", "count", "número", "numero", "total", "quantidade"]):
            query_info["aggregation"] = "count"
        elif any(word in query_lower for word in ["soma", "sum", "somar", "total", "somatório", "soma total"]):
            query_info["aggregation"] = "sum"
        elif any(word in query_lower for word in ["média", "médio", "average", "avg", "media", "média de", "médio de"]):
            query_info["aggregation"] = "mean"
        elif any(word in query_lower for word in ["máximo", "maximo", "maior", "highest", "max"]):
            query_info["aggregation"] = "max"
        elif any(word in query_lower for word in ["mínimo", "minimo", "menor", "lowest", "min"]):
            query_info["aggregation"] = "min"
        else:
            # Padrão: se não especificou, assume contagem
            query_info["aggregation"] = "count"
    
    # Padrões para diferentes tipos de consultas (ordem de prioridade)
    # Só se não for agrupamento ou ranking
    if query_info["type"] not in ["group", "ranking"]:
        # Contagem melhorada
        count_keywords = ["quantos", "quantas", "contar", "count", "quantidade de", "número de"]
        count_context = ["registros", "existem", "há", "tem", "temos", "vendas", "ocorrências", "itens"]
        if any(word in query_lower for word in count_keywords) and \
           any(ctx in query_lower for ctx in count_context):
            query_info["type"] = "count"
            query_info["aggregation"] = "count"
        elif "número total" in query_lower or "total de registros" in query_lower or "total geral" in query_lower:
            query_info["type"] = "count"
            query_info["aggregation"] = "count"
        
        # Média melhorada
        elif any(word in query_lower for word in ["média", "médio", "average", "avg", "media", "média de", "médio de"]):
            query_info["type"] = "average"
            query_info["aggregation"] = "mean"
        
        # Soma melhorada
        elif any(word in query_lower for word in ["soma", "sum", "somar", "soma total", "somatório", "total de"]) and \
             not any(word in query_lower for word in ["quantos", "quantas", "número"]):
            query_info["type"] = "sum"
            query_info["aggregation"] = "sum"
        
        # Máximo melhorado
        elif any(word in query_lower for word in ["máximo", "maximo", "maior valor", "highest", "max", "maior de", "maior que"]):
            query_info["type"] = "max"
            query_info["aggregation"] = "max"
        
        # Mínimo melhorado
        elif any(word in query_lower for word in ["mínimo", "minimo", "menor valor", "lowest", "min", "menor de", "menor que"]):
            query_info["type"] = "min"
            query_info["aggregation"] = "min"
        
        # Listagem/Visualização melhorada
        elif any(word in query_lower for word in ["mostrar", "listar", "exibir", "ver", "mostre", "lista", "dados", "todos", "todas", "tudo"]):
            query_info["type"] = "list"
        
        # Perguntas com "quais", "quem", "o que"
        elif any(word in query_lower for word in ["quais", "quais são", "o que", "quem", "onde estão"]):
            query_info["type"] = "list"
    
    # Se não detectou tipo específico, assumir listagem (padrão)
    if query_info["type"] == "unknown":
        query_info["type"] = "list"
    
    # Se detectou agrupamento, encontrar a coluna de agrupamento
    if query_info["type"] == "group" and group_by_column:
        if df is not None:
            # Normalizar o nome da coluna detectada
            group_by_normalized = group_by_column.lower().strip()
            
            # Mapeamento de palavras comuns para colunas
            column_mapping = {
                "mes": ["mes", "mês", "month"],
                "mês": ["mes", "mês", "month"],
                "month": ["mes", "mês", "month"],
                "categoria": ["categoria", "category", "tipo", "type"],
                "vendedor": ["vendedor", "seller", "vendedores"],
                "cliente": ["cliente", "client", "customer", "clientes"],
                "produto": ["produto", "product", "produtos"],
                "unidade": ["unidade", "unit", "unidades"],
                "marca": ["marca", "brand", "marcas"],
                "status": ["status", "estado", "state"]
            }
            
            # Tentar encontrar coluna exata ou por mapeamento
            found = False
            for col in df.columns:
                col_lower = col.lower()
                
                # Verificação direta
                if group_by_normalized in col_lower or col_lower in group_by_normalized:
                    query_info["group_by"] = col
                    found = True
                    break
                
                # Verificação por mapeamento
                for key, synonyms in column_mapping.items():
                    if group_by_normalized in synonyms:
                        if any(syn in col_lower for syn in synonyms):
                            query_info["group_by"] = col
                            found = True
                            break
                if found:
                    break
            
            # Se não encontrou, tentar busca mais flexível
            if not found:
                for col in df.columns:
                    col_lower = col.lower()
                    # Verificar se há palavras em comum
                    group_words = set(group_by_normalized.split())
                    col_words = set(col_lower.split())
                    if group_words & col_words:  # Intersecção não vazia
                        query_info["group_by"] = col
                        break
    
    # Detectar colunas mencionadas (melhorado com sinônimos)
    if df is not None:
        for col in df.columns:
            col_lower = col.lower()
            
            # Não adicionar a coluna de agrupamento como coluna de agregação
            if query_info.get("group_by") == col:
                continue
            
            # Verificação direta
            if col_lower in query_lower:
                if col not in query_info["columns"]:
                    query_info["columns"].append(col)
                continue
            
            # Verificação por sinônimos
            for synonym_key, synonyms in column_synonyms.items():
                if any(syn in col_lower for syn in synonyms):
                    # Verificar se algum sinônimo está na query
                    if any(syn in query_lower for syn in synonyms):
                        if col not in query_info["columns"]:
                            query_info["columns"].append(col)
                        break
            
            # Verificação por palavras significativas (mais de 3 caracteres)
            col_words = set([w for w in col_lower.split() if len(w) > 3])
            query_words = set([w for w in query_lower.split() if len(w) > 3])
            if col_words & query_words:  # Intersecção não vazia
                if col not in query_info["columns"]:
                    query_info["columns"].append(col)
    
    # Detectar filtros melhorado
    filter_patterns = [
        (r"onde\s+(\w+)\s+(?:é|está|estão|tem|têm|igual|==)\s+(.+)", "equals"),
        (r"onde\s+(\w+)\s+(?:maior|>)+\s+(.+)", "greater"),
        (r"onde\s+(\w+)\s+(?:menor|<)+\s+(.+)", "less"),
        (r"com\s+(\w+)\s+(?:igual|==|é)\s+(.+)", "equals"),
        (r"(\w+)\s+(?:igual|==|é)\s+(.+)", "equals"),
        (r"(\w+)\s+(?:maior|>)\s+(.+)", "greater"),
        (r"(\w+)\s+(?:menor|<)\s+(.+)", "less"),
        (r"que\s+(?:tem|têm|tem o|tem a)\s+(.+)", "contains"),
        (r"que\s+(?:são|é)\s+(.+)", "equals")
    ]
    
    for pattern, filter_type in filter_patterns:
        match = re.search(pattern, query_lower)
        if match:
            if len(match.groups()) >= 2:
                col_name = match.group(1).strip()
                filter_value = match.group(2).strip()
                
                # Encontrar coluna correspondente
                for col in df.columns:
                    if col.lower() == col_name or col_name in col.lower() or col.lower() in col_name:
                        query_info["filters"][col] = {
                            "value": filter_value,
                            "type": filter_type
                        }
                        break
    
    # Detectar limite (se ainda não foi detectado)
    if query_info["limit"] is None:
        if "primeiros" in query_lower or "primeiro" in query_lower:
            numbers = re.findall(r'\d+', query_lower)
            if numbers:
                query_info["limit"] = int(numbers[0])
        elif "últimos" in query_lower or "ultimos" in query_lower or "último" in query_lower:
            numbers = re.findall(r'\d+', query_lower)
            if numbers:
                query_info["limit"] = int(numbers[0])
                query_info["order_direction"] = "asc"
    
    # Detectar ordenação
    if "ordenado" in query_lower or "ordenar" in query_lower or "ordem" in query_lower:
        if "crescente" in query_lower or "ascendente" in query_lower:
            query_info["order_direction"] = "asc"
        elif "decrescente" in query_lower or "descendente" in query_lower or "maior" in query_lower:
            query_info["order_direction"] = "desc"
    
    return query_info

def execute_query(query_info: Dict[str, Any]) -> tuple[str, List[Dict[str, Any]]]:
    """
    Executa a consulta baseada nas informações extraídas do NLQ
    """
    if df is None or df.empty:
        return "Erro: Dados não carregados corretamente.", []
    
    result_df = df.copy()
    
    # Aplicar filtros melhorados
    for col, filter_data in query_info["filters"].items():
        if col not in result_df.columns:
            continue
        
        try:
            # Se filter_data é um dict (novo formato)
            if isinstance(filter_data, dict):
                filter_value = filter_data.get("value", "")
                filter_type = filter_data.get("type", "equals")
            else:
                # Formato antigo (compatibilidade)
                filter_value = filter_data
                filter_type = "equals"
            
            filter_value_str = str(filter_value).lower()
            
            # Tentar filtro numérico
            if result_df[col].dtype in ['int64', 'float64']:
                numbers = re.findall(r'\d+\.?\d*', str(filter_value))
                if numbers:
                    num_value = float(numbers[0])
                    if filter_type == "greater" or "maior" in filter_value_str:
                        result_df = result_df[result_df[col] > num_value]
                    elif filter_type == "less" or "menor" in filter_value_str:
                        result_df = result_df[result_df[col] < num_value]
                    else:
                        result_df = result_df[result_df[col] == num_value]
            else:
                # Filtro de texto
                if filter_type == "contains":
                    result_df = result_df[result_df[col].astype(str).str.contains(str(filter_value), case=False, na=False)]
                else:
                    result_df = result_df[result_df[col].astype(str).str.contains(str(filter_value), case=False, na=False)]
        except Exception as e:
            print(f"Erro ao aplicar filtro em {col}: {e}")
            pass
    
    # Aplicar agrupamento se necessário
    if query_info["type"] == "group" and query_info.get("group_by"):
        group_col = query_info["group_by"]
        if group_col not in result_df.columns:
            return f"Erro: Coluna '{group_col}' não encontrada para agrupamento.", []
        
        # Remover valores NaN da coluna de agrupamento
        result_df = result_df.dropna(subset=[group_col])
        
        if result_df.empty:
            return "Nenhum resultado encontrado após aplicar filtros.", []
        
        # Aplicar agregação por grupo
        if query_info["aggregation"] == "count" or query_info["aggregation"] is None:
            # Se não especificou agregação mas é agrupamento, assume contagem
            grouped = result_df.groupby(group_col).size().reset_index(name='quantidade')
            grouped = grouped.sort_values('quantidade', ascending=False)
            
            # Converter para formato de resposta
            result_data = []
            total = 0
            for _, row in grouped.iterrows():
                qty = int(row['quantidade'])
                total += qty
                result_data.append({
                    group_col: str(row[group_col]),
                    'quantidade': qty
                })
            
            # Determinar nome da métrica
            metric_name = "registros"
            response = f"📊 **Quantidade de {metric_name} por {group_col}:**\n\n"
            
            # Ordenar por quantidade (maior para menor)
            result_data_sorted = sorted(result_data, key=lambda x: x['quantidade'], reverse=True)
            
            for item in result_data_sorted:
                response += f"• **{item[group_col]}**: {item['quantidade']} {metric_name}\n"
            
            response += f"\n✅ **Total geral: {total} {metric_name}**"
            if len(result_data) > 1:
                avg_per_group = total / len(result_data)
                response += f"\n📈 **Média por {group_col}: {avg_per_group:.1f} {metric_name}**"
            
            return response, result_data_sorted
        
        elif query_info["aggregation"] == "sum" and query_info["columns"]:
            # Soma de uma coluna agrupada por outra
            agg_col = query_info["columns"][0]
            if agg_col not in result_df.columns:
                return f"Erro: Coluna '{agg_col}' não encontrada para soma.", []
            
            grouped = result_df.groupby(group_col)[agg_col].sum().reset_index(name='total')
            grouped = grouped.sort_values('total', ascending=False)
            
            result_data = []
            for _, row in grouped.iterrows():
                result_data.append({
                    group_col: row[group_col],
                    'total': round(float(row['total']), 2)
                })
            
            response = f"💰 **Soma de {agg_col} por {group_col}:**\n\n"
            for item in result_data:
                response += f"• **{item[group_col]}**: R$ {item['total']:,.2f}\n"
            
            total_sum = sum(item['total'] for item in result_data)
            response += f"\n✅ **Total geral: R$ {total_sum:,.2f}**"
            
            return response, result_data
        
        elif query_info["aggregation"] == "mean" and query_info["columns"]:
            # Média de uma coluna agrupada por outra
            agg_col = query_info["columns"][0]
            if agg_col not in result_df.columns:
                return f"Erro: Coluna '{agg_col}' não encontrada para média.", []
            
            grouped = result_df.groupby(group_col)[agg_col].mean().reset_index(name='média')
            grouped = grouped.sort_values('média', ascending=False)
            
            result_data = []
            for _, row in grouped.iterrows():
                result_data.append({
                    group_col: row[group_col],
                    'média': round(float(row['média']), 2)
                })
            
            response = f"📊 **Média de {agg_col} por {group_col}:**\n\n"
            for item in result_data:
                response += f"• **{item[group_col]}**: {item['média']:.2f}\n"
            
            overall_avg = sum(item['média'] for item in result_data) / len(result_data) if result_data else 0
            response += f"\n✅ **Média geral: {overall_avg:.2f}**"
            
            return response, result_data
    
    # Aplicar agregação (só se houver agregação definida e não for agrupamento)
    if query_info["aggregation"] and query_info["type"] != "group":
        # Para contagem, não precisa de coluna específica
        if query_info["aggregation"] == "count":
            result = len(result_df)
            return f"Total de registros: {result}", [{"total": int(result)}]
        
        # Para outras agregações, precisa de coluna
        if query_info["columns"]:
            col = query_info["columns"][0]
            if col in result_df.columns:
                if query_info["aggregation"] == "mean":
                    result = result_df[col].mean()
                    # Verificar se o resultado é válido
                    if pd.isna(result) or np.isinf(result):
                        return f"Erro: Não foi possível calcular a média de {col} (valores inválidos).", []
                    result_clean = float(result) if not pd.isna(result) else None
                    return f"Média de {col}: {result_clean:.2f}", [{"coluna": col, "média": round(result_clean, 2)}]
                elif query_info["aggregation"] == "sum":
                    result = result_df[col].sum()
                    if pd.isna(result) or np.isinf(result):
                        return f"Erro: Não foi possível calcular a soma de {col} (valores inválidos).", []
                    result_clean = float(result) if not pd.isna(result) else None
                    return f"Soma de {col}: {result_clean:.2f}", [{"coluna": col, "soma": round(result_clean, 2)}]
                elif query_info["aggregation"] == "max":
                    result = result_df[col].max()
                    if pd.isna(result):
                        return f"Erro: Não foi possível encontrar o máximo de {col} (sem valores válidos).", []
                    result_clean = float(result) if isinstance(result, (int, float)) else str(result)
                    return f"Valor máximo de {col}: {result_clean}", [{"coluna": col, "máximo": result_clean}]
                elif query_info["aggregation"] == "min":
                    result = result_df[col].min()
                    if pd.isna(result):
                        return f"Erro: Não foi possível encontrar o mínimo de {col} (sem valores válidos).", []
                    result_clean = float(result) if isinstance(result, (int, float)) else str(result)
                    return f"Valor mínimo de {col}: {result_clean}", [{"coluna": col, "mínimo": result_clean}]
        else:
            # Agregação solicitada mas sem coluna específica
            return f"Erro: Para calcular {query_info['aggregation']}, preciso saber qual coluna usar. Por favor, mencione o nome da coluna na sua pergunta.", []
    
    # Se não há agregação, continuar com listagem normal
    # Selecionar colunas específicas se mencionadas (antes de aplicar limite)
    if query_info["columns"]:
        available_cols = [col for col in query_info["columns"] if col in result_df.columns]
        if available_cols:
            result_df = result_df[available_cols]
    
    # Aplicar ordenação se necessário (para rankings)
    if query_info["type"] == "ranking" and query_info["columns"]:
        order_col = query_info["columns"][0]
        if order_col in result_df.columns:
            ascending = query_info.get("order_direction", "desc") == "asc"
            result_df = result_df.sort_values(by=order_col, ascending=ascending, na_position='last')
    elif query_info.get("order_by"):
        order_col = query_info["order_by"]
        if order_col in result_df.columns:
            ascending = query_info.get("order_direction", "desc") == "asc"
            result_df = result_df.sort_values(by=order_col, ascending=ascending, na_position='last')
    
    # Aplicar limite apenas se especificado explicitamente pelo usuário
    if query_info["limit"]:
        result_df = result_df.head(query_info["limit"])
    # Removido limite padrão de 10 - agora retorna todos os registros
    
    # Verificar se o DataFrame está vazio após filtros
    if result_df.empty:
        return "Nenhum resultado encontrado com os filtros aplicados.", []
    
    # Limpar valores infinitos antes de converter para JSON
    try:
        result_df = result_df.replace([np.inf, -np.inf], None)
    except Exception as e:
        print(f"Aviso ao limpar infinitos: {e}")
    
    # Converter para formato JSON (NaN serão tratados na função clean_json_value)
    try:
        result_data = result_df.to_dict(orient='records')
    except Exception as e:
        print(f"Erro ao converter DataFrame para dict: {e}")
        return f"Erro ao processar os dados: {str(e)}", []
    
    # Limpar valores que não podem ser serializados em JSON
    def clean_json_value(value):
        """Limpa valores que não podem ser serializados em JSON"""
        try:
            if pd.isna(value):
                return None
            if isinstance(value, (int, float)):
                if np.isinf(value) or (isinstance(value, float) and np.isnan(value)):
                    return None
            # Converter tipos do pandas/numpy para tipos Python nativos
            if isinstance(value, (np.integer, np.floating)):
                return value.item()
            if isinstance(value, np.ndarray):
                return value.tolist()
            return value
        except Exception:
            return None
    
    # Limpar cada registro
    try:
        for record in result_data:
            for key, value in list(record.items()):
                record[key] = clean_json_value(value)
    except Exception as e:
        print(f"Erro ao limpar valores JSON: {e}")
        return f"Erro ao processar os dados: {str(e)}", []
    
    # Gerar resposta textual melhorada e mais conclusiva
    if len(result_data) == 0:
        return "❌ Nenhum resultado encontrado com os critérios especificados.", []
    
    # Respostas mais informativas baseadas no tipo de consulta
    if query_info["type"] == "count":
        response = f"📊 **Total de registros encontrados: {len(result_data)}**"
        if result_data and len(result_data) > 0:
            response += f"\n\nDetalhes: {result_data[0].get('total', len(result_data))} registros"
    
    elif query_info["type"] == "ranking":
        response = f"🏆 **Ranking encontrado:**\n\n"
        if len(result_data) <= 20:
            for i, record in enumerate(result_data, 1):
                response += f"{i}º - "
                # Formatar melhor o registro
                main_value = None
                for key, value in record.items():
                    if key.lower() in ["valor", "total", "quantidade", "média", "soma"]:
                        main_value = value
                    response += f"{key}: {value}; "
                response += "\n"
        else:
            response += f"Top {len(result_data)} resultados (todos disponíveis na tabela abaixo)"
    
    elif len(result_data) == 1:
        response = "✅ **Resultado encontrado:**\n\n"
        for key, value in result_data[0].items():
            response += f"• **{key}**: {value}\n"
    
    else:
        response = f"📋 **Encontrados {len(result_data)} registros**"
        
        # Mostrar resumo estatístico se houver colunas numéricas
        numeric_cols = [col for col in result_df.columns if result_df[col].dtype in ['int64', 'float64']]
        if numeric_cols and len(result_data) > 1:
            response += "\n\n📈 **Resumo estatístico:**\n"
            for col in numeric_cols[:3]:  # Limitar a 3 colunas
                try:
                    values = [r.get(col) for r in result_data if r.get(col) is not None]
                    if values:
                        response += f"• {col}: Média = {sum(values)/len(values):.2f}, "
                        response += f"Mín = {min(values):.2f}, Máx = {max(values):.2f}\n"
                except:
                    pass
        
        # Mostrar amostra se tiver muitos registros
        if len(result_data) <= 30:
            response += "\n📝 **Detalhes dos registros:**\n"
            for i, record in enumerate(result_data[:30], 1):
                response += f"\n**Registro {i}:**\n"
                for key, value in record.items():
                    response += f"  • {key}: {value}\n"
        else:
            response += f"\n💡 Todos os {len(result_data)} registros estão disponíveis na tabela abaixo."
            response += f"\n(Mostrando primeiros 30 na visualização textual)"
    
    # Retornar TODOS os registros
    return response, result_data

# Servir arquivos estáticos do frontend (CSS, JS, etc.)
if os.path.exists(FRONTEND_DIR):
    # Servir arquivos estáticos na raiz para que o HTML possa acessá-los
    @app.get("/styles.css")
    def get_css():
        css_path = os.path.join(FRONTEND_DIR, "styles.css")
        if os.path.exists(css_path):
            return FileResponse(css_path, media_type="text/css")
        raise HTTPException(status_code=404, detail="CSS não encontrado")
    
    @app.get("/script.js")
    def get_js():
        js_path = os.path.join(FRONTEND_DIR, "script.js")
        if os.path.exists(js_path):
            return FileResponse(js_path, media_type="application/javascript")
        raise HTTPException(status_code=404, detail="JavaScript não encontrado")

@app.get("/")
def root():
    """Serve a página principal do frontend"""
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, media_type="text/html")
    return {"message": "NLQ Chat API está funcionando!", "status": "ok"}

@app.get("/index.html")
def index():
    """Serve index.html"""
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, media_type="text/html")
    raise HTTPException(status_code=404, detail="Frontend não encontrado")

@app.get("/health")
def health():
    global df
    data_loaded = df is not None and not df.empty
    return {
        "status": "healthy" if data_loaded else "error",
        "data_loaded": data_loaded,
        "columns": list(df.columns) if data_loaded else [],
        "rows": len(df) if data_loaded else 0
    }

@app.get("/test")
def test():
    """Endpoint de teste simples"""
    return {"message": "Servidor está funcionando!", "status": "ok"}

@app.post("/chat", response_model=ChatResponse)
async def chat(message: ChatMessage):
    try:
        print(f"Recebida mensagem: {message.message}")
        
        if df is None or df.empty:
            print("Aviso: DataFrame não carregado")
            return ChatResponse(
                response="Erro: Base de dados não está disponível. Por favor, verifique se o arquivo CSV está no local correto.",
                query_type="error"
            )
        
        # Processar pergunta em linguagem natural
        try:
            query_info = parse_nlq_query(message.message)
            print(f"\n{'='*60}")
            print(f"PERGUNTA: {message.message}")
            print(f"{'='*60}")
            print(f"Tipo detectado: {query_info['type']}")
            print(f"Agregação: {query_info['aggregation']}")
            print(f"Agrupar por: {query_info.get('group_by', 'Nenhum')}")
            print(f"Colunas detectadas: {query_info['columns']}")
            print(f"Filtros: {query_info['filters']}")
            print(f"Limite: {query_info['limit']}")
            print(f"{'='*60}\n")
        except Exception as e:
            print(f"Erro ao processar NLQ: {str(e)}")
            return ChatResponse(
                response=f"Erro ao interpretar sua pergunta: {str(e)}",
                query_type="error"
            )
        
        # Executar consulta
        try:
            response_text, result_data = execute_query(query_info)
            print(f"Resposta gerada: {len(result_data)} registros")
            print(f"Primeiros caracteres da resposta: {response_text[:100]}...")
            
            # Garantir que result_data é uma lista
            if not isinstance(result_data, list):
                result_data = []
            
            return ChatResponse(
                response=response_text,
                data=result_data,
                query_type=query_info.get("type", "unknown")
            )
        except Exception as e:
            print(f"Erro ao executar consulta: {str(e)}")
            import traceback
            traceback.print_exc()
            return ChatResponse(
                response=f"Erro ao processar sua consulta: {str(e)}",
                query_type="error"
            )
    
    except Exception as e:
        print(f"Erro geral ao processar pergunta: {str(e)}")
        import traceback
        traceback.print_exc()
        return ChatResponse(
            response=f"Erro inesperado: {str(e)}",
            query_type="error"
        )

@app.get("/columns")
def get_columns():
    """Retorna lista de colunas disponíveis"""
    if df is None or df.empty:
        return {"columns": [], "error": "Dados não carregados"}
    
    columns_info = []
    for col in df.columns:
        columns_info.append({
            "name": col,
            "type": str(df[col].dtype),
            "sample_values": df[col].dropna().head(5).tolist() if not df[col].dropna().empty else []
        })
    
    return {"columns": columns_info, "total_rows": len(df)}

if __name__ == "__main__":
    import uvicorn
    import socket
    
    def is_port_in_use(port):
        """Verifica se a porta está em uso"""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('127.0.0.1', port)) == 0
    
    PORT = 8000
    
    # Verificar se a porta está em uso
    if is_port_in_use(PORT):
        print("\n" + "="*50)
        print("⚠️  AVISO: Porta 8000 já está em uso!")
        print("="*50)
        print("Soluções:")
        print("1. Feche o terminal/processo anterior que está usando a porta 8000")
        print("2. Ou aguarde alguns segundos e tente novamente")
        print("3. Ou use outro terminal para verificar processos:")
        print("   netstat -ano | findstr :8000")
        print("="*50)
        
        # Tentar portas alternativas
        for alt_port in [8001, 8002, 8003, 8080, 3000]:
            if not is_port_in_use(alt_port):
                print(f"\n💡 Usando porta alternativa: {alt_port}")
                PORT = alt_port
                break
        else:
            print("\n❌ Nenhuma porta disponível encontrada. Feche outros processos.")
            input("Pressione Enter para sair...")
            exit(1)
    
    print("\n" + "="*50)
    print("🚀 Servidor NLQ Chat iniciado!")
    print("="*50)
    print(f"📊 Acesse o frontend em: http://localhost:{PORT}")
    print(f"🔌 API disponível em: http://localhost:{PORT}/docs")
    print(f"📁 Arquivo de dados: {DATA_FILE}")
    if df is not None and not df.empty:
        print(f"✅ Dados carregados: {len(df)} registros, {len(df.columns)} colunas")
    else:
        print(f"⚠️  Aviso: Dados não foram carregados corretamente")
    print("="*50 + "\n")
    
    try:
        uvicorn.run(app, host="127.0.0.1", port=PORT)
    except OSError as e:
        if "10048" in str(e) or "address already in use" in str(e).lower():
            print(f"\n❌ Erro: Porta {PORT} ainda está em uso!")
            print("Feche o processo que está usando a porta e tente novamente.")
            input("Pressione Enter para sair...")
        else:
            raise

