from abc import ABC, abstractmethod
from typing import Dict

class IAgent(ABC):
    """
    Interface para um Agente (Princípio de Inversão de Dependência - SOLID).
    O orquestrador do grafo dependerá desta abstração, não de implementações concretas.
    """

    @abstractmethod
    def run(self, state: Dict) -> Dict:
        """
        Executa a lógica do agente.

        Args:
            state (Dict): O estado atual do grafo.

        Returns:
            Dict[str, Any]: Um dicionário contendo as modificações a serem feitas no estado.
        """
        pass