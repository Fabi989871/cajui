"""Geração da frase personalizada do primeiro e-mail."""
import re

import requests

from .config import exigir, segredo

INSTRUCOES = """Você ajuda um SDR da Caju (benefícios corporativos) a personalizar um e-mail.
Escreva UMA frase, em português do Brasil, de até 220 caracteres, conectando algo do texto público da empresa
a benefícios para os colaboradores dela.
Regras:
- Use só fatos que estão no texto fornecido. Não invente números, clientes, prêmios ou notícias.
- Não cite nomes de pessoas nem dados pessoais.
- Não prometa descontos, preços ou resultados.
- Tom profissional e leve. Sem emojis.
Responda só com a frase."""


class RedatorIA:
    def __init__(self, cliente=None, modelo: str | None = None):
        if cliente is None:
            chave = exigir("ANTHROPIC_API_KEY")["ANTHROPIC_API_KEY"]
            import anthropic
            cliente = anthropic.Anthropic(api_key=chave)
        self.cliente = cliente
        self.modelo = modelo or segredo("ANTHROPIC_MODELO") or "claude-haiku-5-5"

    @staticmethod
    def texto_do_site(url: str, limite: int = 4000) -> str:
        """Texto do site público da empresa."""
        if not url:
            return ""
        if not url.startswith("http"):
            url = "https://" + url
        html = requests.get(url, timeout=10, headers={"User-Agent": "FilaCaju/1.0"}).text
        texto = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
        texto = re.sub(r"<[^>]+>", " ", texto)
        return re.sub(r"\s+", " ", texto).strip()[:limite]

    def frase_unica(self, lead: dict, texto_publico: str) -> str | None:
        if not texto_publico:
            return None
        pedido = (f"Empresa: {lead['empresa']} · setor {lead.get('setor', '')} · {lead.get('funcionarios', '')} pessoas · "
                  f"{lead.get('cidade', '')}\nTexto público do site:\n{texto_publico}")
        resp = self.cliente.messages.create(model=self.modelo, max_tokens=150, system=INSTRUCOES,
                                            messages=[{"role": "user", "content": pedido}])
        frase = resp.content[0].text.strip()
        return frase if self.aprovada(frase, texto_publico) else None

    @staticmethod
    def aprovada(frase: str, texto_publico: str) -> bool:
        """Valida a frase gerada."""
        if not frase or len(frase) > 240 or "\n" in frase:
            return False
        for numero in re.findall(r"\d+", frase):
            if numero not in texto_publico:
                return False
        proibidas = ["desconto", "garant", "grátis", "gratuito", "@", "http"]
        return not any(p in frase.lower() for p in proibidas)
