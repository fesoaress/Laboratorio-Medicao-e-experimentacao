"""SQLite Index Lab — dashboard de exploração de dados medidos localmente.

Deploy: Streamlit Community Cloud, branch Laboratorio-5, entrada lab05/dashboard/app.py.
Não executa benchmarks durante visitas: somente lê resultados versionados em CSV/JSON.
"""
import json
from pathlib import Path
import streamlit as st
import pandas as pd
from core import (ROOT, read_bundle, scenario, calc_custo, point_sessions, range_tradeoff,
                  range_pair, write_sessions, storage_chart, break_even_plot)

st.set_page_config(page_title='SQLite Index Lab | PUC Minas',page_icon='📊',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
.block-container {padding-top:2rem;max-width:1300px}
h1,h2,h3 {letter-spacing:-.02em}
[data-testid="stMetric"] {border:1px solid #e7edf3;background:#f8fafc;border-radius:12px;padding:15px 17px}
[data-testid="stSidebar"] {background:#f4f7fa}
.stTabs [data-baseweb="tab"] {font-weight:600}
.caption {color:#607489;font-size:.88rem}
</style>''',unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def bundle():
    return read_bundle()

try:d=bundle()
except (FileNotFoundError,KeyError,ValueError) as e:
    st.error('Não foi possível carregar os dados versionados. Verifique os arquivos da pasta lab05/dados.')
    st.exception(e);st.stop()
old=d['resultado_historico'];new=d['resultado_extensao'];w=new['insercoes'];meta=d['metadados']

with st.sidebar:
    st.caption('PUC MINAS · LABORATÓRIO 5')
    st.title('SQLite Index Lab')
    st.markdown('**O benefício do índice depende da consulta.**')
    st.divider()
    st.markdown('**Campanhas**')
    st.caption('21/11/2026 · Busca pontual (10 sessões)')
    st.caption('28/11/2026 · Intervalos e inserções (10 sessões por experimento)')
    st.caption('Motor: SQLite 3.46.1 · Linux · 60 mil registros sintéticos')
    st.divider()
    st.info('Este app **não executa** medições no servidor. Os gráficos vêm dos CSVs produzidos em ambiente local.')
    st.markdown('[Repositório do Lab05](https://github.com/fesoaress/Laboratorio-Medicao-e-experimentacao/tree/Laboratorio-5/lab05)')

st.title('Quando vale a pena criar um índice no SQLite?')
st.markdown('Duas campanhas experimentais, cinco níveis de seletividade e o custo de inserção. Explore as evidências, não apenas uma média.')
tabs=st.tabs(['Panorama','Busca pontual','Consultas por intervalo','Custo de inserção','Simulador','Metodologia e dados'])

with tabs[0]:
    a,b,c,d0=st.columns(4)
    a.metric('Busca pontual: aceleração',f'{old["aceleracao_razao_de_medianas_blocos"]:.0f}×')
    rsmall=scenario(new,0.1);rbig=scenario(new,50)
    b.metric('Intervalo 0,1%: aceleração',f'{rsmall["razao_mediana_blocos"]:.1f}×')
    c.metric('Intervalo 50%: índice mais lento',f'{1/rbig["razao_mediana_blocos"]:.1f}×')
    d0.metric('Sobrecusto de inserção',f'{w["sobrecusto_pct"]:.1f}%')
    st.plotly_chart(range_tradeoff(new),width='stretch',key='tradeoff_panorama')
    st.caption('Eixo vertical logarítmico. Intervalos bootstrap descrevem a variação entre sessões locais. As comparações de intervalos são exploratórias, sem ajuste para testes múltiplos.')
    st.markdown('**Síntese:** o índice foi muito vantajoso em buscas seletivas, perdeu relevância perto de 10% e aumentou a latência quando metade ou mais da tabela foi percorrida. Isso não é regra universal para outras consultas ou máquinas.')

with tabs[1]:
    st.subheader('Experimento original · busca pontual')
    l,m,r=st.columns(3)
    l.metric('Sem índice',f'{old["mediana_blocos_sem_indice_ms"]:.4f} ms')
    m.metric('Com índice',f'{old["mediana_blocos_com_indice_ms"]:.5f} ms')
    r.metric('p-valor unilateral',f'{old["p_valor_unilateral"]:.6f}')
    st.plotly_chart(point_sessions(d['historico']),width='stretch')
    st.caption('As linhas ligam medianas das sessões pareadas; o eixo é logarítmico. Os valores são do dia 21/11/2026 e não devem ser misturados com tempos absolutos da campanha de 28/11.')
    st.write('Plano observado: `SCAN pedidos_sem` sem índice e `SEARCH pedidos_com USING INDEX idx_chave_pedidos_com (chave=?)` com índice.')

with tabs[2]:
    st.subheader('Consultas por intervalo · campanha ampliada')
    pct=st.select_slider('Porcentagem de registros no intervalo',options=[.1,1.0,10.0,50.0,100.0],value=10.0,
                         format_func=lambda z:f'{z:g}%'.replace('.',','))
    r=scenario(new,pct)
    c1,c2,c3=st.columns(3)
    c1.metric('Sem índice',f'{r["sem_indice_mediana_ms"]:.3f} ms')
    c2.metric('Com índice',f'{r["com_indice_mediana_ms"]:.3f} ms')
    label=f'{r["razao_mediana_blocos"]:.2f}×' if r['razao_mediana_blocos']>=1 else f'{1/r["razao_mediana_blocos"]:.2f}× mais lento'
    c3.metric('Efeito do índice',label)
    st.plotly_chart(range_pair(new,pct),width='stretch')
    st.caption(f'Consulta SQL retorna agregação dos comprimentos dos valores em um intervalo de {r["linhas_intervalo"]:,} chaves. '
               f'P unilateral exploratório: {r["p_unilateral"]:.5f}; sessões favoráveis: {r["sessoes_favoraveis"]}/{r["n_sessoes"]}.')
    st.plotly_chart(range_tradeoff(new),width='stretch',key='tradeoff_intervalos')
    st.dataframe(pd.DataFrame(new['intervalos'])[['seletividade_pct','linhas_intervalo','sem_indice_mediana_ms','com_indice_mediana_ms','razao_mediana_blocos','p_unilateral']],hide_index=True,width='stretch')

with tabs[3]:
    st.subheader('Custo de manutenção do índice em gravações')
    x,y,z=st.columns(3)
    x.metric('Sem índice · lote de 150',f'{w["sem_indice_mediana_lote_ms"]:.3f} ms')
    y.metric('Com índice · lote de 150',f'{w["com_indice_mediana_lote_ms"]:.3f} ms')
    z.metric('Sobrecusto medido',f'{w["sobrecusto_pct"]:.1f}%')
    st.plotly_chart(write_sessions(d['extensao']),width='stretch')
    st.caption('Uma marca = mediana de 8 lotes por sessão. Cada lote contém 150 INSERTs em uma transação, incluindo COMMIT. O tempo é de lote, não de INSERT individual.')
    ki_b=meta['metadados_base']['pages_before']*meta['metadados_base']['page_size_bytes']/1024
    extra=meta['metadados_base']['extra_index_bytes']/1024
    st.plotly_chart(storage_chart(ki_b,extra),width='stretch')
    st.write(f'O arquivo cresceu **{extra:.0f} KiB** somente pela criação do índice na base inicial; o custo aumenta com o volume e depende da estrutura e dos dados.')

with tabs[4]:
    st.subheader('Simulador de custo-benefício · cenário hipotético')
    st.warning('Projeção linear ilustrativa baseada na campanha ampliada. Não prevê desempenho em produção, concorrência, cache ou custo de CRIAÇÃO do índice.')
    a,b,c=st.columns(3)
    with a:
        pct=st.selectbox('Intervalo consultado',options=[.1,1.0,10.0,50.0,100.0],format_func=lambda v:f'{v:g}%'.replace('.',','))
    with b:
        nread=st.number_input('Consultas por dia',min_value=0,max_value=10000000,value=10000,step=1000)
    with c:
        nw=st.number_input('Linhas inseridas por dia',min_value=0,max_value=10000000,value=3000,step=500)
    sim=calc_custo(new,pct,int(nread),int(nw))
    a,b,c=st.columns(3)
    a.metric('Tempo poupado nas consultas',f'{sim["ganho_leituras_ms"]/1000:,.2f} s')
    b.metric('Custo de manter índice',f'{sim["custo_escritas_ms"]/1000:,.2f} s')
    c.metric('Saldo estimado',f'{sim["saldo_ms"]/1000:,.2f} s')
    st.plotly_chart(break_even_plot(sim),width='stretch')
    st.caption('Fórmula: consultas × (tempo_sem − tempo_com) − inserções × (tempo_lote_com − tempo_lote_sem)/150. Não considera custo de criação do índice, disco, alteração de workload, simultaneidade nem custos financeiros.')

with tabs[5]:
    st.subheader('Método e reprodutibilidade')
    st.markdown('''**Objeto:** biblioteca SQLite real (3.46.1) com 60.000 linhas sintéticas por tabela.

**Tratamentos:** mesmas chaves e valores, com ou sem índice secundário na coluna `chave`.

**Campanha A (21/11):** busca pontual, 10 sessões, 80 blocos pareados, 4.000 consultas por tratamento.

**Campanha B (28/11):** cinco seletividades (0,1%, 1%, 10%, 50%, 100%), 10 sessões e 6 blocos por sessão. Em outra etapa, 10 sessões de 8 lotes de 150 inserções com transação e commit.

**Análise:** mediana descritiva dos blocos. Teste exato unilateral dos sinais sobre medianas por sessão e bootstrap de sessões. O teste de sinais não pressupõe normalidade, mas não resolve possível dependência de sessões consecutivas.

**Limitações:** um host Linux, dados sintéticos, consultas agregadas específicas, overhead de instrumentação, variação de cache, ausência de teste em produção, múltiplas RQs sem correção e ausência do custo temporal de criação do índice.''')
    for label,name in [('Dados originais','medicoes_blocos.csv'),('Intervalos','medicoes_intervalos.csv'),('Inserções','medicoes_insercoes.csv')]:
        p=ROOT/'dados'/name
        st.download_button(f'Baixar {label} (CSV)',p.read_bytes(),file_name=name,mime='text/csv',key='dl_'+name)
    st.caption('A publicação do dashboard não representa execução local pelos integrantes. Revise o relatório e os CSVs antes da entrega acadêmica.')
