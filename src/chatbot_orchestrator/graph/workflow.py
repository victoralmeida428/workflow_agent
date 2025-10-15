from langgraph.graph import StateGraph, END
from .state import GraphState
from ..agents.base_agent import IAgent
from ..tools.sql_tool import SQLExecutor
from ..utils.logger import log
from langgraph.graph.state import CompiledStateGraph
import re


class ChatWorkflow:
    """
    Responsável por construir e compilar o grafo LangGraph que orquestra os agentes
    com um fluxo condicional para validação de segurança.
    """
    def __init__(self, query_generation_agent: IAgent, response_generation_agent: IAgent, sql_tool: SQLExecutor):
        self.query_generation_agent = query_generation_agent
        self.response_generation_agent = response_generation_agent
        self.sql_tool = sql_tool
        self.graph = self._build_graph()

    # --- NÓS DO GRAFO ---

    def _execute_validation_step(self, state: GraphState) -> GraphState:
        """NÓ 2: Executa APENAS o primeiro passo do plano, que deve ser a validação."""
        log.info("Executando o passo de validação do plano...")
        plan = state.get("query_plan")
        if not plan or not isinstance(plan, list) or len(plan) == 0:
            log.error("Plano inválido ou vazio recebido para validação.")
            return {"error": "ERRO: Plano de queries inválido para validação."}
        
        try:
            validation_step = plan[0]
            query = validation_step['query_sql']
            log.debug(f"Query de validação: {query}")
            result = self.sql_tool.execute(query)
            
            # Armazena o resultado do passo 1 para a decisão
            return {"intermediate_results": {1: result}}
        except Exception as e:
            log.error(f"Falha ao executar o passo de validação: {e}", exc_info=True)
            return {"error": str(e)}

    def _execute_rest_of_plan(self, state: GraphState) -> GraphState:
        """NÓ 4: Executa o restante do plano (passos 2 em diante) após a validação."""
        log.info("Iniciando a execução do restante do plano de queries...")
        
        intermediate_results = state.get("intermediate_results", {})
        query_plan = state.get("query_plan")[1:] # Pega do segundo elemento em diante

        if not query_plan:
            log.info("Nenhum passo adicional no plano para executar.")
            # Pega o resultado do passo 1 como resultado final
            final_result = intermediate_results.get(1)
            return {"sql_result": final_result, "error": None}

        try:
            for step in query_plan:
                passo_atual = step['passo']
                query = step['query_sql']
                log.info(f"Executando Passo {passo_atual}: {step['raciocinio']}")

                placeholders = re.findall(r'\[RESULTADO_PASSO_(\d+)\]', query)
                for num_str in placeholders:
                    num = int(num_str)
                    if num not in intermediate_results:
                        raise ValueError(f"Resultado do Passo {num} não encontrado.")
                    
                    prev_result = intermediate_results[num]
                    if not prev_result:
                        raise ValueError(f"Passo anterior {num} não retornou resultados.")

                    ids_to_inject = ", ".join([str(list(row.values())[0]) for row in prev_result])
                    query = query.replace(f"[RESULTADO_PASSO_{num}]", ids_to_inject)
                
                log.debug(f"Query final para o passo {passo_atual}: {query}")
                result = self.sql_tool.execute(query)
                intermediate_results[passo_atual] = result
            
            log.info("Restante do plano executado com sucesso.")
            final_result = intermediate_results[max(intermediate_results.keys())]
            
            return {
                "intermediate_results": intermediate_results,
                "sql_result": final_result, 
                "error": None
            }
        except Exception as e:
            log.error(f"Falha ao executar o restante do plano: {e}", exc_info=True)
            return {"error": str(e)}
            
    def _unauthorized_response_node(self, state: GraphState) -> dict:
        """NÓ DE ERRO DE AUTORIZAÇÃO: Gera uma resposta de acesso negado."""
        log.warning("Acesso não autorizado detectado pelo nó de decisão.")
        return {"final_response": "Acesso não permitido. Você só pode fazer perguntas sobre a sua própria instituição."}
    
    def _handle_general_error(self, state: GraphState) -> dict:
        """NÓ DE ERRO GERAL: Gera uma resposta amigável para outras falhas."""
        log.warning("Fluxo de erro geral ativado.")
        error_message = state.get("error")
        return {"final_response": f"Desculpe, não consegui processar o seu pedido. Detalhe: {error_message}"}

    # --- LÓGICA CONDICIONAL ---

    def _check_authorization(self, state: GraphState) -> str:
        log.info("Verificando autorização do usuário...")
        try:
            question_partner_name = self.sql_tool.execute(state.get('query_plan')[0].get('query_sql'))
            db_partner_name = self.sql_tool.execute(f'select part, razao_social from ep_dw.parceiro where part = {state.get('id_part')}')
            if not state.get('lab_pergunta'):
                return 'continue'
            
            log.info(f"Comparando {question_partner_name} x {db_partner_name}")
            ##TODO: MELHORAR ESSA VALIDAÇÂO
            if question_partner_name in db_partner_name:
                log.info("Autorização confirmada.")
                return "continue"
            else:
                log.warning("Nomes não correspondem! Acesso negado.")
                return "unauthorized"
        except Exception as e:
            log.error(f"Erro no nó de decisão de autorização: {e}", exc_info=True)
            return "unauthorized"

    def _decide_on_error(self, state: GraphState) -> str:
        """ARESTA CONDICIONAL: Decide se um erro geral deve levar a um re-try ou falha final."""
        if state.get("error"):
            return "handle_general_error"
        return "continue_to_response"

    # --- CONSTRUÇÃO DO GRAFO ---

    def _build_graph(self) -> CompiledStateGraph:
        """Define a nova estrutura do grafo com fluxo condicional de autorização."""
        workflow = StateGraph(GraphState)

        # Adicionar os nós
        workflow.add_node("plan_generator", self.query_generation_agent.run)
        workflow.add_node("execute_validation", self._execute_validation_step)
        workflow.add_node("execute_rest_of_plan", self._execute_rest_of_plan)
        workflow.add_node("response_generator", self.response_generation_agent.run)
        workflow.add_node("unauthorized_response", self._unauthorized_response_node)
        workflow.add_node("handle_general_error", self._handle_general_error)

        # Definir as arestas
        workflow.set_entry_point("plan_generator")
        workflow.add_edge("plan_generator", "execute_validation")

        # 1. Aresta Condicional de Autorização
        workflow.add_conditional_edges(
            "execute_validation",
            self._check_authorization,
            {
                "continue": "execute_rest_of_plan",
                "unauthorized": "unauthorized_response"
            }
        )
        
        # 2. Aresta Condicional para Erros Gerais de Execução
        workflow.add_conditional_edges(
            "execute_rest_of_plan",
            self._decide_on_error,
            {
                "continue_to_response": "response_generator",
                "handle_general_error": "handle_general_error"
            }
        )
        
        # Conectar os nós finais ao fim do grafo
        workflow.add_edge("response_generator", END)
        workflow.add_edge("unauthorized_response", END)
        workflow.add_edge("handle_general_error", END)

        log.info("Grafo do workflow com validação condicional construído e compilado.")
        return workflow.compile()

    def get_runnable(self) -> CompiledStateGraph:
        return self.graph