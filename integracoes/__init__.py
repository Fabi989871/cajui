"""Integrações externas: fonte de dados, IA e Salesforce."""
from .config import MODO_REAL_LIBERADO, IntegracaoDesligada, status
from .fonte_dados import FonteDadosAPI
from .ia_mensagem import RedatorIA
from .salesforce import Salesforce

__all__ = ["MODO_REAL_LIBERADO", "IntegracaoDesligada", "status", "FonteDadosAPI", "RedatorIA", "Salesforce"]
