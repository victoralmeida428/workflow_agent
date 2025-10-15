import mlflow
import sys
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase

# 1. Importar o módulo de configurações (que carrega o config.yaml)
# É importante que seja o primeiro import da sua aplicação para que tudo seja configurado.
from src.chatbot_orchestrator.config import config

# 2. Importar o logger e configurá-lo
from src.chatbot_orchestrator.utils.logger import setup_logger

# 3. Importar todos os componentes necessários para montar o grafo
from src.chatbot_orchestrator.agents.langchain_query_generator import LangchainQueryGenerator
from src.chatbot_orchestrator.agents.langchain_response_generator import LangChainResponseGenerator
from src.chatbot_orchestrator.tools.sql_tool import SQLExecutor
from src.chatbot_orchestrator.graph.workflow import ChatWorkflow
from src.chatbot_orchestrator.graph.state import GraphState

from sqlalchemy.engine import create_engine

# --- CONFIGURAÇÃO INICIAL ---
# Configura o logger uma única vez com as definições do config.yaml
log = setup_logger(
    log_level=config.logging.level,
    log_file=config.logging.file_path
)

def main():
    """
    Ponto de entrada que monta o workflow, imprime o seu diagrama e o executa.
    """
    log.info("Iniciando a montagem do chatbot orchestrator...")
    log.debug(f"Configurações carregadas: {config.model_dump()}")

    # --- 1. Inicializar Componentes Base (LLMs, Ferramentas) ---
    sql_llm = ChatOpenAI(
        model=config.agents.get('sql_agent').model_name, 
        api_key=config.llm_provider.api_key,
        temperature=config.agents.get('sql_agent').temperature,
        base_url=config.llm_provider.base_url
    )
    
    answer_llm = ChatOpenAI(
        model=config.agents.get('answer_agent').model_name, 
        api_key=config.llm_provider.api_key,
        temperature=config.agents.get('answer_agent').temperature,
        base_url=config.llm_provider.base_url
    )

    db = SQLDatabase.from_uri(config.db.url, include_tables=config.db.include_tables, schema=config.db.db_schema)
    
    sql_tool = SQLExecutor(db)

    # --- 2. Inicializar Agentes (Injetando as dependências) ---
    query_agent = LangchainQueryGenerator(llm=sql_llm, db=db, prompt_template_str=config.agents.get('sql_agent').getPromptStr())
    
    response_agent = LangChainResponseGenerator(
        llm=answer_llm,
        prompt_template=config.agents.get('answer_agent').getPromptStr()
    )

    # --- 3. Construir o Workflow ---
    log.info("A construir o grafo do workflow...")
    workflow_builder = ChatWorkflow(
        query_generation_agent=query_agent,
        response_generation_agent=response_agent,
        sql_tool=sql_tool
    )
    app = workflow_builder.get_runnable()

    # --- 4. Imprimir o Diagrama do Workflow ---
    log.info("Workflow construído com sucesso. Imprimindo diagrama...")
    print("\n" + "="*80)
    print("                DIAGRAMA DO WORKFLOW LANGGRAPH")
    print("="*80)
    # O método get_graph().print_ascii() desenha o fluxo no terminal
    app.get_graph().print_ascii()
    print("="*80 + "\n")


    # --- 5. Executar um Exemplo ---
    log.info("A executar o workflow com uma pergunta de exemplo...")
    try:
        question = sys.argv[1]
    except:
        question = "Quais os modulos mais bem adequado em 2024 ?"

        
        # O input inicial deve corresponder à `GraphState`
    inputs: GraphState = {"question": question, "id_part": 1736}
    
    # app.stream() é útil para ver cada passo a acontecer
    print(f"--- A processar pergunta: '{question}' ---")
    final_state = None
    for step_output in app.stream(inputs):
        step_name = list(step_output.keys())[0]
        step_value = list(step_output.values())[0]
        log.info(f"Passo '{step_name}' concluído.")
        print(f"[{step_name}]: {step_value}\n")
        final_state = step_value 

    log.info(f"Execução finalizada. Resposta: {final_state.get('final_response')}")



if __name__ == "__main__":
    main()

