# =============================================================================
# DASHBOARD DE CONTROLE FINANCEIRO E QUITAÇÃO DE DÍVIDAS
# -----------------------------------------------------------------------------
# Autor: Especialista em BI & Engenharia de Dados (Finanças Pessoais)
# Objetivo: Ajudar pessoas a sair do vermelho, organizar a vida financeira
#           e visualizar sua evolução (dívidas x investimentos x gastos).
#
# Como rodar (veja instruções completas no final da conversa):
#   1) pip install streamlit plotly pandas
#   2) streamlit run dashboard_financeiro.py
# =============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date

# -----------------------------------------------------------------------------
# 1. CONFIGURAÇÃO GERAL DA PÁGINA
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Painel Financeiro - Saia do Vermelho",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Paleta de cores "psicológicas": verde = positivo/saúde financeira,
# vermelho = alerta/gasto/dívida, azul = neutro/investimento de longo prazo.
COR_RECEITA = "#2ECC71"      # verde
COR_GASTO = "#E74C3C"        # vermelho
COR_INVESTIMENTO = "#3498DB"  # azul
COR_DIVIDA = "#C0392B"        # vermelho escuro
COR_SALDO_POS = "#27AE60"
COR_SALDO_NEG = "#E74C3C"

# -----------------------------------------------------------------------------
# 2. ESTRUTURAS DE DADOS (CATEGORIAS PRÉ-DEFINIDAS)
# -----------------------------------------------------------------------------
# Dicionário que relaciona cada "Tipo" de lançamento às suas categorias.
# Isso alimenta o selectbox dinâmico no formulário da sidebar.
CATEGORIAS_POR_TIPO = {
    "Receita": ["Salário", "Renda Extra", "Outros"],
    "Gasto": [
        # Essenciais
        "Moradia", "Alimentação", "Saúde", "Transporte", "Água/Luz/Internet",
        # Estilo de vida
        "Lazer", "Compras", "Assinaturas/Streaming"
    ],
    "Pagamento de Dívida": ["Cartão de Crédito", "Empréstimo", "Cheque Especial"],
    "Investimento": ["Reserva de Emergência", "Futuro"]
}

# Categorias consideradas "essenciais" (para o alerta de saúde financeira)
CATEGORIAS_ESSENCIAIS = ["Moradia", "Alimentação", "Saúde", "Transporte", "Água/Luz/Internet"]
# Regra didática: recomenda-se que gastos essenciais não ultrapassem ~60% da renda
LIMITE_SAUDAVEL_ESSENCIAIS = 0.60

# -----------------------------------------------------------------------------
# 3. INICIALIZAÇÃO DO "BANCO DE DADOS" EM MEMÓRIA (session_state)
# -----------------------------------------------------------------------------
# Como este é um painel simples e portátil (sem banco de dados externo),
# guardamos os lançamentos na sessão do Streamlit. Isso significa que os
# dados ficam disponíveis enquanto o app está aberto no navegador.
# Dica de evolução: trocar por leitura/escrita em um arquivo CSV para persistir
# entre sessões (veja comentário no final do arquivo).
if "transacoes" not in st.session_state:
    st.session_state.transacoes = pd.DataFrame(
        columns=["Data", "Descrição", "Valor", "Tipo", "Categoria"]
    )
    # Alguns lançamentos de exemplo para o usuário já visualizar o painel
    # funcionando assim que abrir (pode ser apagado pelo usuário).
    exemplos = [
        {"Data": date(2026, 5, 5), "Descrição": "Salário Mensal", "Valor": 3500.00, "Tipo": "Receita", "Categoria": "Salário"},
        {"Data": date(2026, 5, 6), "Descrição": "Aluguel", "Valor": 1200.00, "Tipo": "Gasto", "Categoria": "Moradia"},
        {"Data": date(2026, 5, 8), "Descrição": "Supermercado", "Valor": 550.00, "Tipo": "Gasto", "Categoria": "Alimentação"},
        {"Data": date(2026, 5, 10), "Descrição": "Fatura Cartão", "Valor": 300.00, "Tipo": "Pagamento de Dívida", "Categoria": "Cartão de Crédito"},
        {"Data": date(2026, 5, 12), "Descrição": "Reserva de Emergência", "Valor": 200.00, "Tipo": "Investimento", "Categoria": "Reserva de Emergência"},
        {"Data": date(2026, 6, 5), "Descrição": "Salário Mensal", "Valor": 3500.00, "Tipo": "Receita", "Categoria": "Salário"},
        {"Data": date(2026, 6, 6), "Descrição": "Aluguel", "Valor": 1200.00, "Tipo": "Gasto", "Categoria": "Moradia"},
        {"Data": date(2026, 6, 9), "Descrição": "Fatura Cartão", "Valor": 400.00, "Tipo": "Pagamento de Dívida", "Categoria": "Cartão de Crédito"},
        {"Data": date(2026, 6, 15), "Descrição": "Reserva de Emergência", "Valor": 300.00, "Tipo": "Investimento", "Categoria": "Reserva de Emergência"},
    ]
    st.session_state.transacoes = pd.DataFrame(exemplos)

# Também guardamos as "metas" do usuário (dívida total a quitar / meta de reserva)
if "meta_divida_total" not in st.session_state:
    st.session_state.meta_divida_total = 3000.00
if "meta_reserva" not in st.session_state:
    st.session_state.meta_reserva = 2000.00

# -----------------------------------------------------------------------------
# 4. BARRA LATERAL (SIDEBAR) - FORMULÁRIO DE ENTRADA DE DADOS
# -----------------------------------------------------------------------------
st.sidebar.title("➕ Novo Lançamento")
st.sidebar.caption("Registre suas receitas, gastos, dívidas e investimentos.")

with st.sidebar.form(key="form_lancamento", clear_on_submit=True):
    data_input = st.date_input("📅 Data", value=date.today())
    descricao_input = st.text_input("📝 Descrição", placeholder="Ex: Supermercado do mês")
    valor_input = st.number_input("💵 Valor (R$)", min_value=0.0, step=10.0, format="%.2f")

    tipo_input = st.selectbox(
        "🏷️ Tipo",
        options=list(CATEGORIAS_POR_TIPO.keys())
    )

    # Categoria dinâmica: muda automaticamente conforme o Tipo escolhido
    categoria_input = st.selectbox(
        "📂 Categoria",
        options=CATEGORIAS_POR_TIPO[tipo_input]
    )

    enviado = st.form_submit_button("Adicionar Lançamento", use_container_width=True)

    if enviado:
        if not descricao_input or valor_input <= 0:
            st.sidebar.error("Preencha a descrição e um valor maior que zero.")
        else:
            novo_registro = pd.DataFrame([{
                "Data": data_input,
                "Descrição": descricao_input,
                "Valor": valor_input,
                "Tipo": tipo_input,
                "Categoria": categoria_input
            }])
            st.session_state.transacoes = pd.concat(
                [st.session_state.transacoes, novo_registro], ignore_index=True
            )
            st.sidebar.success("Lançamento adicionado com sucesso! ✅")

st.sidebar.divider()

# Configuração de metas (ajuda nos gráficos de progresso)
st.sidebar.subheader("🎯 Configurar Metas")
st.session_state.meta_divida_total = st.sidebar.number_input(
    "Valor total de dívida a quitar (R$)",
    min_value=0.0, value=float(st.session_state.meta_divida_total), step=50.0
)
st.session_state.meta_reserva = st.sidebar.number_input(
    "Meta de Reserva de Emergência (R$)",
    min_value=0.0, value=float(st.session_state.meta_reserva), step=50.0
)

st.sidebar.divider()
st.sidebar.caption("💡 Dica: quanto mais lançamentos você registrar, mais preciso fica o seu diagnóstico financeiro.")

# -----------------------------------------------------------------------------
# 5. PREPARAÇÃO DOS DADOS PARA OS GRÁFICOS
# -----------------------------------------------------------------------------
df = st.session_state.transacoes.copy()
df["Data"] = pd.to_datetime(df["Data"])
df["AnoMes"] = df["Data"].dt.to_period("M").astype(str)

# Totais gerais (considerando todo o histórico carregado)
total_receitas = df.loc[df["Tipo"] == "Receita", "Valor"].sum()
total_gastos = df.loc[df["Tipo"] == "Gasto", "Valor"].sum()
total_investido = df.loc[df["Tipo"] == "Investimento", "Valor"].sum()
total_pago_dividas = df.loc[df["Tipo"] == "Pagamento de Dívida", "Valor"].sum()

# Saldo = Receitas - Gastos - Investimentos - Pagamentos de dívida
# (dinheiro que "sobrou livre" após todas as saídas)
saldo_atual = total_receitas - total_gastos - total_investido - total_pago_dividas

# -----------------------------------------------------------------------------
# 6. CABEÇALHO
# -----------------------------------------------------------------------------
st.title("💰 Painel de Controle Financeiro")
st.caption("Organize suas finanças, quite suas dívidas e acompanhe sua evolução — passo a passo.")
st.divider()

# -----------------------------------------------------------------------------
# 7. CARTÕES DE INDICADORES (KPIs)
# -----------------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📈 Total de Receitas", f"R$ {total_receitas:,.2f}")

with col2:
    st.metric("📉 Total de Gastos", f"R$ {total_gastos:,.2f}")

with col3:
    st.metric("🏦 Total Investido", f"R$ {total_investido:,.2f}")

with col4:
    delta_texto = "Situação positiva" if saldo_atual >= 0 else "Atenção: saldo negativo"
    st.metric("💼 Saldo Atual", f"R$ {saldo_atual:,.2f}", delta=delta_texto)

# ---- Mensagem didática de feedback -----------------------------------------
if saldo_atual >= 0:
    st.success(
        f"🎉 Parabéns! Seu saldo está positivo em R$ {saldo_atual:,.2f}. "
        f"Considere direcionar parte desse valor para sua Reserva de Emergência ou para quitar dívidas mais rápido."
    )
else:
    st.error(
        f"⚠️ Seu saldo está negativo em R$ {abs(saldo_atual):,.2f}. "
        f"Conselho rápido: revise gastos de 'Estilo de Vida' (Lazer, Compras, Assinaturas) antes dos essenciais — "
        f"eles costumam ser os mais fáceis de cortar no curto prazo."
    )

st.divider()

# -----------------------------------------------------------------------------
# 8. GRÁFICO DE EVOLUÇÃO TEMPORAL DO SALDO (mês a mês)
# -----------------------------------------------------------------------------
st.subheader("📊 Evolução Financeira Mês a Mês")

if not df.empty:
    # Agrupa por mês e por tipo para calcular o saldo de cada mês
    resumo_mensal = df.groupby(["AnoMes", "Tipo"])["Valor"].sum().unstack(fill_value=0)

    # Garante que todas as colunas de tipo existam mesmo que o usuário não as tenha usado ainda
    for tipo in ["Receita", "Gasto", "Investimento", "Pagamento de Dívida"]:
        if tipo not in resumo_mensal.columns:
            resumo_mensal[tipo] = 0

    resumo_mensal["Saldo do Mês"] = (
        resumo_mensal["Receita"] - resumo_mensal["Gasto"]
        - resumo_mensal["Investimento"] - resumo_mensal["Pagamento de Dívida"]
    )
    resumo_mensal = resumo_mensal.reset_index().sort_values("AnoMes")
    # Saldo acumulado: mostra a trajetória real de melhora financeira
    resumo_mensal["Saldo Acumulado"] = resumo_mensal["Saldo do Mês"].cumsum()

    fig_evolucao = go.Figure()
    fig_evolucao.add_trace(go.Scatter(
        x=resumo_mensal["AnoMes"], y=resumo_mensal["Saldo Acumulado"],
        mode="lines+markers", name="Saldo Acumulado",
        line=dict(color=COR_INVESTIMENTO, width=3),
        fill="tozeroy", fillcolor="rgba(52, 152, 219, 0.15)"
    ))
    fig_evolucao.add_trace(go.Bar(
        x=resumo_mensal["AnoMes"], y=resumo_mensal["Saldo do Mês"],
        name="Saldo do Mês",
        marker_color=[COR_SALDO_POS if v >= 0 else COR_SALDO_NEG for v in resumo_mensal["Saldo do Mês"]],
        opacity=0.6
    ))
    fig_evolucao.update_layout(
        xaxis_title="Mês", yaxis_title="R$",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=400, margin=dict(t=40)
    )
    st.plotly_chart(fig_evolucao, use_container_width=True)
    st.caption("A linha azul mostra sua trajetória acumulada — o objetivo é vê-la sempre subindo. As barras mostram o resultado de cada mês individualmente.")
else:
    st.info("Adicione lançamentos na barra lateral para ver sua evolução aqui.")

st.divider()

# -----------------------------------------------------------------------------
# 9. GRÁFICO DE ROSCA - DISTRIBUIÇÃO DE GASTOS POR CATEGORIA
# -----------------------------------------------------------------------------
col_esq, col_dir = st.columns(2)

with col_esq:
    st.subheader("🍩 Distribuição de Gastos por Categoria")
    df_gastos = df[df["Tipo"] == "Gasto"]

    if not df_gastos.empty:
        gastos_por_categoria = df_gastos.groupby("Categoria")["Valor"].sum().reset_index()

        fig_rosca = px.pie(
            gastos_por_categoria, names="Categoria", values="Valor",
            hole=0.55,
            color_discrete_sequence=px.colors.sequential.RdBu
        )
        fig_rosca.update_traces(textposition="inside", textinfo="percent+label")
        fig_rosca.update_layout(height=380, margin=dict(t=20, b=20))
        st.plotly_chart(fig_rosca, use_container_width=True)

        # ---- Alerta de saúde financeira: gastos essenciais vs limite saudável ----
        gastos_essenciais = df_gastos[df_gastos["Categoria"].isin(CATEGORIAS_ESSENCIAIS)]["Valor"].sum()
        if total_receitas > 0:
            proporcao_essenciais = gastos_essenciais / total_receitas
            if proporcao_essenciais <= LIMITE_SAUDAVEL_ESSENCIAIS:
                st.success(
                    f"✅ Seus gastos essenciais representam {proporcao_essenciais:.0%} da sua renda "
                    f"(recomendado: até {LIMITE_SAUDAVEL_ESSENCIAIS:.0%}). Está dentro do saudável!"
                )
            else:
                st.warning(
                    f"⚠️ Seus gastos essenciais representam {proporcao_essenciais:.0%} da sua renda "
                    f"(recomendado: até {LIMITE_SAUDAVEL_ESSENCIAIS:.0%}). Vale revisar moradia e contas fixas."
                )
    else:
        st.info("Nenhum gasto registrado ainda.")

# -----------------------------------------------------------------------------
# 10. BARRAS DE PROGRESSO - QUITAÇÃO DE DÍVIDAS E RESERVA
# -----------------------------------------------------------------------------
with col_dir:
    st.subheader("🎯 Progresso das Metas")

    # --- Progresso de quitação de dívida ---
    st.markdown("**💳 Quitação de Dívidas**")
    if st.session_state.meta_divida_total > 0:
        progresso_divida = min(total_pago_dividas / st.session_state.meta_divida_total, 1.0)
    else:
        progresso_divida = 0.0
    st.progress(progresso_divida)
    st.caption(
        f"R$ {total_pago_dividas:,.2f} pagos de R$ {st.session_state.meta_divida_total:,.2f} "
        f"({progresso_divida:.0%} quitado)"
    )

    st.markdown("")  # espaçamento

    # --- Progresso de reserva de emergência ---
    st.markdown("**🏦 Reserva de Emergência / Investimentos**")
    valor_reserva = df.loc[
        (df["Tipo"] == "Investimento") & (df["Categoria"] == "Reserva de Emergência"), "Valor"
    ].sum()
    if st.session_state.meta_reserva > 0:
        progresso_reserva = min(valor_reserva / st.session_state.meta_reserva, 1.0)
    else:
        progresso_reserva = 0.0
    st.progress(progresso_reserva)
    st.caption(
        f"R$ {valor_reserva:,.2f} acumulados de R$ {st.session_state.meta_reserva:,.2f} "
        f"({progresso_reserva:.0%} da meta)"
    )

    if progresso_divida >= 1.0 and st.session_state.meta_divida_total > 0:
        st.balloons()
        st.success("🏆 Você quitou 100% da meta de dívidas registrada! Grande conquista!")

st.divider()

# -----------------------------------------------------------------------------
# 11. TABELA DE HISTÓRICO DE TRANSAÇÕES (com filtro)
# -----------------------------------------------------------------------------
st.subheader("📋 Histórico de Transações")

filtro_tipo = st.multiselect(
    "Filtrar por Tipo:",
    options=list(CATEGORIAS_POR_TIPO.keys()),
    default=list(CATEGORIAS_POR_TIPO.keys())
)

df_filtrado = df[df["Tipo"].isin(filtro_tipo)].sort_values("Data", ascending=False)

# Formatação amigável para exibição
df_exibicao = df_filtrado[["Data", "Descrição", "Valor", "Tipo", "Categoria"]].copy()
df_exibicao["Data"] = df_exibicao["Data"].dt.strftime("%d/%m/%Y")
df_exibicao["Valor"] = df_exibicao["Valor"].apply(lambda v: f"R$ {v:,.2f}")

st.dataframe(df_exibicao, use_container_width=True, hide_index=True)

st.caption(f"Mostrando {len(df_exibicao)} transações de um total de {len(df)} registradas.")

# -----------------------------------------------------------------------------
# 12. NOTAS PARA EVOLUÇÃO FUTURA (comentário apenas, não afeta a execução)
# -----------------------------------------------------------------------------
# - Para persistir os dados entre sessões, troque o session_state por leitura/
#   escrita em um arquivo CSV local (ex: pd.read_csv / df.to_csv) ou em um
#   banco de dados leve como SQLite.
# - Para múltiplos usuários, adicione autenticação (ex: streamlit-authenticator).
# - Para exportar relatórios, adicione um botão com st.download_button.