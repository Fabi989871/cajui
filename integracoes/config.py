"""Configuração das integrações."""
import os

# Trava geral: com False nenhuma integração externa é chamada, mesmo com chaves configuradas.
MODO_REAL_LIBERADO = False


class IntegracaoDesligada(RuntimeError):
    """Integração travada ou sem credenciais."""


def segredo(nome: str) -> str | None:
    """Lê de st.secrets ou de variável de ambiente."""
    try:
        import streamlit as st
        if nome in st.secrets:
            return str(st.secrets[nome])
    except Exception:
        pass
    return os.environ.get(nome)


def exigir(*nomes: str) -> dict:
    if not MODO_REAL_LIBERADO:
        raise IntegracaoDesligada("Integrações travadas no código (MODO_REAL_LIBERADO = False)")
    valores = {n: segredo(n) for n in nomes}
    faltando = [n for n, v in valores.items() if not v]
    if faltando:
        raise IntegracaoDesligada("Falta configurar: " + ", ".join(faltando))
    return valores


def status() -> dict:
    """Estado de cada integração."""
    if not MODO_REAL_LIBERADO:
        return {"Fonte de dados": False, "IA para mensagens": False, "Salesforce": False}
    return {
        "Fonte de dados": all(segredo(n) for n in ("FONTE_DADOS_URL", "FONTE_DADOS_TOKEN")),
        "IA para mensagens": bool(segredo("ANTHROPIC_API_KEY")),
        "Salesforce": all(segredo(n) for n in ("SF_DOMINIO", "SF_CLIENT_ID", "SF_CLIENT_SECRET")),
    }
