import mlflow
from functools import wraps
from time import time
from ..config import config

class MLflowTracker:
    def __init__(self, tracking_uri: str, experiment_name: str):
        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment(experiment_name)
        print(f"MLflow Tracker configurado para o experimento '{experiment_name}'")

    def track_agent_run(self, agent_name: str):
        """
        Decorator para monitorar a execução de um nó/agente do grafo no MLflow.
        """
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Inicia o cronômetro para medir a latência
                start_time = time()

                with mlflow.start_run(run_name=f"Agent Run - {agent_name}", nested=True):
                    mlflow.set_tag("agent_name", agent_name)

                    try:
                        # O estado é geralmente o segundo argumento (self, state)
                        state = args[1] if len(args) > 1 else {}
                        
                        # Log do input
                        mlflow.log_param(f"{agent_name}_input_keys", list(state.keys()))
                        mlflow.log_dict(state, "input_state.json")
                        
                        # Executa a função original
                        result = func(*args, **kwargs)

                        # Calcula e loga a latência
                        end_time = time()
                        latency = end_time - start_time
                        mlflow.log_metric(f"{agent_name}_latency_seconds", latency)
                        
                        # Log do output
                        mlflow.log_param(f"{agent_name}_output_keys", list(result.keys()))
                        mlflow.log_dict(result, "output_patch.json")

                        # Extrai e loga métricas de tokens e query SQL do resultado
                        # Supondo que 'result' contenha metadados da execução do LLM e a query
                        
                        # Extrai informações de tokens da estrutura do LangChain
                        # A chave '__end__' é comumente usada para marcar o fim de um nó no LangGraph
                        if "__end__" not in result:
                            last_message = result.get('messages', [{}])[-1]
                            if hasattr(last_message, 'response_metadata'):
                                metadata = last_message.response_metadata
                                if 'token_usage' in metadata:
                                    token_usage = metadata['token_usage']
                                    mlflow.log_metric(f"{agent_name}_input_tokens", token_usage.get('prompt_tokens', 0))
                                    mlflow.log_metric(f"{agent_name}_output_tokens", token_usage.get('completion_tokens', 0))
                                    mlflow.log_metric(f"{agent_name}_total_tokens", token_usage.get('total_tokens', 0))
                        
                        # Salva a query SQL como um artefato de texto
                        if 'sql_query' in result:
                            sql_query = result['sql_query']
                            if sql_query: # Garante que a query não está vazia
                                with open("sql_query.txt", "w") as f:
                                    f.write(sql_query)
                                mlflow.log_artifact("sql_query.txt", artifact_path=f"{agent_name}_artifacts")

                        mlflow.set_tag("status", "success")

                    except Exception as e:
                        # Em caso de erro, calcula a latência até o momento da falha
                        end_time = time()
                        latency = end_time - start_time
                        mlflow.log_metric(f"{agent_name}_latency_seconds", latency)
                        
                        # Loga o erro e marca o status como falha
                        mlflow.set_tag("status", "failed")
                        mlflow.log_param("error_message", str(e))
                        # Propaga a exceção para não interromper o fluxo de erro do programa
                        raise e

                return result
            return wrapper
        return decorator

# Instância do tracker
mlflow_tracker = MLflowTracker(tracking_uri=config.mlflow.tracking_uri, experiment_name="Chatbot Orchestrator")