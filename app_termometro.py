# app_termometro.py - Seu Termômetro de Tendência Interativo

import streamlit as st
import yfinance as yf
import pandas as pd
import warnings
from datetime import datetime
import pytz

# --- 1. CONFIGURAÇÕES DA PÁGINA E ESTILO ---
st.set_page_config(
    page_title="Termômetro de Tendência",
    page_icon="🌡️",
    layout="wide"
)

# Ignorar avisos do yfinance para uma saída mais limpa
warnings.simplefilter(action='ignore', category=FutureWarning)


# --- 2. LÓGICA DE ANÁLISE (O "MOTOR" DO NOSSO APP) ---

# Dicionário de ativos disponíveis para seleção
TICKERS_DISPONIVEIS = {
    "OURO (Futuros de Ouro)": "GC=F",
    "NASDAQ 100 Index": "^NDX",
    "S&P 500": "^GSPC",
    "Petrobras": "PETR4.SA",
    "Vale": "VALE3.SA",
    "Bitcoin": "BTC-USD",
    "Dólar (USD/BRL)": "BRL=X"
}

# Dicionário de timeframes
TIMEFRAMES = {
    "5m": "5 Minutos",
    "15m": "15 Minutos",
    "30m": "30 Minutos",
    "60m": "1 Hora (H1)",
    "1d": "Diário (D1)",
    "1wk": "Semanal (W1)",
    "1mo": "Mensal"
}

# Função para formatar a tendência com emojis
def formatar_tendencia(tendencia):
    if tendencia == "ALTA":
        return "🟢 ALTA"
    elif tendencia == "BAIXA":
        return "🔴 BAIXA"
    elif tendencia == "NEUTRA / LATERAL":
        return "🟡 NEUTRA"
    else:
        return f"⚠️ {tendencia}"

# A função principal de análise que já tínhamos, agora é o coração do app
def obter_tendencia_e_periodo(ticker, interval_tecnico):
    if interval_tecnico == '1mo': periodo_req = '5y'
    elif interval_tecnico.endswith('m'): periodo_req = '60d'
    else: periodo_req = '2y'
    
    try:
        dados = yf.download(ticker, period=periodo_req, interval=interval_tecnico, progress=False, auto_adjust=True)
        
        if len(dados) < 50:
            return f"Dados insuficientes ({len(dados)} velas)", "N/A", "N/A"
            
        data_inicial = dados.index[0].strftime('%d/%m/%Y')
        data_final = dados.index[-1].strftime('%d/%m/%Y')
        periodo_analisado = f"de {data_inicial} a {data_final}"
        
        if interval_tecnico.endswith('m') or interval_tecnico == '60m':
             timestamp_format = '%d/%m/%Y %H:%M'
        else:
             timestamp_format = '%d/%m/%Y'
        ultimo_candle_ts = dados.index[-1].strftime(timestamp_format)

        dados['MME_9'] = dados['Close'].ewm(span=9, adjust=False).mean()
        dados['MMS_20'] = dados['Close'].rolling(window=20).mean()
        dados['MMS_50'] = dados['Close'].rolling(window=50).mean()
        
        dados.dropna(inplace=True) 
        
        if dados.empty:
             return "Dados insuficientes", "N/A", "N/A"

        ultimo_fechamento = float(dados['Close'].iloc[-1])
        ultima_mme9 = float(dados['MME_9'].iloc[-1])
        ultima_mms20 = float(dados['MMS_20'].iloc[-1])
        ultima_mms50 = float(dados['MMS_50'].iloc[-1])
        
        if ultimo_fechamento > ultima_mms50 and ultima_mme9 > ultima_mms20: tendencia = "ALTA"
        elif ultimo_fechamento < ultima_mms50 and ultima_mme9 < ultima_mms20: tendencia = "BAIXA"
        else: tendencia = "NEUTRA / LATERAL"
            
        return tendencia, periodo_analisado, ultimo_candle_ts
            
    except Exception as e:
        return f"Erro Inesperado", "N/A", "N/A"


# --- 3. CONSTRUÇÃO DA INTERFACE WEB ---

st.title("🌡️ Termômetro de Tendência de Ativos")
st.caption("Uma ferramenta para visualizar a tendência de mercado em múltiplos timeframes.")

# Barra lateral para os controles do usuário
with st.sidebar:
    st.header("🛠️ Controles")
    
    ativos_selecionados = st.multiselect(
        "Escolha um ou mais ativos para analisar:",
        options=list(TICKERS_DISPONIVEIS.keys()),
        default=["NASDAQ 100 Index", "OURO (Futuros de Ouro)", "Bitcoin"]
    )

    analisar_button = st.button("Analisar Agora", type="primary", use_container_width=True)
    
    st.sidebar.info("**Nota:** Os dados intraday (minutos/horas) são mais confiáveis durante o horário de funcionamento dos respectivos mercados.")

# Área principal onde os resultados serão exibidos
if not analisar_button:
    st.info("⬅️ Selecione os ativos na barra lateral e clique em 'Analisar Agora' para começar.")

else:
    if not ativos_selecionados:
        st.warning("⚠️ Por favor, selecione pelo menos um ativo para analisar.")
    else:
        # Loop para analisar cada ativo que o usuário selecionou
        for nome_ativo in ativos_selecionados:
            ticker_code = TICKERS_DISPONIVEIS[nome_ativo]
            
            # Mostra uma mensagem de "carregando" enquanto a análise é feita
            with st.spinner(f"Analisando {nome_ativo}... Isso pode levar alguns segundos."):
                resultados = []
                for codigo_api, nome_amigavel in TIMEFRAMES.items():
                    tendencia, periodo, ultimo_candle = obter_tendencia_e_periodo(ticker_code, codigo_api)
                    resultados.append({
                        "Timeframe": nome_amigavel, 
                        "Tendência": tendencia, 
                        "Último Candle": ultimo_candle,
                        "Período Analisado": periodo
                    })
                
                df_resultados = pd.DataFrame(resultados)
                # Aplica a formatação com emojis na coluna de tendência
                df_resultados['Tendência'] = df_resultados['Tendência'].apply(formatar_tendencia)

            # Exibe os resultados para o ativo
            st.header(f"Resultados para: {nome_ativo} ({ticker_code})")
            
            # Exibe a data/hora da análise
            fuso_horario_local = pytz.timezone('America/Bahia')
            st.caption(f"Análise gerada em: {datetime.now(fuso_horario_local).strftime('%d/%m/%Y %H:%M:%S')}")

            # st.dataframe exibe a tabela de forma interativa
            st.dataframe(df_resultados, use_container_width=True)
            
            # st.expander cria uma seção "sanfona" que pode ser aberta
            with st.expander("Ver Metodologia Aplicada"):
                st.write("""
                - **Médias Utilizadas:** MME(9), MMS(20), MMS(50)
                - **Condição de ALTA:** Preço de Fechamento > MMS(50) **E** MME(9) > MMS(20)
                - **Condição de BAIXA:** Preço de Fechamento < MMS(50) **E** MME(9) < MMS(20)
                - **Outros casos:** Considerados como **NEUTRA**.
                """)