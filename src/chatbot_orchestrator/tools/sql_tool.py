
from abc import ABC, abstractmethod
from langchain_community.utilities import SQLDatabase
from typing import Sequence, Dict, Any

class IQueryExecutor(ABC):
    """Interface para um componente que executa queries SQL."""
    @abstractmethod
    def execute(self, query: str) -> str:
        pass

class QueryExecutionError(Exception):
    pass

class SQLExecutor(IQueryExecutor):
    """Implementação concreta para executar a query. Lida com a conexão e erros."""
    def __init__(self, db: SQLDatabase):
        self._db = db

    def execute(self, query: str) -> str | Sequence[Dict[str, Any]]:
        try:
            return self._db.run(query)
        except Exception as e:
            # Lançamos uma exceção customizada para ser tratada pelo orquestrador
            raise QueryExecutionError(f"Erro ao executar a query: {e}")