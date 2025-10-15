from langchain_community.utilities.sql_database import SQLDatabase
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from ..tools.sql_tool import SQLExecutor
from ..graph.state import GraphState, QueryStep, List
import json
# import mlflow
# Importa a nova interface e o logger
from .base_agent import IAgent
from ..utils.logger import log
# from ..utils.mlflow_tracker import mlflow_tracker

class LangchainQueryGenerator(IAgent):
    """
    Implementação concreta para gerar SQL, compatível com LangGraph.
    """
    def __init__(self, llm: BaseChatModel, db: SQLDatabase, prompt_template_str: str | None = None):
        self.db = db
        # Agora podemos injetar um prompt customizado, tornando a classe mais flexível
        self.prompt_template_str = prompt_template_str

        # --- PONTO CRÍTICO ESTÁ AQUI ---
        # 1. Crie o template do prompt a partir da string do seu config.yaml
        prompt_template = ChatPromptTemplate.from_template(self.prompt_template_str)
        self._chain = (
            RunnablePassthrough.assign(
                table_info=lambda x: self.db.get_table_info(),
                dialect=lambda x: self.db.dialect
            )
            | prompt_template
            | llm
            | JsonOutputParser()
            )

    # @mlflow_tracker.track_agent_run('Query generator')
    def run(self, state: GraphState) -> GraphState:
        """
        Recebe o estado, gera um plano de queries em JSON e o adiciona ao estado.
        """
        question = state.get("question")
        id_part = state.get("id_part")
        
        if not question or not id_part:
            log.warning("Chaves 'question' ou 'id_part' não encontradas no estado.")
            return {"error": "ERRO: Pergunta ou ID do participante não encontrado."}

        log.info(f"Gerando plano de queries para a pergunta: '{question}'")
        
        try:
            # MUDANÇA 3: A saída do chain agora é um dicionário (JSON parseado)
            response_json = self._chain.invoke({
                "input": question, 
                "id_part": id_part,
                "nome_part": 'Controllab',
                # Limpa erros anteriores para não influenciar a nova tentativa
                "error": state.get('error'), 
                'query_plan': state.get('query_plan'),
                "nome_part": state.get('nome_part')
            })
            
            # Validação básica da estrutura do JSON
            if "plano" not in response_json or not isinstance(response_json["plano"], list):
                log.error(f"Resposta JSON do LLM não contém a chave 'plano' ou não é uma lista: {response_json}")
                return {"error": "ERRO: Resposta inválida do modelo de linguagem."}
            
            plan: List[QueryStep] = response_json["plano"]
            log.info(f"Plano de queries gerado com {len(plan)} passo(s).")
            nome = response_json["nome_lab_perguntado"] if response_json["perguntando_sobre_laboratorio"] else ""
            
            # MUDANÇA 4: Retorna o plano no campo correto do estado
            return {"query_plan": plan, 'lab_pergunta': nome}

        except json.JSONDecodeError as e:
            log.error(f"Erro ao decodificar o JSON da saída do LLM: {e}")
            return {"error": f"ERRO: O modelo retornou um JSON malformado."}
        except Exception as e:
            # Captura outras exceções inesperadas
            log.error(f"Ocorreu um erro inesperado na geração do plano: {e}")
            return {"error": f"ERRO: Falha crítica no agente gerador de plano."}



    # def _clean_sql_query(self, raw_query_output: str) -> str:
    #     """
    #     Limpa a saída do LLM para extrair apenas a consulta SQL pura.

    #     Esta função lida com:
    #     - Texto introdutório (ex: "SQLQuery:").
    #     - Blocos de código Markdown (```sql ... ```).
    #     - Espaços em branco e novas linhas extra.
    #     """
    #     log.debug(f"Saída SQL bruta do LLM: {raw_query_output}")

    #     # Procura por marcadores comuns que precedem a consulta
    #     if "SQLQuery:" in raw_query_output:
    #         query = raw_query_output.split("SQLQuery:")[1]
    #     elif "```sql" in raw_query_output:
    #         query = raw_query_output.split("```sql")[1].split("```")[0]
    #     else:
    #         # Se nenhum marcador for encontrado, assume que a consulta começa com SELECT
    #         select_pos = raw_query_output.find("SELECT")
    #         if select_pos != -1:
    #             query = raw_query_output[select_pos:]
    #         else:
    #             # Caso de fallback se a saída for muito inesperada
    #             query = raw_query_output

    #     # Remove espaços em branco, novas linhas e o ponto e vírgula final
    #     cleaned_query = query.strip()
    #     if cleaned_query.endswith(';'):
    #         cleaned_query = cleaned_query[:-1]

    #     pattern = re.compile(r'```\w*\n?')
    #     cleaned_query = pattern.sub('', cleaned_query)
    #     log.info(f"Consulta SQL limpa e extraída: \n{cleaned_query}")
        
        
    #     return cleaned_query

