import os
import yaml
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import re
from typing import List, Optional

load_dotenv()

class LLMSettings(BaseModel):
    """Valida as configurações do LLM."""
    provider_name: str
    model: str
    temperature: float = Field(..., ge=0.0, le=2.0)
    max_tokens: int = Field(..., gt=0)
    api_key: str
    base_url: Optional[str]

class DatabaseSettings(BaseModel):
    url: str
    db_schema: Optional[str]
    include_tables: Optional[List[str]]


class LoggingSettings(BaseModel):
    level: str
    file_path: str

class AgentSettings(BaseModel):
    """Valida as configurações de um agente específico."""
    model_name: str
    prompt_template: str | None = None
    temperature: float = Field(..., ge=0.0, le=2.0)

    def getPromptStr(self):
        file_path = os.path.join('src', "chatbot_orchestrator", 'prompts', f"{self.prompt_template}.xml")
        print(file_path)
        with open(file_path, 'r', encoding='utf-8') as file:
            prompt = file.read()
        return prompt

class MLflowSettings(BaseModel):
    """Valida as configurações do MLflow."""
    tracking_uri: str
    experiment_name: str

class Settings(BaseModel):
    """Modelo principal que aninha todas as outras configurações."""
    llm_provider: LLMSettings
    agents: dict[str, AgentSettings]
    mlflow: MLflowSettings
    logging: LoggingSettings
    db: DatabaseSettings

def load_config(config_path: str = "config.yaml") -> Settings:
    """
    Carrega, valida e retorna as configurações do projeto a partir de um arquivo YAML,
    substituindo placeholders de variáveis de ambiente como ${VAR_NAME}.
    """
    env_pattern = re.compile(r"\$\{(\w+)\}")

    def env_replacer(match):
        """Função auxiliar para ser usada com re.sub"""
        var_name = match.group(1)
        var_value = os.environ.get(var_name)
        if var_value is None:
            raise RuntimeError(
                f"Erro no config.yaml: A variável de ambiente '{var_name}' não foi encontrada. "
                "Verifique se ela está definida no seu arquivo .env."
            )
        return var_value

    try:
        with open(config_path, 'r') as f:
            # 2. Lê o arquivo YAML para uma string de texto
            raw_config_str = f.read()

        # 3. Usa re.sub para encontrar e substituir todos os placeholders
        resolved_config_str = env_pattern.sub(env_replacer, raw_config_str)


        # 4. Carrega a string JÁ RESOLVIDA com o PyYAML
        config_data = yaml.safe_load(resolved_config_str)
        
        # 5. Valida a estrutura com Pydantic
        return Settings(**config_data)

    except FileNotFoundError:
        raise RuntimeError(f"Arquivo de configuração '{config_path}' não encontrado.")
    except Exception as e:
        raise RuntimeError(f"Erro ao carregar ou validar o arquivo de configuração: {e}")

# Instância única das configurações para ser importada em outros módulos
config = load_config()
