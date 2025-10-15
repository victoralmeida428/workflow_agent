from typing import TypedDict, Optional, List, Dict

class QueryStep(TypedDict):
    """
    Define a estrutura de um único passo no plano de queries gerado pelo LLM.
    Corresponde a um item na lista do JSON "plano".
    """
    passo: int
    raciocinio: str
    query_sql: str

class GraphState(TypedDict):
    """
    Define o estado que é passado entre os nós do grafo para um fluxo de multi-query.

    Atributos:
        question (str): A pergunta original do usuário.
        id_part (Optional[int]): O ID do participante para filtrar as queries.
        context (Optional[str]): O contexto do schema do banco de dados.
        
        query_plan (Optional[List[QueryStep]]): A lista de passos (plano) gerada pelo LLM.
        intermediate_results (Optional[Dict[int, List[Dict]]]): Um dicionário para armazenar o resultado de cada passo executado. A chave é o número do passo.
        
        sql_result (Optional[List[Dict]]): O resultado da execução da *última* query do plano. Este é o dado final a ser usado na resposta.
        
        error (Optional[str]): Uma mensagem de erro, se ocorrer em qualquer etapa.
        final_response (Optional[str]): A resposta final para o usuário.
        tentativas (Optional[int]): Contador para controle de loops e novas tentativas.
    """
    # Entradas Iniciais
    question: str
    id_part: Optional[int]
    nome_part: Optional[str]
    context: Optional[str]
    lab_pergunta: Optional[str]

    # Estado para o fluxo de Multi-Query
    query_plan: Optional[List[QueryStep]]
    intermediate_results: Optional[Dict[int, List[dict]]]
    
    # Resultados e Saídas
    sql_result: Optional[List[dict]]
    final_response: Optional[str]

    # Controle de Fluxo e Erros
    error: Optional[str]
    tentativas: Optional[int]