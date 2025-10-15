from typing import Dict, Any
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers.string import StrOutputParser

# Importa a nova interface e o logger
from .base_agent import IAgent
from ..graph.state import GraphState
from ..utils.logger import log
# from ..utils.mlflow_tracker import mlflow_tracker

class LangChainResponseGenerator(IAgent):
    """
    Implementação concreta para gerar a resposta final, compatível com LangGraph
    e desacoplada da configuração global.
    """
    def __init__(self, llm: BaseChatModel, prompt_template: str):
        if not prompt_template:
            raise ValueError("O template de prompt não pode ser vazio.")
            
        prompt = PromptTemplate.from_template(prompt_template)
        self._chain = prompt | llm | StrOutputParser()

    # @mlflow_tracker.track_agent_run('Resposta final')
    def run(self, state: GraphState) -> GraphState:
        """
        Recebe o estado, extrai a pergunta e o contexto (resultado do SQL),
        e retorna um dicionário com a resposta final.
        """
        question = state.get("question")
        result = state.get('sql_result')
        intermediario = state.get('intermediate_results', [])
        plano = state.get('query_plan')
        

        if not question or result is None:
            log.warning("Chaves 'question' ou 'result' não encontradas no estado para o LangChainResponseGenerator.")
            return {"final_response": "ERRO: Informações insuficientes para gerar uma resposta."}
        
        log.info("Gerando resposta final com base no contexto do banco de dados.")
        response = self._chain.invoke({"question": question, "resultado_intermediario": intermediario, "resultado_query": result, 'plano_acao': plano})
        
        return {"final_response": response}
