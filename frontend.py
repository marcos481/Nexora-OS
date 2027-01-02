import os
import urllib.parse
import requests
import streamlit as st

API_URL = os.getenv("NEXORA_OS_API_URL", "https://nexora-os-api.vercel.app").rstrip("/")

st.markdown('<meta name="google" content="notranslate"><style>html, body { translate: no; }</style>', unsafe_allow_html=True)
st.set_page_config(page_title="NEXORA OS | Gestão de Ordens de Serviço", page_icon="🛠️", layout="wide")

if "token" not in st.session_state:
    st.session_state.token = None
if "usuario" not in st.session_state:
    st.session_state.usuario = None

def headers_auth():
    return {"Authorization": f"Bearer {st.session_state.token}"}

if not st.session_state.token:
    st.title("🛠️ NEXORA OS")
    st.caption("Sistema Inteligente de Ordens de Serviço, Estoque de Peças e Garantia")
    aba_login, aba_cadastro = st.tabs(["🔐 Entrar na Oficina", "🚀 Criar Conta Grátis (7 Dias)"])

    with aba_login:
        with st.form("form_login_os"):
            email = st.text_input("E-mail")
            senha = st.text_input("Senha", type="password")
            if st.form_submit_button("Entrar no NEXORA OS", type="primary"):
                try:
                    r = requests.post(f"{API_URL}/login", json={"email": email, "senha": senha}, timeout=10)
                    if r.status_code == 200:
                        data = r.json()
                        st.session_state.token = data["access_token"]
                        st.session_state.usuario = data["usuario"]
                        st.rerun()
                    else:
                        st.error(r.json().get("detail", "Falha no login."))
                except Exception as e:
                    st.error(f"API offline ({API_URL}): {e}")

    with aba_cadastro:
        with st.form("form_cad_os"):
            emp = st.text_input("Nome da Oficina / Assistência")
            nome = st.text_input("Seu Nome")
            whats = st.text_input("WhatsApp da Oficina", placeholder="13999999999")
            email_c = st.text_input("E-mail de Acesso")
            senha_c = st.text_input("Crie uma Senha (mínimo 6 caracteres)", type="password")
            if st.form_submit_button("Criar Minha Oficina Grátis", type="primary"):
                try:
                    r = requests.post(
                        f"{API_URL}/cadastro/empresa",
                        json={"empresa": emp, "nome": nome, "telefone_whatsapp": whats, "email": email_c, "senha": senha_c},
                        timeout=10,
                    )
                    if r.status_code == 200:
                        st.success(r.json().get("mensagem", "Conta criada! Faça login na aba ao lado."))
                    else:
                        st.error(r.json().get("detail", "Erro ao cadastrar."))
                except Exception as e:
                    st.error(f"Erro ao conectar com a API: {e}")
    st.stop()

usuario = st.session_state.usuario
with st.sidebar:
    st.title("🛠️ NEXORA OS")
    st.write(f"**{usuario.get('empresa_nome', 'Oficina')}**")
    st.caption(f"Operador: {usuario.get('nome', '')}")
    menu = st.radio(
        "Menu",
        ["📊 Painel Geral", "➕ Nova Ordem de Serviço", "📋 Gerenciar OS & PDF", "👥 Clientes", "🔩 Estoque de Peças", "💰 Caixa & Financeiro", "💳 Assinatura & Planos",
            "🛡️ Solicitações LGPD"],
    )
    st.divider()
    st.sidebar.link_button("🌐 Abrir Página Comercial NEXORA OS", "https://nexora-os-site.vercel.app", use_container_width=True)
    
    st.sidebar.markdown("---")
    with st.sidebar.expander("📲 Relatório Diário no Telegram"):
        st.caption("Receba todo dia às 20h o resumo de OS, faturamento e estoque baixo.")
        if st.button("Carregar Chat ID atual", key="btn_load_tg_os"):
            r_tg = requests.get(f"{API_URL}/empresa/telegram", headers=headers_auth(), timeout=10)
            if r_tg and r_tg.status_code == 200:
                st.session_state["tg_chat_os"] = r_tg.json().get("telegram_chat_id") or ""
        novo_chat_os = st.text_input("Seu Chat ID do Telegram", value=st.session_state.get("tg_chat_os", ""), placeholder="Ex: 8258022668", key="inp_tg_os")
        if st.button("Salvar Telegram", key="btn_save_tg_os", use_container_width=True):
            r_sv = requests.post(f"{API_URL}/empresa/telegram", json={"telegram_chat_id": novo_chat_os}, headers=headers_auth(), timeout=15)
            if r_sv and r_sv.status_code == 200:
                st.success("Telegram salvo!")
            else:
                st.error("Erro ao salvar Chat ID.")

    st.sidebar.markdown("[📜 Termos de Uso, Garantia e LGPD](https://nexora-os-site.vercel.app/termos.html)")
    if st.button("Sair"):
        st.session_state.token = None
        st.session_state.usuario = None
        st.rerun()

if menu == "📊 Painel Geral":
    st.title("📊 Painel Operacional")
    try:
        ordens = requests.get(f"{API_URL}/ordens-servico", headers=headers_auth(), timeout=10).json()
        pecas = requests.get(f"{API_URL}/pecas", headers=headers_auth(), timeout=10).json()
        abertas = [o for o in ordens if o["status"] in ("aberta", "em_analise", "aguardando_aprovacao", "em_execucao")]
        prontas = [o for o in ordens if o["status"] == "pronta"]
        fat_total = sum(o["valor_total"] for o in ordens if o["status"] in ("pronta", "entregue"))
        pecas_baixas = [p for p in pecas if p["estoque_baixo"]]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("OS em Andamento", len(abertas))
        c2.metric("OS Prontas p/ Retirada", len(prontas))
        c3.metric("Faturamento (Prontas/Entregues)", f"R$ {fat_total:,.2f}")
        c4.metric("Peças Estoque Baixo", len(pecas_baixas))

        st.divider()
        if pecas_baixas:
            st.warning(f"⚠️ Atenção: {len(pecas_baixas)} peça(s) atingiram o estoque mínimo!")
        st.subheader("Últimas Ordens de Serviço")
        if ordens:
            st.dataframe(
                [
                    {
                        "OS": f"#{o['numero_os']:04d}",
                        "Cliente": o["cliente_nome"],
                        "Equipamento": f"{o['equipamento']} {o['marca_modelo']}".strip(),
                        "Status": o["status"].upper(),
                        "Total (R$)": f"{o['valor_total']:.2f}",
                        "Entrada": o["data_entrada"],
                    }
                    for o in ordens[:15]
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Nenhuma Ordem de Serviço registrada ainda. Clique em '➕ Nova Ordem de Serviço' no menu.")
    except Exception as e:
        st.error(f"Erro ao carregar painel: {e}")

elif menu == "➕ Nova Ordem de Serviço":
    st.title("➕ Abrir Nova Ordem de Serviço")
    clientes = requests.get(f"{API_URL}/clientes", headers=headers_auth(), timeout=10).json()
    pecas = requests.get(f"{API_URL}/pecas", headers=headers_auth(), timeout=10).json()

    if not clientes:
        st.warning("Cadastre pelo menos um cliente na aba '👥 Clientes' antes de abrir uma OS.")
    else:
        mapa_cli = {f"{c['nome']} ({c['telefone']})": c["id"] for c in clientes}
        with st.form("form_nova_os"):
            cli_sel = st.selectbox("Cliente *", list(mapa_cli.keys()))
            col1, col2, col3 = st.columns(3)
            equip = col1.text_input("Equipamento / Veículo *", placeholder="Ex: iPhone 13, Notebook Dell, Gol 1.0")
            modelo = col2.text_input("Marca / Modelo", placeholder="Ex: Apple A2633, Inspiron 15")
            serie = col3.text_input("Série / IMEI / Placa", placeholder="Opcional")
            acess = st.text_input("Acessórios deixados", placeholder="Ex: Carregador, capa, chave reserva")
            defeito = st.text_area("Defeito relatado pelo cliente *")
            laudo = st.text_area("Diagnóstico / Laudo técnico inicial (opcional)")

            st.subheader("Peças Utilizadas (Opcional)")
            itens_envio = []
            if pecas:
                mapa_pecas = {"Nenhuma peça": None}
                for p in pecas:
                    mapa_pecas[f"{p['nome']} (Estoque: {p['quantidade']} | R$ {p['preco_venda']:.2f})"] = p
                p_sel = st.selectbox("Selecionar peça do estoque", list(mapa_pecas.keys()))
                qtd_p = st.number_input("Quantidade da peça", min_value=1, value=1, step=1)
                if mapa_pecas[p_sel] is not None:
                    p_obj = mapa_pecas[p_sel]
                    itens_envio.append({
                        "peca_id": p_obj["id"],
                        "descricao": p_obj["nome"],
                        "quantidade": int(qtd_p),
                        "valor_unitario": float(p_obj["preco_venda"]),
                    })

            c_v1, c_v2, c_v3 = st.columns(3)
            mao_obra = c_v1.number_input("Mão de Obra (R$)", min_value=0.0, value=0.0, step=10.0)
            desconto = c_v2.number_input("Desconto (R$)", min_value=0.0, value=0.0, step=5.0)
            garantia = c_v3.number_input("Garantia (dias)", min_value=0, value=90, step=15)

            if st.form_submit_button("✅ Emitir Ordem de Serviço", type="primary"):
                payload = {
                    "cliente_id": mapa_cli[cli_sel],
                    "equipamento": equip,
                    "marca_modelo": modelo,
                    "numero_serie_imei": serie,
                    "acessorios_deixados": acess,
                    "defeito_relatado": defeito,
                    "laudo_tecnico": laudo,
                    "valor_mao_obra": mao_obra,
                    "desconto": desconto,
                    "garantia_dias": int(garantia),
                    "itens": itens_envio,
                }
                r = requests.post(f"{API_URL}/ordens-servico", json=payload, headers=headers_auth(), timeout=10)
                if r.status_code == 200:
                    res = r.json()
                    st.success(f"OS #{res['numero_os']:04d} emitida com sucesso! Valor total: R$ {res['valor_total']:.2f}")
                else:
                    st.error(r.json().get("detail", "Erro ao emitir OS."))

elif menu == "📋 Gerenciar OS & PDF":
    st.title("📋 Gerenciar & Editar Ordens de Serviço")
    ordens = requests.get(f"{API_URL}/ordens-servico", headers=headers_auth(), timeout=10).json()
    pecas_disp = requests.get(f"{API_URL}/pecas", headers=headers_auth(), timeout=10).json()
    if not ordens:
        st.info("Nenhuma OS cadastrada ainda.")
    else:
        for o in ordens:
            with st.expander(f"OS #{o['numero_os']:04d} — {o['cliente_nome']} | {o['equipamento']} ({o['status'].upper()}) — R$ {o['valor_total']:.2f}"):
                st.markdown("#### ✏️ Editar Dados, Valores e Status da OS")
                e1, e2, e3 = st.columns(3)
                ed_equip = e1.text_input("Equipamento / Veículo", value=o["equipamento"], key=f"eq_{o['id']}")
                ed_mod = e2.text_input("Marca / Modelo", value=o["marca_modelo"], key=f"md_{o['id']}")
                ed_ser = e3.text_input("Série / IMEI / Placa", value=o["numero_serie_imei"], key=f"sr_{o['id']}")
                ed_acess = st.text_input("Acessórios deixados", value=o["acessorios_deixados"], key=f"ac_{o['id']}")
                ed_def = st.text_area("Defeito Relatado", value=o["defeito_relatado"], key=f"df_{o['id']}")
                ed_laudo = st.text_area("Laudo Técnico", value=o["laudo_tecnico"], key=f"ld_{o['id']}")

                v1, v2, v3, v4 = st.columns(4)
                status_opts = ["aberta", "em_analise", "aguardando_aprovacao", "em_execucao", "pronta", "entregue", "cancelada"]
                idx_st = status_opts.index(o["status"]) if o["status"] in status_opts else 0
                novo_st = v1.selectbox("Status", status_opts, index=idx_st, key=f"st_{o['id']}")
                nova_mo = v2.number_input("Mão de Obra (R$)", min_value=0.0, value=float(o["valor_mao_obra"]), step=10.0, key=f"mo_{o['id']}")
                novo_desc = v3.number_input("Desconto (R$)", min_value=0.0, value=float(o["desconto"]), step=5.0, key=f"dc_{o['id']}")
                nova_gar = v4.number_input("Garantia (dias)", min_value=0, value=int(o["garantia_dias"]), step=15, key=f"gr_{o['id']}")

                st.caption(f"Peças lançadas nesta OS: R$ {o['valor_pecas']:.2f} | Total atual: R$ {o['valor_total']:.2f}")

                if pecas_disp:
                    st.markdown("#### 🔩 Incluir Peça do Estoque nesta OS")
                    cp1, cp2, cp3 = st.columns([3, 1, 1])
                    mapa_p_os = {f"{p['nome']} (Est: {p['quantidade']} | R$ {p['preco_venda']:.2f})": p for p in pecas_disp}
                    sel_p_os = cp1.selectbox("Peça", list(mapa_p_os.keys()), key=f"psel_{o['id']}")
                    qtd_p_os = cp2.number_input("Qtd", min_value=1, value=1, step=1, key=f"pqtd_{o['id']}")
                    if cp3.button("➕ Incluir Peça", key=f"padd_{o['id']}"):
                        p_escolhida = mapa_p_os[sel_p_os]
                        r_it = requests.post(
                            f"{API_URL}/ordens-servico/{o['id']}/itens",
                            json={"peca_id": p_escolhida["id"], "descricao": p_escolhida["nome"], "quantidade": int(qtd_p_os), "valor_unitario": float(p_escolhida["preco_venda"])},
                            headers=headers_auth(),
                            timeout=10,
                        )
                        if r_it.status_code == 200:
                            st.success(r_it.json().get("mensagem"))
                            st.rerun()
                        else:
                            st.error(r_it.json().get("detail", "Erro ao incluir peça."))

                b1, b2, b3 = st.columns(3)
                if b1.button("💾 Salvar Edição da OS", type="primary", key=f"sv_{o['id']}"):
                    r_up = requests.put(
                        f"{API_URL}/ordens-servico/{o['id']}/editar",
                        json={
                            "equipamento": ed_equip,
                            "marca_modelo": ed_mod,
                            "numero_serie_imei": ed_ser,
                            "acessorios_deixados": ed_acess,
                            "defeito_relatado": ed_def,
                            "laudo_tecnico": ed_laudo,
                            "status": novo_st,
                            "valor_mao_obra": nova_mo,
                            "desconto": novo_desc,
                            "garantia_dias": int(nova_gar),
                        },
                        headers=headers_auth(),
                        timeout=10,
                    )
                    if r_up.status_code == 200:
                        st.success(r_up.json().get("mensagem"))
                        st.rerun()

                pdf_resp = requests.get(f"{API_URL}/ordens-servico/{o['id']}/pdf", headers=headers_auth(), timeout=10)
                if pdf_resp.status_code == 200:
                    b2.download_button("📄 Baixar PDF da OS", data=pdf_resp.content, file_name=f"OS_{o['numero_os']:04d}.pdf", mime="application/pdf", key=f"pdf_{o['id']}")

                tel_limpo = "".join(ch for ch in o["cliente_telefone"] if ch.isdigit())
                if tel_limpo:
                    if not tel_limpo.startswith("55"):
                        tel_limpo = "55" + tel_limpo
                    txt_whats = urllib.parse.quote(f"Olá {o['cliente_nome']}! Atualização da sua OS #{o['numero_os']:04d} ({ed_equip}): status *{novo_st.upper()}*. Total: R$ {o['valor_total']:.2f}.")
                    b3.link_button("📲 Avisar no WhatsApp", f"https://wa.me{tel_limpo}?text={txt_whats}")

elif menu == "👥 Clientes":
    st.title("👥 Clientes da Oficina")
    with st.form("form_cli"):
        c1, c2 = st.columns(2)
        nome_c = c1.text_input("Nome do Cliente *")
        tel_c = c2.text_input("Telefone / WhatsApp *", placeholder="13999999999")
        doc_c = st.text_input("CPF / CNPJ (opcional)")
        obs_c = st.text_input("Observações (opcional)")
        if st.form_submit_button("Cadastrar Cliente", type="primary"):
            r = requests.post(f"{API_URL}/clientes", json={"nome": nome_c, "telefone": tel_c, "documento": doc_c, "observacoes": obs_c}, headers=headers_auth(), timeout=10)
            if r.status_code == 200:
                st.success("Cliente cadastrado com sucesso!")
                st.rerun()
            else:
                st.error(r.json().get("detail", "Erro ao cadastrar cliente."))

    lista_c = requests.get(f"{API_URL}/clientes", headers=headers_auth(), timeout=10).json()
    if lista_c:
        st.dataframe(lista_c, width="stretch", hide_index=True)

elif menu == "🔩 Estoque de Peças":
    st.title("🔩 Estoque de Peças & Componentes")
    with st.form("form_peca"):
        c1, c2, c3 = st.columns(3)
        nome_p = c1.text_input("Nome da Peça *", placeholder="Ex: Tela iPhone 13 OLED, Filtro de Óleo")
        cod_p = c2.text_input("Código / Referência")
        cat_p = c3.text_input("Categoria", value="Geral")
        v1, v2, v3, v4 = st.columns(4)
        qtd_p = v1.number_input("Quantidade Inicial", min_value=0, value=5, step=1)
        min_p = v2.number_input("Estoque Mínimo", min_value=0, value=2, step=1)
        custo_p = v3.number_input("Preço de Custo (R$)", min_value=0.0, value=0.0, step=5.0)
        venda_p = v4.number_input("Preço de Venda (R$)", min_value=0.0, value=0.0, step=5.0)
        if st.form_submit_button("Cadastrar Peça", type="primary"):
            r = requests.post(
                f"{API_URL}/pecas",
                json={"nome": nome_p, "codigo": cod_p, "categoria": cat_p, "quantidade": int(qtd_p), "estoque_minimo": int(min_p), "preco_custo": custo_p, "preco_venda": venda_p},
                headers=headers_auth(),
                timeout=10,
            )
            if r.status_code == 200:
                st.success("Peça cadastrada no estoque!")
                st.rerun()
            else:
                st.error(r.json().get("detail", "Erro ao cadastrar peça."))

    lista_p = requests.get(f"{API_URL}/pecas", headers=headers_auth(), timeout=10).json()
    if lista_p:
        st.dataframe(lista_p, width="stretch", hide_index=True)
        st.divider()
        with st.expander("✏️ Editar Peça Cadastrada", expanded=False):
            mapa_ed_p = {f"{p['nome']} (Qtd: {p['quantidade']} | Venda: R$ {p['preco_venda']:.2f})": p for p in lista_p}
            sel_ed_p = st.selectbox("Selecione a peça para editar", list(mapa_ed_p.keys()), key="sel_ed_peca")
            p_atual = mapa_ed_p[sel_ed_p]
            with st.form("form_editar_peca"):
                ec1, ec2, ec3 = st.columns(3)
                ed_p_nome = ec1.text_input("Nome da Peça", value=p_atual["nome"])
                ed_p_cod = ec2.text_input("Código", value=p_atual["codigo"])
                ed_p_cat = ec3.text_input("Categoria", value=p_atual["categoria"])
                ev1, ev2, ev3, ev4 = st.columns(4)
                ed_p_qtd = ev1.number_input("Quantidade", min_value=0, value=int(p_atual["quantidade"]), step=1)
                ed_p_min = ev2.number_input("Estoque Mínimo", min_value=0, value=int(p_atual["estoque_minimo"]), step=1)
                ed_p_custo = ev3.number_input("Custo (R$)", min_value=0.0, value=float(p_atual["preco_custo"]), step=5.0)
                ed_p_venda = ev4.number_input("Preço de Venda (R$)", min_value=0.0, value=float(p_atual["preco_venda"]), step=5.0)
                if st.form_submit_button("💾 Salvar Alterações da Peça", type="primary"):
                    r_ep = requests.put(
                        f"{API_URL}/pecas/{p_atual['id']}",
                        json={"nome": ed_p_nome, "codigo": ed_p_cod, "categoria": ed_p_cat, "quantidade": int(ed_p_qtd), "estoque_minimo": int(ed_p_min), "preco_custo": ed_p_custo, "preco_venda": ed_p_venda},
                        headers=headers_auth(),
                        timeout=10,
                    )
                    if r_ep.status_code == 200:
                        st.success(r_ep.json().get("mensagem"))
                        st.rerun()
                    else:
                        st.error(r_ep.json().get("detail", "Erro ao editar peça."))

elif menu == "💰 Caixa & Financeiro":
    st.title("💰 Caixa & Extrato Financeiro da Oficina")
    try:
        ordens = requests.get(f"{API_URL}/ordens-servico", headers=headers_auth(), timeout=10).json()
        entregues = [o for o in ordens if o["status"] == "entregue"]
        prontas = [o for o in ordens if o["status"] == "pronta"]
        andamento = [o for o in ordens if o["status"] in ("aberta", "em_analise", "aguardando_aprovacao", "em_execucao")]

        fat_recebido = sum(o["valor_total"] for o in entregues)
        fat_a_receber = sum(o["valor_total"] for o in prontas)
        fat_bancada = sum(o["valor_total"] for o in andamento)
        total_mao_obra = sum(o["valor_mao_obra"] for o in (entregues + prontas))
        total_pecas = sum(o["valor_pecas"] for o in (entregues + prontas))
        concluidas = entregues + prontas
        ticket = (sum(o["valor_total"] for o in concluidas) / len(concluidas)) if concluidas else 0.0

        def fmt_brl(v):
            return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("✅ Recebido (OS Entregues)", fmt_brl(fat_recebido), f"{len(entregues)} OS")
        c2.metric("🟡 A Receber (OS Prontas)", fmt_brl(fat_a_receber), f"{len(prontas)} OS")
        c3.metric("🔧 Na Bancada (Em Andamento)", fmt_brl(fat_bancada), f"{len(andamento)} OS")
        c4.metric("📈 Ticket Médio", fmt_brl(ticket))

        st.divider()
        c5, c6, c7 = st.columns(3)
        c5.metric("Total Mão de Obra (Concluídas)", fmt_brl(total_mao_obra))
        c6.metric("Total Peças Aplicadas (Concluídas)", fmt_brl(total_pecas))
        c7.metric("Faturamento Total (Entregues + Prontas)", fmt_brl(fat_recebido + fat_a_receber))

        st.divider()
        st.subheader("📋 Extrato Detalhado por Ordem de Serviço")
        filtro = st.selectbox("Filtrar por situação", ["Todas as OS", "Entregues (Recebidas)", "Prontas (A Receber)", "Em Andamento"], key="flt_fin")
        lista_exibir = ordens
        if filtro == "Entregues (Recebidas)":
            lista_exibir = entregues
        elif filtro == "Prontas (A Receber)":
            lista_exibir = prontas
        elif filtro == "Em Andamento":
            lista_exibir = andamento

        if lista_exibir:
            st.dataframe(
                [
                    {
                        "OS": f"#{o['numero_os']:04d}",
                        "Data": o["data_entrada"],
                        "Cliente": o["cliente_nome"],
                        "Equipamento": f"{o['equipamento']} {o['marca_modelo']}".strip(),
                        "Situação": o["status"].upper(),
                        "Mão de Obra": fmt_brl(o["valor_mao_obra"]),
                        "Peças": fmt_brl(o["valor_pecas"]),
                        "Desconto": fmt_brl(o["desconto"]),
                        "Total": fmt_brl(o["valor_total"]),
                    }
                    for o in lista_exibir
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Nenhuma Ordem de Serviço encontrada neste filtro.")
    except Exception as e:
        st.error(f"Erro ao carregar financeiro: {e}")

elif menu == "💳 Assinatura & Planos":
    st.title("💳 Assinatura & Planos NEXORA OS")
    try:
        ass = requests.get(f"{API_URL}/pagamentos/minha-assinatura", headers=headers_auth(), timeout=10).json()
        c1, c2, c3 = st.columns(3)
        c1.metric("Plano Atual", str(ass.get("plano", "-")).upper())
        c2.metric("Status", str(ass.get("status", "-")).upper())
        c3.metric("Dias Restantes / Validade", f"{ass.get('dias_restantes', 0)} dias ({ass.get('data_fim', '-')})")
    except Exception as e:
        st.warning(f"Não foi possível consultar a assinatura agora: {e}")

    st.divider()
    st.subheader("🚀 Renovar ou Fazer Upgrade do Plano")
    doc_pag = st.text_input("CPF ou CNPJ do responsável financeiro (opcional, recomendado para Boleto/Pix)")

    col1, col2, col3 = st.columns(3)
    opcoes = [
        (col1, "essencial", "Oficina Essencial", "R$ 39,90 / mês", "OS ilimitadas, PDF com garantia e WhatsApp."),
        (col2, "profissional", "Oficina Profissional", "R$ 59,90 / mês", "Tudo do Essencial + Estoque de Peças, Caixa e Consulta Online."),
        (col3, "anual", "Plano Anual", "R$ 399,00 / ano", "Todos os recursos Profissionais com economia de R$ 319,80/ano."),
    ]
    for col, chave, titulo, preco, desc in opcoes:
        with col:
            st.markdown(f"### {titulo}")
            st.markdown(f"**{preco}**")
            st.caption(desc)
            if st.button(f"Assinar {titulo}", key=f"btn_ass_{chave}", type="primary"):
                with st.spinner("Gerando link seguro de pagamento..."):
                    r = requests.post(
                        f"{API_URL}/pagamentos/checkout",
                        json={"plano": chave, "cpf_cnpj": doc_pag},
                        headers=headers_auth(),
                        timeout=20,
                    )
                    if r.status_code == 200:
                        dados_p = r.json()
                        st.success(f"Cobrança gerada! Vencimento: {dados_p.get('vencimento')}")
                        if dados_p.get("invoice_url"):
                            st.link_button("💳 Abrir Fatura Asaas (Pix / Cartão / Boleto)", dados_p["invoice_url"])
                    else:
                        st.error(r.json().get("detail", "Erro ao gerar cobrança."))


elif menu == "🛡️ Solicitações LGPD":
    st.title("🛡️ Solicitações LGPD (Lei 13.709/2018)")
    st.caption("Registre e acompanhe pedidos de acesso, correção ou exclusão de dados de clientes da oficina.")

    with st.form("form_nova_solicitacao_lgpd_os", clear_on_submit=True):
        st.subheader("➕ Registrar nova solicitação")
        c1, c2 = st.columns(2)
        titular_nome = c1.text_input("Nome completo do titular *")
        titular_email = c2.text_input("E-mail do titular (opcional)")
        tipo_sol = st.selectbox(
            "Tipo de solicitação",
            ["acesso_dados", "correcao_dados", "exclusao_dados", "revogacao_consentimento", "outro"],
            format_func=lambda x: {
                "acesso_dados": "Acesso / Cópia dos dados",
                "correcao_dados": "Correção de dados cadastrais",
                "exclusao_dados": "Exclusão / Anonimização de dados",
                "revogacao_consentimento": "Revogação de consentimento",
                "outro": "Outra solicitação LGPD",
            }.get(x, x),
        )
        desc_sol = st.text_area("Detalhes da solicitação (opcional)")
        if st.form_submit_button("Registrar solicitação LGPD", type="primary"):
            if not titular_nome.strip():
                st.warning("Informe o nome do titular.")
            else:
                try:
                    r = requests.post(
                        f"{API_URL}/lgpd/solicitacoes",
                        headers=headers_auth(),
                        json={
                            "titular_nome": titular_nome.strip(),
                            "titular_email": titular_email.strip() or None,
                            "tipo_solicitacao": tipo_sol,
                            "descricao": desc_sol.strip() or None,
                        },
                        timeout=20,
                    )
                    if r.status_code == 200:
                        st.success(f"Solicitação registrada! Protocolo: {r.json().get('protocolo')}")
                        st.rerun()
                    else:
                        st.error(f"Erro ao registrar: {r.text}")
                except Exception as e:
                    st.error(f"Falha de comunicação: {e}")

    st.divider()
    st.subheader("📋 Solicitações registradas")
    try:
        r_list = requests.get(f"{API_URL}/lgpd/solicitacoes", headers=headers_auth(), timeout=20)
        if r_list.status_code == 200:
            lista = r_list.json().get("solicitacoes", [])
            if not lista:
                st.info("Nenhuma solicitação LGPD registrada até o momento.")
            else:
                for item in lista:
                    with st.expander(f"{item['protocolo']} — {item['titular_nome']} ({item['status'].upper()})"):
                        st.write(f"**Tipo:** {item['tipo_solicitacao']} | **Data:** {item['criado_em']}")
                        st.write(f"**E-mail:** {item.get('titular_email') or 'Não informado'}")
                        st.write(f"**Descrição:** {item.get('descricao') or 'Sem observações adicionais'}")
                        novo_st = st.selectbox(
                            "Atualizar status",
                            ["em_analise", "aguardando_titular", "concluida", "indeferida"],
                            index=["em_analise", "aguardando_titular", "concluida", "indeferida"].index(item["status"]) if item["status"] in ["em_analise", "aguardando_titular", "concluida", "indeferida"] else 0,
                            key=f"st_lgpd_{item['id']}",
                        )
                        obs_lgpd = st.text_input("Parecer / Observação de atendimento", value=item.get("observacao") or "", key=f"obs_lgpd_{item['id']}")
                        if st.button("Salvar andamento", key=f"btn_lgpd_{item['id']}"):
                            r_up = requests.patch(
                                f"{API_URL}/lgpd/solicitacoes/{item['id']}",
                                headers=headers_auth(),
                                json={"status": novo_st, "observacao": obs_lgpd},
                                timeout=20,
                            )
                            if r_up.status_code == 200:
                                st.success("Andamento atualizado!")
                                st.rerun()
                            else:
                                st.error("Erro ao atualizar status.")
    except Exception as e:
        st.error(f"Erro ao carregar solicitações LGPD: {e}")
