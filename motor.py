"""Regras de limpeza, pontuação, mensagens e cadência do CajuÍ."""
from __future__ import annotations

import json
import random
import re
import unicodedata
from datetime import date, timedelta

import pandas as pd

DATA_REFERENCIA = date(2026, 12, 1)

# pesos iniciais do potencial (teto por critério)
PESOS_INICIAIS = {
    "porte": {"Média (50-299)": 40, "Grande (300+)": 34, "Pequena (5-49)": 22},
    "cargo": {"Gerente de RH": 35, "Coordenador(a) de Pessoas": 31, "Diretor(a) Financeiro": 31,
              "Sócio(a)-administrador": 28, "Analista de DP": 16, "Assistente Administrativo": 6},
    "origem": {"Indicação de cliente": 25, "Leads perdidos (reabordagem)": 17, "Lista de feira": 15,
               "Pesquisa no LinkedIn": 12, "Lista comprada": 6},
}
TETO = {"porte": 40, "cargo": 35, "origem": 25}

DDD = {"São Paulo": "11", "Campinas": "19", "Ribeirão Preto": "16", "Belo Horizonte": "31", "Curitiba": "41",
       "Recife": "81", "Florianópolis": "48", "Porto Alegre": "51", "Goiânia": "62", "Salvador": "71",
       "Fortaleza": "85", "Rio de Janeiro": "21"}

SETOR = {
    "Varejo": ("equipe grande, em turnos e com rotatividade alta", "cada colaborador escolhe onde usar o benefício, o que ajuda a reter quem está no caixa e no estoque"),
    "Logística": ("motoristas e equipe operacional na rua o dia todo", "o cartão é Visa e aceito em qualquer maquininha, então o benefício funciona onde a equipe estiver"),
    "Saúde": ("plantões e escalas 24 horas", "cada profissional usa o saldo do jeito que cabe na rotina dele, sem cartões separados"),
    "Indústria": ("chão de fábrica, convenções coletivas e regras do PAT", "o benefício fica flexível e em conformidade com CLT e PAT, sem planilha paralela no DP"),
    "Serviços": ("time enxuto que precisa reter gente boa", "um único cartão com várias categorias de benefício vira diferencial na hora de contratar"),
    "Atacado": ("times operacional e comercial com necessidades bem diferentes", "cada pessoa distribui o saldo entre as categorias que fazem sentido pra ela"),
    "Construção": ("equipes espalhadas em canteiros diferentes", "um único cartão é aceito em qualquer lugar, com gestão centralizada pro RH"),
    "Agronegócio": ("equipes no campo e em cidades com pouca rede credenciada", "o saldo é aceito em qualquer maquininha, até em cidade pequena"),
    "Educação": ("professores e equipe administrativa com rotinas bem diferentes", "os benefícios ficam flexíveis num app simples, que o time usa sem precisar de suporte"),
    "Tecnologia": ("disputa forte por talento", "benefícios flexíveis e reconhecimento ficam num só lugar, o que ajuda a atrair e reter"),
}
CARGO = {
    "Gerente de RH": ("experiência e retenção do time", "quando o colaborador escolhe como usar o benefício, a percepção de valor e a retenção sobem"),
    "Coordenador(a) de Pessoas": ("experiência e retenção do time", "quando o colaborador escolhe como usar o benefício, a percepção de valor e a retenção sobem"),
    "Analista de DP": ("a operação de benefícios", "a Caju divulga até 30% menos esforço operacional para RH e DP"),
    "Assistente Administrativo": ("a operação de benefícios", "a Caju divulga até 30% menos esforço operacional para RH e DP"),
    "Diretor(a) Financeiro": ("custo e controle de benefícios", "um fornecedor no lugar de vários, com conformidade CLT e PAT"),
    "Sócio(a)-administrador": ("a gestão da empresa", "benefícios, despesas e gestão de pessoas ficam num app só"),
}
ORIGEM = {
    "Indicação de cliente": "Recebi o contato de vocês por indicação de um cliente da Caju.",
    "Leads perdidos (reabordagem)": "Já conversamos há um tempo, e a Caju mudou bastante desde então.",
    "Lista de feira": "Vi que vocês estiveram na mesma feira que a Caju.",
    "Pesquisa no LinkedIn": "Tenho acompanhado vocês pelo LinkedIn.",
    "Lista comprada": "",
}


# utilidades
def so_digitos(v) -> str:
    return re.sub(r"\D", "", str(v)) if pd.notna(v) else ""


def normaliza(v) -> str:
    s = unicodedata.normalize("NFD", str(v or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower().replace(".", "").replace(",", "")
    return re.sub(r"\s+", " ", s).strip()


def nome_curto(s: str) -> str:
    return re.sub(r"\s+(Ltda\.?|S\.A\.|ME|Eireli)$", "", str(s), flags=re.I).strip()


def titulo(s: str) -> str:
    s = str(s)
    return s.title() if s.isupper() else s


def proximo_dia_util(base: date | None = None) -> date:
    d = (base or date.today()) + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def dia_util(n: int, inicio: date | None = None) -> date:
    inicio = inicio or proximo_dia_util()
    d = inicio
    while d.weekday() >= 5:
        d += timedelta(days=1)
    k = 1
    while k < n:
        d += timedelta(days=1)
        if d.weekday() < 5:
            k += 1
    return d


def carregar(arquivo) -> dict[str, pd.DataFrame]:
    abas = pd.read_excel(arquivo, sheet_name=None)
    faltando = {"Lista_Prospeccao", "Base_Mercado", "Clientes_Atuais"} - set(abas)
    if faltando:
        raise ValueError("Abas que faltam no arquivo: " + ", ".join(sorted(faltando)))
    return abas


# notas
def potencial(lead: dict, pesos: dict) -> tuple[int, list]:
    partes = [(f"Porte: {lead['porte']}", pesos["porte"].get(lead["porte"], 15)),
              (f"Cargo: {lead['cargo']}", pesos["cargo"].get(lead["cargo"], 10)),
              (f"Origem: {lead['origem']}", pesos["origem"].get(lead["origem"], 8))]
    return min(100, sum(p for _, p in partes)), partes


def prontidao(lead: dict) -> tuple[int, list]:
    nao_decide = lead["cargo"] == "Assistente Administrativo"
    if lead["email"]:
        email = ("E-mail genérico" if lead["email_generico"] else "E-mail com domínio suspeito" if lead["acento"] else "E-mail direto",
                 8 if lead["email_generico"] or lead["acento"] else 20)
    else:
        email = ("Sem e-mail", 0)
    idade = lead["idade"]
    partes = [("CNPJ encontrado na fonte", 20),
              ("Contato não é decisor" if nao_decide else "Decisor identificado", 0 if nao_decide else 20),
              email,
              ("Telefone" if lead["telefone"] else "Sem telefone", 15 if lead["telefone"] else 0),
              ("LinkedIn" if lead["linkedin"] else "Sem LinkedIn", 5 if lead["linkedin"] else 0),
              (f"Dado de {idade} dias atrás", 20 if idade <= 180 else 10 if idade <= 365 else 0)]
    return sum(p for _, p in partes), partes


def faixa(pot: int) -> str:
    return "A" if pot >= 75 else "B" if pot >= 55 else "C"


# mensagens e cadência
def mensagens(lead: dict) -> dict:
    e = nome_curto(lead["empresa"])
    primeiro = lead["decisor"].split(" ")[0]
    dor, ganho = SETOR.get(lead["setor"], ("rotinas diferentes no mesmo time", "os benefícios ficam flexíveis num cartão só"))
    tema, arg = CARGO.get(lead["cargo"], ("benefícios", "benefícios flexíveis"))
    oi = f"Olá, equipe {e}!" if lead["email_generico"] else f"Oi, {primeiro}, tudo bem?"
    oi2 = f"Olá, equipe {e}!" if lead["email_generico"] else f"Oi, {primeiro}!"
    gancho = ORIGEM.get(lead["origem"], "")
    st = str(lead["setor"]).lower()
    sair = "Se não fizer sentido agora, é só responder “sair” que eu não escrevo mais."
    return {
        "email1": {"canal": "E-mail", "assunto": f"Raio-X de benefícios da {e}",
                   "corpo": f"{oi}\n\n{gancho + ' ' if gancho else ''}Montei um Raio-X de 1 página sobre benefícios na {e}: o que empresas de {st} costumam enfrentar ({dor}) e uma calculadora rápida de quanto tempo o RH e o DP poderiam recuperar.\n\nSe algo ali fizer sentido para quem cuida de {tema}, topa 20 minutos para a gente olhar junto?\n\nAbraço,\n{{SDR}}\n\n{sair}"},
        "email2": {"canal": "E-mail", "assunto": f"Re: Raio-X de benefícios da {e}",
                   "corpo": f"{oi2}\n\nUm ponto do Raio-X que pesa para quem olha {tema} em {st}: {arg}.\n\nCom a Caju, {ganho}. Te mostro em 20 minutos como ficaria aí. Qual dia é melhor?\n\n{{SDR}}\n\n{sair}"},
        "email3": {"canal": "E-mail", "assunto": "Fecho por aqui?",
                   "corpo": f"{oi2}\n\nNão quero lotar sua caixa. Se benefícios não forem prioridade agora, tudo bem: o Raio-X fica com você. Se outra pessoa cuida disso aí, você me indica?\n\n{{SDR}}"},
        "ligacao": {"canal": "Ligação", "assunto": "Roteiro",
                    "corpo": f"Abertura: “{primeiro}, aqui é {{SDR}}, da Caju. Te mandei um Raio-X de benefícios da {e}, conseguiu ver?”\nGancho: {dor}.\nPergunta: “Hoje vocês dão um cartão para cada benefício ou algo flexível?”\nObjetivo: agendar 20 minutos.\nPedir permissão para seguir pelo WhatsApp."},
        "linkedin": {"canal": "LinkedIn", "assunto": "Conexão (manual)",
                     "corpo": f"{primeiro}, trabalho com benefícios para empresas de {st} e preparei um Raio-X rápido da {e}. Posso te adicionar e mandar?"},
        "whats": {"canal": "WhatsApp", "assunto": "Só com permissão",
                  "corpo": f"{primeiro}, aqui é {{SDR}}, da Caju, como combinamos na ligação. Te mando o Raio-X por aqui. Pode ser {{dia}} para os 20 minutos?"},
    }


def cadencia(lead: dict) -> list[dict]:
    modelo = {"A": [(1, "email1"), (1, "linkedin"), (3, "ligacao"), (5, "email2"), (8, "ligacao"), (8, "whats"), (12, "email3")],
              "B": [(1, "email1"), (4, "ligacao"), (7, "email2"), (12, "email3")],
              "C": [(1, "email1"), (8, "email2")]}[lead["faixa"]]
    passos = [(d, k) for d, k in modelo
              if not ((k.startswith("email") and not lead["email"]) or (k in ("ligacao", "whats") and not lead["telefone"])
                      or (k == "linkedin" and not lead["linkedin"]))]
    if not lead["email"] and lead["telefone"] and not any(d == 1 for d, _ in passos):
        passos.insert(0, (1, "ligacao"))
    return [{"dia": d, "data": dia_util(d), "chave": k} for d, k in passos]


# processamento
def processar(abas: dict[str, pd.DataFrame], pesos: dict | None = None) -> tuple[list[dict], pd.DataFrame]:
    pesos = pesos or PESOS_INICIAIS
    L, M, C = abas["Lista_Prospeccao"], abas["Base_Mercado"], abas["Clientes_Atuais"]
    mercado = {so_digitos(r.cnpj): r for r in M.itertuples()}
    clientes = {so_digitos(r.cnpj): r for r in C.itertuples()}
    clientes_nome = {normaliza(r.razao_social): r for r in C.itertuples()}
    vistos: dict[str, str] = {}
    leads, registro = [], []

    for r in L.itertuples():
        c = so_digitos(r.cnpj)
        base = {"id": r.id_empresa, "empresa": titulo(r.razao_social), "cnpj": r.cnpj if pd.notna(r.cnpj) else "",
                "cidade": r.cidade, "uf": r.uf, "origem": r.origem,
                "site": r.site if "site" in L.columns and pd.notna(r.site) else ""}

        def reg(etapa, res, motivo):
            registro.append({"ID": r.id_empresa, "Empresa": r.razao_social, "Etapa": etapa, "Resultado": res, "Motivo": motivo})

        if len(c) != 14:
            reg("Limpeza", "Dados insuficientes", "Sem CNPJ: não dá para cruzar com a fonte nem com os clientes")
            leads.append({**base, "status": "Dados insuficientes", "motivo": "Sem CNPJ"}); continue
        if c in vistos:
            reg("Limpeza", "Bloqueado", f"Duplicada de {vistos[c]} (mesmo CNPJ, nome escrito diferente)")
            leads.append({**base, "status": "Bloqueado", "motivo": f"Duplicada de {vistos[c]}"}); continue
        vistos[c] = r.id_empresa
        if c in clientes:
            perdido = str(r.origem).startswith("Leads perdidos")
            reg("Limpeza", "Bloqueado", f"Já é cliente desde {pd.Timestamp(clientes[c].cliente_desde).date()}" + (" (estava como “lead perdido”: CRM desatualizado)" if perdido else ""))
            leads.append({**base, "status": "Bloqueado", "motivo": "Já é cliente"}); continue
        if normaliza(r.razao_social) in clientes_nome:
            reg("Limpeza", "Pendente", "Mesmo nome de cliente com outro CNPJ: pode ser filial")
            leads.append({**base, "status": "Pendente", "motivo": "Pode ser filial de cliente"}); continue
        m = mercado.get(c)
        if m is None:
            reg("Enriquecimento", "Dados insuficientes", "CNPJ não encontrado na fonte de dados")
            leads.append({**base, "status": "Dados insuficientes", "motivo": "Não encontrado na fonte"}); continue

        email = m.email if pd.notna(m.email) else ""
        tel = m.telefone if pd.notna(m.telefone) else ""
        lead = {**base, "setor": m.setor, "funcionarios": int(m.n_funcionarios), "porte": m.porte,
                "decisor": m.decisor_nome, "cargo": m.decisor_cargo, "email": email, "telefone": tel,
                "linkedin": m.linkedin if pd.notna(m.linkedin) else "",
                "atualizado_em": pd.Timestamp(m.atualizado_em).date()}
        lead["idade"] = (DATA_REFERENCIA - lead["atualizado_em"]).days
        lead["email_generico"] = bool(re.match(r"^(contato|comercial|rh|financeiro|adm|vendas|sac)@", email, re.I))
        lead["acento"] = bool(re.search(r"[^\x00-\x7F]", email.split("@")[-1])) if email else False
        lead["ddd_outra_cidade"] = bool(tel and DDD.get(r.cidade) and not tel.startswith(f"({DDD[r.cidade]})"))
        lead["ja_existe_no_crm"] = str(r.origem).startswith("Leads perdidos")
        pend = []
        if lead["idade"] > 365: pend.append("Dado com mais de 1 ano")
        if lead["cargo"] == "Assistente Administrativo": pend.append("Contato não decide")
        if not email and not tel: pend.append("Sem e-mail e sem telefone")
        alertas = [a for a, ok in [("E-mail genérico", lead["email_generico"]), ("Domínio com acento", lead["acento"]),
                                   ("DDD de outra cidade", lead["ddd_outra_cidade"])] if ok]
        lead.update(pendencias=pend, alertas=alertas, status="Pendente" if pend else "Pronto",
                    motivo="; ".join(pend))
        recalcular(lead, pesos)
        lead["mensagens"] = mensagens(lead)
        reg("Enriquecimento", lead["status"], lead["motivo"] or f"Potencial {lead['potencial']} · Prontidão {lead['prontidao']}")
        leads.append(lead)
    return leads, pd.DataFrame(registro)


def recalcular(lead: dict, pesos: dict) -> None:
    lead["potencial"], lead["potencial_partes"] = potencial(lead, pesos)
    lead["prontidao"], lead["prontidao_partes"] = prontidao(lead)
    lead["faixa"] = faixa(lead["potencial"])
    lead["cadencia"] = cadencia(lead)


# salesforce
MAPA_SALESFORCE = [
    ("Primeiro nome", "FirstName", lambda x: x["decisor"].split(" ")[0]),
    ("Sobrenome", "LastName", lambda x: " ".join(x["decisor"].split(" ")[1:]) or "—"),
    ("Empresa", "Company", lambda x: x["empresa"]),
    ("Cargo", "Title", lambda x: x["cargo"]),
    ("E-mail", "Email", lambda x: "" if x["acento"] else x["email"]),
    ("Telefone", "Phone", lambda x: x["telefone"]),
    ("Setor", "Industry", lambda x: x["setor"]),
    ("Funcionários", "NumberOfEmployees", lambda x: x["funcionarios"]),
    ("Cidade", "City", lambda x: x["cidade"]),
    ("UF", "State", lambda x: x["uf"]),
    ("Origem", "LeadSource", lambda x: x["origem"]),
    ("CNPJ (chave)", "CNPJ__c", lambda x: so_digitos(x["cnpj"])),
    ("Potencial", "Potencial__c", lambda x: x["potencial"]),
    ("Prontidão", "Prontidao_Dado__c", lambda x: x["prontidao"]),
    ("Faixa", "Faixa__c", lambda x: x["faixa"]),
    ("Motivo da prioridade", "Motivo_Prioridade__c", lambda x: " | ".join(p for p, _ in sorted(x["potencial_partes"], key=lambda t: -t[1])[:2])),
    ("Alertas", "Alertas__c", lambda x: " | ".join(x["alertas"])),
    ("Mensagem aprovada", "Primeira_Mensagem__c", lambda x: x["mensagens"]["email1"]["assunto"]),
    ("Status", "Status", lambda x: "Em cadência"),
]


def payload_upsert(lead: dict) -> str:
    corpo = {sf: f(lead) for _, sf, f in MAPA_SALESFORCE if sf != "CNPJ__c"}
    return (f"PATCH /services/data/v62.0/sobjects/Lead/CNPJ__c/{so_digitos(lead['cnpj'])}\n"
            "Authorization: Bearer {token OAuth}\nContent-Type: application/json\n\n"
            + json.dumps(corpo, ensure_ascii=False, indent=2))


def csv_leads(aprovados: list[dict]) -> str:
    return pd.DataFrame([{sf: f(x) for _, sf, f in MAPA_SALESFORCE} for x in aprovados]).to_csv(index=False)


def csv_cadencia(aprovados: list[dict]) -> str:
    linhas = []
    for x in aprovados:
        for p in x["cadencia"]:
            m = x["mensagens"][p["chave"]]
            linhas.append({"CNPJ__c": so_digitos(x["cnpj"]), "Company": x["empresa"], "Contato": x["decisor"],
                           "Passo": f"Dia {p['dia']}", "Data": p["data"].strftime("%d/%m/%Y"), "Canal": m["canal"],
                           "Tipo": "Automático" if m["canal"] == "E-mail" else "Tarefa para o SDR",
                           "Assunto": m["assunto"], "Mensagem": m["corpo"]})
    return pd.DataFrame(linhas).to_csv(index=False)


# aprendizado
TAXAS_HISTORICO_TESTE = {
    "porte": {"Pequena (5-49)": 1.25, "Média (50-299)": 1.0, "Grande (300+)": 0.75},
    "cargo": {"Sócio(a)-administrador": 1.5, "Gerente de RH": 1.1, "Coordenador(a) de Pessoas": 1.0,
              "Diretor(a) Financeiro": 0.75, "Analista de DP": 0.7, "Assistente Administrativo": 0.4},
    "origem": {"Indicação de cliente": 2.2, "Lista de feira": 1.2, "Leads perdidos (reabordagem)": 0.9,
               "Pesquisa no LinkedIn": 0.9, "Lista comprada": 0.5},
}


def aprender(leads: list[dict], pesos: dict, resultados_reais: dict | None = None, n: int = 1600, semente: int = 20261201,
             historico_teste: bool = True):
    """Mede a taxa de reunião por valor e move os pesos metade do caminho."""
    pool = [x for x in leads if "potencial" in x]
    rnd = random.Random(semente)
    hist = []
    for _ in range(n if historico_teste else 0):
        x = rnd.choice(pool)
        p_err = 0.07 if x["idade"] <= 180 else 0.2 if x["idade"] <= 365 else 0.4
        errado = rnd.random() < p_err
        p = min(0.6, 0.06 * TAXAS_HISTORICO_TESTE["porte"].get(x["porte"], 1) * TAXAS_HISTORICO_TESTE["cargo"].get(x["cargo"], 1)
                * TAXAS_HISTORICO_TESTE["origem"].get(x["origem"], 1) * (0.7 if x["email_generico"] else 1))
        hist.append((x, errado, (not errado) and rnd.random() < p))
    for x in pool:
        r = (resultados_reais or {}).get(x["id"])
        if r:
            hist.append((x, r == "Decisor errado", r == "Reunião marcada"))
    base = sum(h[2] for h in hist) / len(hist) if hist else 0
    k = 20
    novos, tabela = {}, []
    for g in ("porte", "cargo", "origem"):
        linhas = []
        for v in PESOS_INICIAIS[g]:
            hs = [h for h in hist if h[0][g] == v]
            m = sum(h[2] for h in hs)
            linhas.append({"grupo": g, "valor": v, "abordagens": len(hs), "reunioes": m, "taxa": (m + k * base) / (len(hs) + k)})
        mx = max(l["taxa"] for l in linhas)
        novos[g] = {}
        for l in linhas:
            antes = pesos[g][l["valor"]]
            depois = round(0.5 * antes + 0.5 * TETO[g] * l["taxa"] / mx) if mx else antes
            novos[g][l["valor"]] = depois
            tabela.append({"Critério": g.capitalize(), "Valor": l["valor"], "Antes": antes,
                           "Taxa de reunião": f"{(l['reunioes'] / l['abordagens'] * 100 if l['abordagens'] else 0):.1f}%".replace(".", ","),
                           "Depois": depois, "Mudança": depois - antes})
    idade = []
    for nome, f in [("até 180 dias", lambda x: x["idade"] <= 180), ("181 a 365 dias", lambda x: 180 < x["idade"] <= 365),
                    ("mais de 1 ano", lambda x: x["idade"] > 365)]:
        hs = [h for h in hist if f(h[0])]
        idade.append({"Idade do dado": nome, "Decisor errado": round(100 * sum(h[1] for h in hs) / len(hs)) if hs else 0})
    return novos, pd.DataFrame(tabela), pd.DataFrame(idade), len(hist), sum(h[2] for h in hist)


# correção, busca com IA e desbloqueio
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabriela", "Henrique", "Isabela", "João",
         "Larissa", "Marcos", "Natália", "Otávio", "Paula", "Rafael", "Sabrina", "Thiago", "Vanessa", "Wagner"]
SOBRENOMES = ["Almeida", "Barbosa", "Cardoso", "Dias", "Ferreira", "Gomes", "Lima", "Martins", "Nogueira",
              "Oliveira", "Pereira", "Ribeiro", "Santos", "Teixeira", "Vieira"]
PALAVRAS_SETOR = [("logist", "Logística"), ("transport", "Logística"), ("clinic", "Saúde"), ("hospital", "Saúde"),
                  ("laborat", "Saúde"), ("escola", "Educação"), ("colegio", "Educação"), ("constru", "Construção"),
                  ("engenharia", "Construção"), ("tech", "Tecnologia"), ("software", "Tecnologia"), ("metal", "Indústria"),
                  ("industr", "Indústria"), ("fabrica", "Indústria"), ("agro", "Agronegócio"), ("fazenda", "Agronegócio"),
                  ("atacad", "Atacado"), ("distribuidora", "Atacado"), ("supermercado", "Varejo"), ("mercado", "Varejo"),
                  ("rede", "Varejo"), ("comercial", "Varejo"), ("loja", "Varejo")]


def porte_de(func: int) -> str:
    return "Pequena (5-49)" if func < 50 else "Média (50-299)" if func < 300 else "Grande (300+)"


def avaliar(lead: dict, pesos: dict) -> None:
    """Recalcula alertas, pendências, notas e status."""
    lead["idade"] = (DATA_REFERENCIA - lead["atualizado_em"]).days
    email, tel = lead.get("email") or "", lead.get("telefone") or ""
    lead["email_generico"] = bool(re.match(r"^(contato|comercial|rh|financeiro|adm|vendas|sac)@", email, re.I))
    lead["acento"] = bool(re.search(r"[^\x00-\x7F]", email.split("@")[-1])) if email else False
    lead["ddd_outra_cidade"] = bool(tel and DDD.get(lead["cidade"]) and not tel.startswith(f"({DDD[lead['cidade']]})"))
    lead["ja_existe_no_crm"] = str(lead["origem"]).startswith("Leads perdidos")
    pend = []
    if lead["idade"] > 365: pend.append("Dado com mais de 1 ano")
    if lead["cargo"] == "Assistente Administrativo": pend.append("Contato não decide")
    if not email and not tel: pend.append("Sem e-mail e sem telefone")
    if lead.get("confirmar_ia"): pend.append("Confirmar dado encontrado pela IA")
    lead["pendencias"] = pend
    lead["alertas"] = [a for a, ok in [("E-mail genérico", lead["email_generico"]), ("Domínio com acento", lead["acento"]),
                                       ("DDD de outra cidade", lead["ddd_outra_cidade"])] if ok]
    if lead.get("status") not in ("Aprovado", "Descartado") or pend:
        lead["status"] = "Pendente" if pend else "Pronto"
    lead["motivo"] = "; ".join(pend)
    recalcular(lead, pesos)
    lead["mensagens"] = mensagens(lead)


def buscar_com_ia(lead: dict) -> dict:
    """Busca na segunda fonte. Retorna a proposta sem gravar."""
    rnd = random.Random(f"{lead['id']}{lead['empresa']}")
    nome = f"{rnd.choice(NOMES)} {rnd.choice(SOBRENOMES)}"
    dominio = (lead.get("email") or "").split("@")[-1]
    if not dominio or re.search(r"[^\x00-\x7F]", dominio):
        dominio = re.sub(r"[^a-z0-9]", "", normaliza(nome_curto(lead["empresa"]))) + ".example.com.br"
    email = re.sub(r"\s+", ".", normaliza(nome)) + "@" + dominio
    tel = f"({DDD.get(lead['cidade'], '11')}) 9{rnd.randint(1000, 9999)}-{rnd.randint(1000, 9999)}"
    prop = {}
    if "potencial" not in lead:
        func = rnd.randint(20, 400)
        setor = next((s for k, s in PALAVRAS_SETOR if k in normaliza(lead["empresa"])), "Serviços")
        if len(so_digitos(lead["cnpj"])) != 14:
            prop["cnpj"] = f"{rnd.randint(10, 99)}.{rnd.randint(100, 999)}.{rnd.randint(100, 999)}/0001-{rnd.randint(10, 99)}"
        prop.update(setor=setor, funcionarios=func, porte=porte_de(func), decisor=nome,
                    cargo=rnd.choice(["Gerente de RH", "Coordenador(a) de Pessoas"]), email=email, telefone=tel,
                    linkedin="", atualizado_em=DATA_REFERENCIA)
        return prop
    if lead["cargo"] == "Assistente Administrativo":
        prop.update(decisor=nome, cargo="Gerente de RH", email=email)
    if lead["idade"] > 365:
        prop["atualizado_em"] = DATA_REFERENCIA
    if not lead.get("email") and not lead.get("telefone"):
        prop.update(email=email, telefone=tel)
    if lead.get("email_generico") or lead.get("acento"):
        prop["email"] = re.sub(r"\s+", ".", normaliza(lead["decisor"])) + "@" + dominio
    return prop


def aplicar(lead: dict, campos: dict, pesos: dict, origem: str) -> None:
    lead.update({k: v for k, v in campos.items() if v not in (None, "")})
    if "funcionarios" in campos:
        lead["porte"] = porte_de(int(lead["funcionarios"]))
    lead["fonte"] = origem
    lead.setdefault("linkedin", "")
    lead["confirmar_ia"] = origem.startswith("Fonte de teste (IA)")
    if lead["status"] == "Dados insuficientes":
        lead["status"] = "Pendente"
    avaliar(lead, pesos)


def enriquecer_pela_fonte(lead: dict, abas: dict, pesos: dict) -> bool:
    """Procura o CNPJ na Base_Mercado."""
    M = abas["Base_Mercado"]
    achou = M[M["cnpj"].map(so_digitos) == so_digitos(lead.get("cnpj"))]
    if achou.empty:
        lead.update(status="Dados insuficientes", motivo="Não encontrado na fonte")
        return False
    m = achou.iloc[0]
    lead.update(setor=m.setor, funcionarios=int(m.n_funcionarios), porte=m.porte, decisor=m.decisor_nome,
                cargo=m.decisor_cargo, email=m.email if pd.notna(m.email) else "",
                telefone=m.telefone if pd.notna(m.telefone) else "",
                linkedin=m.linkedin if pd.notna(m.linkedin) else "",
                atualizado_em=pd.Timestamp(m.atualizado_em).date(), fonte="Fonte de dados", status="Pendente")
    avaliar(lead, pesos)
    return True


def registro_salesforce(lead: dict) -> dict:
    """Campos do Lead para a API."""
    return {sf: f(lead) for _, sf, f in MAPA_SALESFORCE if sf != "Status"} | {"Status": "Open - Not Contacted"}


def raiox_pdf(lead: dict, horas: int) -> bytes:
    """Gera o Raio-X em PDF (A4)."""
    from fpdf import FPDF

    def t(s):
        return str(s).replace("—", "-").replace("–", "-").replace("→", "->").encode("latin-1", "replace").decode("latin-1")

    G, G2, R, Y, YS, INK, MU = (20, 64, 47), (31, 107, 74), (228, 67, 47), (255, 200, 69), (255, 245, 214), (29, 36, 32), (95, 107, 100)
    dor, ganho = SETOR.get(lead.get("setor"), ("rotinas diferentes no mesmo time", "os benefícios ficam flexíveis num cartão só"))
    foco = CARGO.get(lead.get("cargo"), ("a operação de benefícios", ""))[0]
    pdf = FPDF(format="A4", unit="mm")
    pdf.set_auto_page_break(False)
    pdf.add_page()
    M, W = 18, 210
    pdf.set_fill_color(*G); pdf.rect(0, 0, W, 52, "F")
    pdf.set_fill_color(*R); pdf.rect(0, 52, W, 2.5, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10); pdf.text(M, 16, t("RAIO-X DE BENEFÍCIOS · PREPARADO PELA CAJU"))
    pdf.set_font("Helvetica", "B", 24); pdf.text(M, 30, t(nome_curto(lead["empresa"]))[:34])
    pdf.set_font("Helvetica", "", 11)
    pdf.text(M, 40, t("Para " + (lead.get("decisor") or "o time de RH") + (", " + lead["cargo"] if lead.get("cargo") else "")))
    pdf.set_fill_color(*Y); pdf.rect(W - M - 38, 14, 38, 24, "F", round_corners=True, corner_radius=3)
    pdf.set_text_color(58, 42, 0); pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(W - M - 38, 17); pdf.cell(38, 9, t(lead.get("funcionarios", "")), align="C")
    pdf.set_font("Helvetica", "", 8.5); pdf.set_xy(W - M - 38, 27); pdf.cell(38, 6, "colaboradores", align="C")

    y = 64

    def secao(titulo, itens):
        nonlocal y
        pdf.set_text_color(*G2); pdf.set_font("Helvetica", "B", 12.5); pdf.text(M, y, t(titulo)); y += 4
        pdf.set_text_color(*INK); pdf.set_font("Helvetica", "", 11)
        for item in itens:
            pdf.set_fill_color(*R); pdf.ellipse(M + 0.5, y + 2.2, 2, 2, "F")
            pdf.set_xy(M + 5, y); pdf.multi_cell(W - 2 * M - 5, 5.4, t(item)); y = pdf.get_y() + 1.5
        y += 7

    secao(f"O que empresas de {str(lead.get('setor', '')).lower()} costumam enfrentar", [dor[0].upper() + dor[1:] + "."])
    pdf.set_text_color(*G2); pdf.set_font("Helvetica", "B", 12.5); pdf.text(M, y, "Quanto tempo o RH e o DP podem recuperar"); y += 4
    pdf.set_fill_color(*YS); pdf.rect(M, y, W - 2 * M, 28, "F", round_corners=True, corner_radius=3)
    pdf.set_text_color(*INK); pdf.set_font("Helvetica", "", 11)
    pdf.text(M + 6, y + 9, t(f"Horas por mês gastas hoje com benefícios (informadas por vocês): {horas} h"))
    pdf.text(M + 6, y + 16, t("A Caju divulga até 30% menos esforço operacional para RH e DP. Isso é:"))
    pdf.set_text_color(*G); pdf.set_font("Helvetica", "B", 15); pdf.text(M + 6, y + 24, t(f"até {round(horas * 0.3)} horas por mês de volta"))
    y += 40
    secao(f"Como a Caju resolve (foco: {foco})", ["Com a Caju, " + ganho + ".", "Até 8 categorias de benefício no mesmo cartão Caju Visa.",
                                                 "Mais de 70 mil empresas e 1,3 milhão de colaboradores já usam."])
    secao("Perguntas para a nossa conversa", ["Quantos fornecedores de benefício vocês administram hoje?",
                                              "Quanto tempo o DP gasta por mês com conferência e reposição de cartões?",
                                              "O time sente que o benefício combina com a rotina dele?"])
    pdf.set_draw_color(230, 225, 216); pdf.line(M, 278, W - M, 278)
    pdf.set_text_color(*MU); pdf.set_font("Helvetica", "", 8.5); pdf.set_xy(M, 281)
    pdf.set_font("Helvetica", "B", 9); pdf.set_text_color(*G); pdf.text(M, 286, "caju")
    pdf.set_font("Helvetica", "", 8.5); pdf.set_text_color(*MU); pdf.text(M + 9, 286, t("Benefícios flexíveis para o seu time"))
    return bytes(pdf.output())
