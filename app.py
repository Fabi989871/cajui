import copy
from pathlib import Path
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

import integracoes
import motor

PASTA = Path(__file__).parent
LOGO = '<svg class="ico" viewBox="0 0 32 32" width="30" height="30"><defs><linearGradient id="cj" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFC845"/><stop offset=".55" stop-color="#F26B3A"/><stop offset="1" stop-color="#E4432F"/></linearGradient></defs><path d="M15.2 4.2c.4-1.6 1.6-2.6 3.4-2.9-.2 1.7-1.3 2.9-3.4 2.9z" fill="#5FBF86"/><path d="M16 4.6c-3.3 0-5.4 2.3-5.9 5.1-.5 2.4-2.6 4.1-2.6 7.3 0 3.6 3.6 5.6 8.5 5.6s8.5-2 8.5-5.6c0-3.2-2.1-4.9-2.6-7.3-.5-2.8-2.6-5.1-5.9-5.1z" fill="url(#cj)"/><path d="M12.6 21.6c-2.4 1.1-3.1 3.9-1.6 5.8 1.6 2 5 2.3 7.4.9 1.7-1 2.1-2.7 1.1-3.4-.9-.6-2-.1-3-.5-1.2-.5-1.4-1.8-1.6-2.9" fill="#A07A55"/><ellipse cx="12.4" cy="12.5" rx="1.4" ry="2.6" transform="rotate(18 12.4 12.5)" fill="#fff" opacity=".35"/></svg>'

st.set_page_config(page_title="CajuÍ · Prospecção", page_icon=str(PASTA / "caju.png"), layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;700;800&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea {font-family:'Inter',sans-serif}
h1, h2, h3, h4, h5 {font-family:'Plus Jakarta Sans',sans-serif !important; letter-spacing:-.01em}
.stApp{background:#F7F4EF}
.block-container{padding-top:1.6rem;max-width:1240px;animation:subir .45s cubic-bezier(.2,.7,.2,1) both}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#174A36 0%,#14402F 55%,#103626 100%)}
[data-testid="stSidebar"] *{color:#E3EFE8}
[data-testid="stSidebar"] .stButton button{background:#FFC845;color:#3A2A00;border:0;box-shadow:0 6px 16px -8px rgba(0,0,0,.45)}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:6px 10px;border-radius:10px;transition:background .15s, padding .15s}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(255,255,255,.08);padding-left:14px}
.marca{display:flex;align-items:center;gap:10px;margin:4px 0 10px}
.marca .ico{flex:none;display:inline-block;animation:balanco 5s ease-in-out infinite;transform-origin:50% 90%}
.marca b{display:block;font:800 22px/1 'Plus Jakarta Sans',sans-serif;color:#fff}
.marca small{font-size:10.5px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#9FD0B3 !important}
.status{display:flex;align-items:center;gap:8px;font-size:12.5px;color:#9FBCAE !important}
.ponto{width:8px;height:8px;border-radius:50%;background:#5FBF86;animation:pulso 2.4s ease-out infinite}
.guia{background:#FFF5D6;border:1px solid #F3E2A8;border-radius:12px;padding:10px 14px;margin:0 0 14px}
.kpi{background:#fff;border:1px solid #E6E1D8;border-radius:16px;padding:14px 18px;box-shadow:0 1px 2px rgba(20,64,47,.05),0 10px 28px -16px rgba(20,64,47,.25);transition:transform .2s, box-shadow .2s}
.kpi:hover{transform:translateY(-2px);box-shadow:0 16px 32px -14px rgba(20,64,47,.32)}
.num{font:800 30px/1.1 'Plus Jakarta Sans',sans-serif}
[data-testid="stMetric"]{background:#fff;border:1px solid #E6E1D8;border-radius:16px;padding:12px 16px;box-shadow:0 10px 28px -16px rgba(20,64,47,.25)}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px}
.stButton button, .stDownloadButton button{border-radius:10px;transition:transform .1s, box-shadow .15s}
.stButton button:active, .stDownloadButton button:active{transform:scale(.97)}
button[kind="primary"]{box-shadow:0 6px 16px -8px rgba(228,67,47,.75)}
[data-testid="stExpander"], [data-testid="stDataFrame"]{border-radius:14px;box-shadow:0 10px 28px -18px rgba(20,64,47,.25)}
@keyframes subir{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes balanco{0%,100%{transform:rotate(0)}50%{transform:rotate(-7deg)}}
@keyframes pulso{0%{box-shadow:0 0 0 0 rgba(95,191,134,.55)}70%{box-shadow:0 0 0 7px rgba(95,191,134,0)}100%{box-shadow:0 0 0 0 rgba(95,191,134,0)}}
@media (prefers-reduced-motion:reduce){*{animation:none !important;transition:none !important}}
</style>""", unsafe_allow_html=True)

ss = st.session_state
ss.setdefault("pesos", copy.deepcopy(motor.PESOS_INICIAIS))
ss.setdefault("historico", [])
ss.setdefault("resultados", {})


def marcar_hora():
    ss.atualizado = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%H:%M")


def guardar(rotulo: str):
    marcar_hora()
    ss.historico.append((rotulo, copy.deepcopy(ss.leads), copy.deepcopy(ss.pesos)))
    ss.historico = ss.historico[-30:]


def desfazer():
    if ss.historico:
        rotulo, ss.leads, ss.pesos = ss.historico.pop()
        ss.aviso = f"Desfeito: {rotulo}"


def processar(abas, fonte):
    ss.abas, ss.fonte_lista = abas, fonte
    ss.pesos = copy.deepcopy(motor.PESOS_INICIAIS)
    ss.leads, ss.registro = motor.processar(abas, ss.pesos)
    for x in ss.leads:
        x.setdefault("fonte", "Fonte de dados" if "potencial" in x else "")
    ss.historico, ss.resultados = [], {}
    marcar_hora()
    ss.pop("aprendizado", None)
    ss.pagina = "Fila do dia"


def contar(status):
    return sum(x["status"] == status for x in ss.get("leads", []))


def guia(texto):
    st.markdown(f'<div class="guia">{texto}</div>', unsafe_allow_html=True)


# barra lateral
with st.sidebar:
    st.markdown(f'<div class="marca">{LOGO}<div><b>CajuÍ</b><small>prospecção</small></div></div>', unsafe_allow_html=True)
    tem = "leads" in ss
    opcoes = ["Importar lista"] + (["Fila do dia", "Pendências", "Salesforce", "Aprendizado"] if tem else [])
    ss.setdefault("pagina", "Importar lista")
    if ss.pagina not in opcoes:
        ss.pagina = "Importar lista"
    rotulos = {"Fila do dia": f"Fila do dia ({contar('Pronto')})",
               "Pendências": f"Pendências ({contar('Pendente') + contar('Dados insuficientes') + contar('Bloqueado')})",
               "Salesforce": f"Salesforce ({contar('Aprovado')})"}
    ss.pagina = st.radio("Menu", opcoes, index=opcoes.index(ss.pagina), format_func=lambda p: rotulos.get(p, p),
                         label_visibility="collapsed")
    st.divider()
    if st.button("↶ Desfazer última ação", disabled=not ss.historico, width="stretch"):
        desfazer(); st.rerun()
    if ss.historico:
        st.caption(f"Última ação: {ss.historico[-1][0]}")
    if integracoes.MODO_REAL_LIBERADO:
        st.markdown("**Integrações**")
        for nome, ligada in integracoes.status().items():
            st.caption(f"{'🟢 conectada' if ligada else '⚪ desconectada'} · {nome}")
    st.markdown(f'<div class="status"><span class="ponto"></span>{"Atualizado às " + ss.atualizado if ss.get("atualizado") else "Nenhuma lista carregada"}</div>', unsafe_allow_html=True)

if ss.get("aviso"):
    st.toast(ss.pop("aviso"))

st.title(ss.pagina)

# importar
if ss.pagina == "Importar lista":
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Lista da semana")
        st.write("206 empresas, do jeito que o time recebe.")
        if st.button("Carregar lista da semana", type="primary"):
            processar(motor.carregar(PASTA / "Base_Prospeccao.xlsx"), "da semana"); st.rerun()
    with c2:
        st.subheader("Outra planilha (.xlsx)")
        arq = st.file_uploader("Abas Lista_Prospeccao, Base_Mercado e Clientes_Atuais", type=["xlsx"])
        if arq is not None and ss.get("arquivo") != arq.name:
            try:
                ss.arquivo = arq.name
                processar(motor.carregar(arq), f"“{arq.name}”"); st.rerun()
            except Exception as e:
                st.error(f"Não consegui ler o arquivo: {e}")
    if "leads" in ss:
        st.subheader(f"Resultado da limpeza · lista {ss.fonte_lista}")
        cols = st.columns(4)
        for col, (rot, n) in zip(cols, [("Prontas", contar("Pronto")), ("Pendentes", contar("Pendente")),
                                        ("Dados insuficientes", contar("Dados insuficientes")), ("Bloqueadas", contar("Bloqueado"))]):
            col.markdown(f'<div class="kpi"><div class="num">{n}</div>{rot}</div>', unsafe_allow_html=True)
        with st.expander("Registro linha a linha"):
            st.dataframe(ss.registro, hide_index=True, width="stretch")


# detalhe do lead
def detalhe(x, contexto):
    st.subheader(x["empresa"])
    st.caption(f"{x['id']} · CNPJ {x.get('cnpj') or 'ausente'} · {x['cidade']}/{x['uf']} · dados: {x.get('fonte') or '—'}")
    if "potencial" not in x:
        return False
    a, b = st.columns(2)
    a.metric("Potencial para a Caju", x["potencial"], f"faixa {x['faixa']}", delta_color="off")
    b.metric("Prontidão do dado", x["prontidao"])
    if x["pendencias"]: st.warning("Pendente: " + "; ".join(x["pendencias"]))
    if x["alertas"]: st.caption("Alertas: " + " · ".join(x["alertas"]))
    return True


def form_correcao(x, chave):
    with st.form(f"form-{chave}-{x['id']}"):
        c1, c2 = st.columns(2)
        cnpj = c1.text_input("CNPJ", x.get("cnpj") or "")
        setor = c2.selectbox("Setor", list(motor.SETOR), index=list(motor.SETOR).index(x["setor"]) if x.get("setor") in motor.SETOR else 4)
        nome = c1.text_input("Nome do decisor", x.get("decisor") or "")
        cargos = list(motor.PESOS_INICIAIS["cargo"])
        cargo = c2.selectbox("Cargo", cargos, index=cargos.index(x["cargo"]) if x.get("cargo") in cargos else 0)
        email = c1.text_input("E-mail", x.get("email") or "")
        tel = c2.text_input("Telefone", x.get("telefone") or "")
        func = c1.number_input("Funcionários", 1, 100000, int(x.get("funcionarios") or 10))
        conf = st.checkbox("Conferi agora: o dado está atualizado", value=False)
        if st.form_submit_button("Salvar correção", type="primary"):
            guardar(f"Dados corrigidos: {x['empresa']}")
            if len(motor.so_digitos(cnpj)) != 14:
                x.update(cnpj=cnpj, status="Dados insuficientes", motivo="CNPJ inválido"); st.rerun()
            x.setdefault("atualizado_em", date(2020, 1, 1)); x.setdefault("origem", "Lista comprada")
            campos = dict(cnpj=cnpj, setor=setor, decisor=nome, cargo=cargo, email=email, telefone=tel, funcionarios=int(func))
            if conf: campos["atualizado_em"] = motor.DATA_REFERENCIA
            motor.aplicar(x, campos, ss.pesos, "Correção do SDR")
            x["confirmar_ia"] = False
            motor.avaliar(x, ss.pesos)
            ss.aviso = f"{x['empresa']}: {x['status']}"
            st.rerun()


def bloco_ia(x):
    real = integracoes.status()["Fonte de dados"]
    if st.button("✦ Buscar na fonte de dados" if real else "✦ Buscar com IA", key=f"ia-{x['id']}"):
        if real:
            try:
                d = integracoes.FonteDadosAPI().buscar(x.get("cnpj", ""))
            except Exception as e:
                st.error(f"A fonte de dados falhou: {e}"); d = None
            ss.proposta = (x["id"], {} if not d else dict(setor=d["setor"], funcionarios=d["n_funcionarios"], porte=d["porte"],
                           decisor=d["decisor_nome"], cargo=d["decisor_cargo"], email=d["email"], telefone=d["telefone"],
                           linkedin=d["linkedin"], atualizado_em=pd.Timestamp(d["atualizado_em"]).date() if d.get("atualizado_em") else motor.DATA_REFERENCIA))
        else:
            ss.proposta = (x["id"], motor.buscar_com_ia(x))
    if ss.get("proposta") and ss.proposta[0] == x["id"]:
        prop = ss.proposta[1]
        if not prop:
            st.info("A busca não achou nada novo. Corrija à mão.")
        else:
            st.markdown("**O que a busca com IA encontrou** · `Fonte de teste` (nada foi gravado ainda)")
            st.dataframe(pd.DataFrame([{"Campo": k, "Antes": str(x.get(k) or "—"), "Encontrado": str(v)} for k, v in prop.items()]),
                         hide_index=True, width="stretch")
            c1, c2 = st.columns(2)
            if c1.button("Aceitar e conferir", type="primary", key=f"ok-{x['id']}"):
                guardar(f"Dados da IA aplicados: {x['empresa']}")
                x.setdefault("origem", "Lista comprada")
                motor.aplicar(x, prop, ss.pesos, "Fonte de teste (IA)")
                ss.proposta = None; st.rerun()
            if c2.button("Descartar", key=f"no-{x['id']}"):
                ss.proposta = None; st.rerun()


# fila do dia
if ss.pagina == "Fila do dia":
    guia("Comece pelo topo. Leia o porquê, confira mensagens e Raio-X e aprove. Errou? Use <b>Desfazer</b> na barra lateral.")
    filtro = st.segmented_control("Mostrar", ["Pronto", "Aprovado", "Descartado"], default="Pronto")
    lista = sorted([x for x in ss.leads if x["status"] == (filtro or "Pronto")], key=lambda x: -x.get("potencial", -1))
    if filtro == "Pronto" and lista and st.button("Aprovar os 10 primeiros"):
        guardar("10 leads aprovados")
        for x in lista[:10]: x["status"] = "Aprovado"
        st.rerun()
    if not lista:
        st.info("Nada aqui.")
    else:
        esq, dir_ = st.columns([1, 1.7])
        with esq:
            sel = st.dataframe(pd.DataFrame([{"Empresa": x["empresa"], "Potencial": x.get("potencial"), "Dado": x.get("prontidao"),
                                              "Faixa": x.get("faixa", "—")} for x in lista]),
                               hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", height=560)
            x = lista[sel.selection.rows[0] if sel.selection.rows else 0]
        with dir_:
            if detalhe(x, "fila"):
                t1, t2, t3, t4, t5 = st.tabs(["Por que esse lead", "Mensagens", "Raio-X", "Cadência", "Corrigir dados"])
                with t1:
                    st.write(f"**Decisor:** {x['decisor']} · {x['cargo']}  \n**Empresa:** {x['setor']} · {x['funcionarios']} pessoas  \n**E-mail:** {x['email'] or '—'}  \n**Telefone:** {x['telefone'] or '—'}")
                    c1, c2 = st.columns(2)
                    c1.dataframe(pd.DataFrame(x["potencial_partes"], columns=["Potencial", "Pontos"]), hide_index=True, width="stretch")
                    c2.dataframe(pd.DataFrame(x["prontidao_partes"], columns=["Prontidão do dado", "Pontos"]), hide_index=True, width="stretch")
                with t2:
                    if integracoes.status()["IA para mensagens"] and x.get("site"):
                        if st.button("✦ Gerar frase única com IA (lendo o site da empresa)", key=f"fr-{x['id']}"):
                            try:
                                ia = integracoes.RedatorIA()
                                frase = ia.frase_unica(x, ia.texto_do_site(x["site"]))
                            except Exception as e:
                                frase = None; st.error(f"A IA falhou: {e}")
                            if frase:
                                m1 = x["mensagens"]["email1"]
                                partes = m1["corpo"].split("\n\n", 1)
                                m1["corpo"] = partes[0] + "\n\n" + frase + ("\n\n" + partes[1] if len(partes) > 1 else "")
                                st.session_state.pop(f"{x['id']}-email1", None)
                                st.rerun()
                            else:
                                st.warning("A frase gerada não passou nas regras de segurança e foi descartada.")
                    for k in dict.fromkeys(p["chave"] for p in x["cadencia"]):
                        m = x["mensagens"][k]
                        m["corpo"] = st.text_area(f"{m['canal']} · {m['assunto']}", m["corpo"], height=200, key=f"{x['id']}-{k}")
                with t3:
                    dor, ganho = motor.SETOR.get(x["setor"], ("", ""))
                    st.markdown(f"##### Raio-X de benefícios · {motor.nome_curto(x['empresa'])}")
                    st.write(f"**O que o setor costuma enfrentar:** {dor}.")
                    h = st.slider("Quantas horas por mês o RH e o DP gastam hoje com benefícios?", 2, 200, 20, key=f"rx-{x['id']}")
                    st.success(f"A Caju divulga até 30% menos esforço operacional para RH e DP: até **{round(h * 0.3)} h/mês** de volta.")
                    st.write(f"**Como a Caju resolve:** com a Caju, {ganho}. Até 8 categorias no mesmo cartão Caju Visa.")
                    nome_pdf = "Raio-X_" + "".join(c if c.isalnum() else "_" for c in motor.nome_curto(x["empresa"])) + ".pdf"
                    st.download_button("⬇ Baixar Raio-X em PDF", motor.raiox_pdf(x, h), file_name=nome_pdf, mime="application/pdf",
                                       type="primary", key=f"rxpdf-{x['id']}")
                with t4:
                    st.dataframe(pd.DataFrame([{"Dia": p["dia"], "Data": p["data"].strftime("%d/%m"), "Canal": x["mensagens"][p["chave"]]["canal"],
                                                "Tipo": "Automático" if p["chave"].startswith("email") else "Tarefa para o SDR"} for p in x["cadencia"]]),
                                 hide_index=True, width="stretch")
                with t5:
                    form_correcao(x, "fila")
                if x["status"] == "Aprovado":
                    r = st.selectbox("Resultado da abordagem", ["—", "Respondeu", "Reunião marcada", "Sem resposta", "Decisor errado"], key=f"res-{x['id']}",
                                     help="Enquanto o Salesforce não estiver conectado, registre o resultado aqui.")
                    if r != "—": ss.resultados[x["id"]] = r
                    if st.button("Desfazer aprovação"):
                        guardar(f"Voltou para a fila: {x['empresa']}"); x["status"] = "Pronto"; st.rerun()
                elif x["status"] == "Pronto":
                    c1, c2 = st.columns(2)
                    if c1.button("Aprovar", type="primary", width="stretch"):
                        guardar(f"Aprovado: {x['empresa']}"); x["status"] = "Aprovado"; st.rerun()
                    if c2.button("Pular por agora", width="stretch"):
                        guardar(f"Pulado: {x['empresa']}"); x["status"] = "Descartado"; st.rerun()
                elif st.button("Voltar para a fila"):
                    guardar(f"Voltou para a fila: {x['empresa']}"); x["status"] = "Pronto"; motor.avaliar(x, ss.pesos); st.rerun()

# pendências
elif ss.pagina == "Pendências":
    filtro = st.segmented_control("Mostrar", ["Pendente", "Dados insuficientes", "Bloqueado"], default="Pendente") or "Pendente"
    guia({"Pendente": "Leads com algo para conferir. Corrija ou busque com IA: quando resolve, o lead vai sozinho para a Fila do dia.",
          "Dados insuficientes": "Sem CNPJ ou fora da fonte. Busque com IA ou preencha à mão.",
          "Bloqueado": "Bloqueados para proteger o cliente e o CRM. Se o bloqueio estiver errado, libere com um motivo."}[filtro])
    lista = sorted([x for x in ss.leads if x["status"] == filtro], key=lambda x: -x.get("potencial", -1))
    if not lista:
        st.success("Tudo resolvido por aqui.")
    else:
        esq, dir_ = st.columns([1, 1.7])
        with esq:
            sel = st.dataframe(pd.DataFrame([{"Empresa": x["empresa"], "Motivo": x.get("motivo", "")} for x in lista]),
                               hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", height=560)
            x = lista[sel.selection.rows[0] if sel.selection.rows else 0]
        with dir_:
            detalhe(x, "pend")
            if filtro == "Bloqueado":
                st.info(f"**Por que está bloqueado:** {x['motivo']}. " + ("Prospectar quem já é cliente passa uma imagem ruim." if "cliente" in x["motivo"] else "Abordar duas vezes a mesma empresa duplica contato e registro no CRM."))
                ops = (["Encaminhar para o time de clientes (venda de outro produto)", "Não é cliente: o cadastro está errado"]
                       if "cliente" in x["motivo"] else ["Não é duplicada: são empresas diferentes (CNPJ errado)"])
                motivo = st.radio("Discorda? Libere com um motivo", ops, index=None)
                if st.button("Liberar", type="primary", disabled=motivo is None):
                    guardar(f"Liberado: {x['empresa']}")
                    if motivo.startswith("Encaminhar"):
                        x.update(status="Descartado", motivo="Encaminhado ao time de clientes")
                    elif motivo.startswith("Não é duplicada"):
                        x.update(cnpj="", status="Dados insuficientes", motivo="CNPJ a corrigir")
                    else:
                        motor.enriquecer_pela_fonte(x, ss.abas, ss.pesos)
                    st.rerun()
            elif x.get("motivo") == "Pode ser filial de cliente":
                st.info("Tem o mesmo nome de um cliente, com outro CNPJ. Pergunte ao time de clientes.")
                c1, c2 = st.columns(2)
                if c1.button("Não é cliente: seguir", type="primary"):
                    guardar(f"Confirmado que não é cliente: {x['empresa']}"); motor.enriquecer_pela_fonte(x, ss.abas, ss.pesos); st.rerun()
                if c2.button("É cliente: bloquear"):
                    guardar(f"Bloqueado como cliente: {x['empresa']}"); x.update(status="Bloqueado", motivo="Já é cliente (confirmado pelo SDR)"); st.rerun()
            else:
                bloco_ia(x)
                if x.get("confirmar_ia") and x.get("pendencias") == ["Confirmar dado encontrado pela IA"]:
                    if st.button("Conferi, está certo"):
                        guardar(f"Dado confirmado: {x['empresa']}"); x["confirmar_ia"] = False
                        x["atualizado_em"] = motor.DATA_REFERENCIA; motor.avaliar(x, ss.pesos); st.rerun()
                with st.expander("Corrigir à mão", expanded=filtro == "Dados insuficientes"):
                    form_correcao(x, "pend")
                if st.button("Descartar"):
                    guardar(f"Descartado: {x['empresa']}"); x["status"] = "Descartado"; st.rerun()

# salesforce
elif ss.pagina == "Salesforce":
    st.markdown('<div class="kpi" style="display:flex;gap:10px;align-items:center;margin-bottom:14px"><span class="ponto" style="background:#FFC845"></span><div><b>Salesforce · ambiente de teste</b><br><span style="color:#5F6B64;font-size:13px">Org não conectada: os envios ficam registrados aqui e nos arquivos CSV. Chave de deduplicação: CNPJ__c.</span></div></div>', unsafe_allow_html=True)
    ap = [x for x in ss.leads if x["status"] == "Aprovado"]
    if not ap:
        st.info("Aprove leads na Fila do dia.")
    else:
        existe = sum(x["ja_existe_no_crm"] for x in ap)
        c = st.columns(3)
        c[0].metric("Aprovados", len(ap)); c[1].metric("Seriam criados", len(ap) - existe); c[2].metric("Seriam atualizados", existe)
        ex = next((x for x in ap if not x["acento"] and not x["email_generico"]), ap[0])
        a, b = st.columns(2)
        with a:
            st.markdown("##### Mapa de campos")
            st.dataframe(pd.DataFrame([{"Na Fila": r, "No Salesforce": sf, "Exemplo": str(f(ex))} for r, sf, f in motor.MAPA_SALESFORCE]),
                         hide_index=True, width="stretch", height=430)
        with b:
            st.markdown("##### Chamada de API (1 lead)")
            st.code(motor.payload_upsert(ex), language="http")
        if integracoes.status()["Salesforce"]:
            if st.button(f"Enviar {len(ap)} leads ao Salesforce", type="primary"):
                try:
                    st.dataframe(pd.DataFrame(integracoes.Salesforce().upsert_lote([motor.registro_salesforce(x) for x in ap])),
                                 hide_index=True, width="stretch")
                except Exception as e:
                    st.error(f"O Salesforce recusou: {e}")
        if st.button("Enviar ao Salesforce (teste)"):
            st.dataframe(pd.DataFrame([{"Resultado": "Atualizado" if x["ja_existe_no_crm"] else "Criado", "Empresa": x["empresa"],
                                        "Passos de cadência": len(x["cadencia"])} for x in ap]), hide_index=True, width="stretch")
        d1, d2 = st.columns(2)
        d1.download_button("Baixar CSV de leads", motor.csv_leads(ap), "leads_salesforce.csv", "text/csv", width="stretch")
        d2.download_button("Baixar CSV da cadência", motor.csv_cadencia(ap), "cadencia.csv", "text/csv", width="stretch")

# aprendizado
elif ss.pagina == "Aprendizado":
    guia("Toda semana, os resultados registrados no Salesforce mostram o que vira reunião, e a nota se ajusta. Cada rodada anda só metade do caminho.")
    n_marcados = sum(1 for v in ss.resultados.values() if v and v != "—")
    c1, c2, c3 = st.columns(3)
    modo = None
    if c1.button(f"Recalibrar com resultados marcados ({n_marcados})", type="primary", width="stretch", disabled=not n_marcados,
                 help="Usa só os resultados registrados nos leads aprovados."):
        modo = "real"
    if c2.button("Rodar com histórico de teste", width="stretch", help="Gera 1.600 abordagens de exemplo para mostrar o ajuste."):
        modo = "teste"
    st.caption("Resultados marcados usam só o que o time registrou. O histórico de teste gera 1.600 abordagens de exemplo para mostrar o ajuste.")
    if modo:
        guardar("Recalibração com histórico de teste" if modo == "teste" else f"Recalibração com {n_marcados} resultados marcados")
        enr = [x for x in ss.leads if "potencial" in x]
        antes = {x["id"]: i for i, x in enumerate(sorted(enr, key=lambda x: -x["potencial"]))}
        resultados = dict(ss.resultados)
        if integracoes.status()["Salesforce"]:
            try:
                por_cnpj = {motor.so_digitos(x.get("cnpj")): x["id"] for x in enr}
                for r in integracoes.Salesforce().resultados():
                    if motor.so_digitos(r["cnpj"]) in por_cnpj:
                        resultados[por_cnpj[motor.so_digitos(r["cnpj"])]] = r["resultado"]
            except Exception as e:
                st.error(f"Não consegui ler os resultados do Salesforce: {e}")
        novos, tabela, idade, n, reun = motor.aprender(ss.leads, ss.pesos, resultados, historico_teste=(modo == "teste"))
        ss.pesos = novos
        for x in enr: motor.recalcular(x, novos)
        depois = {x["id"]: i for i, x in enumerate(sorted(enr, key=lambda x: -x["potencial"]))}
        sobe = max(antes, key=lambda k: antes[k] - depois[k])
        ss.aprendizado = (tabela, idade, n, reun, next(x["empresa"] for x in enr if x["id"] == sobe), antes[sobe] - depois[sobe], modo)
    if c3.button("Voltar aos pesos iniciais", width="stretch"):
        guardar("Pesos iniciais restaurados")
        ss.pesos = copy.deepcopy(motor.PESOS_INICIAIS)
        for x in ss.leads:
            if "potencial" in x: motor.recalcular(x, ss.pesos)
        ss.pop("aprendizado", None)
    if "aprendizado" in ss:
        tabela, idade, n, reun, emp, pos, modo = ss.aprendizado
        origem = "do histórico de teste" if modo == "teste" else "com resultados marcados"
        st.success(f"Em {n} {'abordagem' if n == 1 else 'abordagens'} {origem} ({reun} {'reunião' if reun == 1 else 'reuniões'}), os pesos foram ajustados. {emp} subiu {pos} {'posição' if pos == 1 else 'posições'}.")
        st.dataframe(tabela, hide_index=True, width="stretch")
        st.markdown("##### % de “decisor errado” pela idade do dado")
        st.bar_chart(idade.set_index("Idade do dado"), color="#E4432F")
