"""Cálculos e figuras independentes de Streamlit; úteis para testes e reprodutibilidade."""
from __future__ import annotations
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

ROOT=Path(__file__).resolve().parents[1]
COLOR_NO='#234E78'
COLOR_YES='#0E9385'
COLOR_LOSS='#D46B3D'
COLOR_TEXT='#253A54'


def read_bundle(root:Path=ROOT):
    data=root/'dados'
    old=pd.read_csv(data/'resumo_sessoes.csv')
    raw_old=pd.read_csv(data/'medicoes_blocos.csv')
    new=pd.read_csv(data/'resumo_sessoes_extensao.csv')
    raw_r=pd.read_csv(data/'medicoes_intervalos.csv')
    raw_w=pd.read_csv(data/'medicoes_insercoes.csv')
    old_a=json.loads((data/'analise.json').read_text(encoding='utf-8'))
    new_a=json.loads((data/'analise_extensao.json').read_text(encoding='utf-8'))
    meta=json.loads((data/'metadados_extensao.json').read_text(encoding='utf-8'))
    return {'historico':old,'historico_bruto':raw_old,'extensao':new,'intervalos_brutos':raw_r,
            'insercoes_brutas':raw_w,'resultado_historico':old_a,'resultado_extensao':new_a,'metadados':meta}


def scenario(analysis:dict,pct:float):
    matching=[r for r in analysis['intervalos'] if abs(float(r['seletividade_pct'])-float(pct))<1e-7]
    if len(matching)!=1:raise ValueError('Seleção de faixa inexistente')
    return matching[0]


def calc_custo(analysis:dict,pct:float,leituras:int,insercoes:int):
    """Projeção linear de tempo, sem tempo de CRIAR o índice e sem previsão de SLA."""
    if leituras<0 or insercoes<0:raise ValueError('Contagens negativas não são válidas')
    r=scenario(analysis,pct);w=analysis['insercoes']
    ganho_consultas_ms=leituras*(r['sem_indice_mediana_ms']-r['com_indice_mediana_ms'])
    sobrecusto_insercoes_ms=insercoes*(w['com_indice_mediana_lote_ms']-w['sem_indice_mediana_lote_ms'])/w['linhas_por_lote']
    saldo_ms=ganho_consultas_ms-sobrecusto_insercoes_ms
    return dict(ganho_leituras_ms=ganho_consultas_ms,custo_escritas_ms=sobrecusto_insercoes_ms,
                saldo_ms=saldo_ms,compensa=saldo_ms>0,
                consultas=int(leituras),insercoes=int(insercoes),seletividade_pct=float(pct))


def layout(fig,title='',xaxis='',yaxis='',height=410):
    fig.update_layout(title={'text':title,'font':{'size':18,'color':COLOR_TEXT}},height=height,
        font={'family':'Arial, Helvetica, sans-serif','size':13,'color':COLOR_TEXT},
        paper_bgcolor='white',plot_bgcolor='white',margin=dict(l=44,r=20,t=65,b=42),
        legend=dict(orientation='h',yanchor='bottom',y=1.005,xanchor='right',x=1),
        xaxis=dict(title=xaxis,showgrid=True,gridcolor='#edf1f4',zeroline=False),
        yaxis=dict(title=yaxis,showgrid=True,gridcolor='#edf1f4',zeroline=False),hovermode='closest')
    return fig


def point_sessions(df:pd.DataFrame):
    fig=go.Figure()
    for r in df.itertuples():
        fig.add_trace(go.Scatter(x=[r.com_indice,r.sem_indice],y=[r.sessao]*2,mode='lines',
            line=dict(color='#bdcbd6',width=2),hoverinfo='skip',showlegend=False))
    fig.add_trace(go.Scatter(x=df.sem_indice,y=df.sessao,mode='markers',name='Sem índice',
        marker=dict(color=COLOR_NO,size=11),hovertemplate='Sessão %{y}<br>Sem índice: %{x:.4f} ms<extra></extra>'))
    fig.add_trace(go.Scatter(x=df.com_indice,y=df.sessao,mode='markers',name='Com índice',
        marker=dict(color=COLOR_YES,size=11),hovertemplate='Sessão %{y}<br>Com índice: %{x:.5f} ms<extra></extra>'))
    fig=layout(fig,'Busca pontual: pares de sessões','Latência por consulta (ms, log)','Sessão')
    fig.update_xaxes(type='log');fig.update_yaxes(autorange='reversed',dtick=1)
    return fig


def range_tradeoff(analysis:dict):
    rows=sorted(analysis['intervalos'],key=lambda x:x['seletividade_pct'])
    x=[str(r['seletividade_pct']).replace('.0','').replace('.',',')+'%' for r in rows]
    y=[r['razao_mediana_blocos'] for r in rows]
    ci=[r['ic95_razao_medianas_sessoes'] for r in rows]
    fig=go.Figure()
    fig.add_hline(y=1,line_dash='dash',line_color='#64748b',annotation_text='1× · equilíbrio',annotation_position='top left')
    fig.add_trace(go.Scatter(x=x,y=y,mode='lines+markers+text',text=[f'{v:.1f}×'.replace('.',',') for v in y],
        textposition='top center',name='Aceleração',marker=dict(size=12,color=[COLOR_YES if v>1 else COLOR_LOSS for v in y]),
        line=dict(color='#68839d',width=2),error_y=dict(type='data',symmetric=False,
        array=[max(0,h-v) for (l,h),v in zip(ci,y)],arrayminus=[max(0,v-l) for (l,h),v in zip(ci,y)],color='#7c96a8'),
        hovertemplate='Registros: %{x}<br>Aceleração: %{y:.2f}×<extra></extra>'))
    fig=layout(fig,'Quando a indexação compensa?','Parcela da tabela consultada','Sem índice ÷ com índice (×)',465)
    fig.update_yaxes(type='log',range=[-1.1,2.65]);fig.update_xaxes(type='category')
    return fig


def range_pair(analysis:dict,pct:float):
    r=scenario(analysis,pct)
    fig=go.Figure()
    for name,key,c in [('Sem índice','sem_indice_mediana_ms',COLOR_NO),('Com índice','com_indice_mediana_ms',COLOR_YES)]:
        fig.add_trace(go.Bar(x=[name],y=[r[key]],name=name,marker_color=c,text=[f'{r[key]:.4f} ms'.replace('.',',')],
            textposition='outside',hovertemplate='%{x}: %{y:.5f} ms<extra></extra>'))
    fig=layout(fig,f'Consulta que retorna {r["seletividade_pct"]:g}% dos registros',yaxis='Tempo por consulta (ms)',height=370)
    fig.update_yaxes(type='log',range=[np.log10(min(r['sem_indice_mediana_ms'],r['com_indice_mediana_ms'])/2),
                                   np.log10(max(r['sem_indice_mediana_ms'],r['com_indice_mediana_ms'])*2)])
    fig.update_layout(showlegend=False)
    return fig


def write_sessions(df:pd.DataFrame):
    df=df[df.tipo=='insercao']
    fig=go.Figure()
    for r in df.itertuples():
        fig.add_trace(go.Scatter(x=[r.sem_indice_ms,r.com_indice_ms],y=[r.sessao]*2,mode='lines',
            line=dict(color='#bdcbd6',width=2),hoverinfo='skip',showlegend=False))
    for key,label,c in [('sem_indice_ms','Sem índice',COLOR_NO),('com_indice_ms','Com índice',COLOR_LOSS)]:
        fig.add_trace(go.Scatter(x=df[key],y=df.sessao,mode='markers',name=label,marker=dict(size=11,color=c),
            hovertemplate=label+': %{x:.4f} ms<br>Sessão %{y}<extra></extra>'))
    fig=layout(fig,'Inserções: comparação pareada','Tempo por lote de 150 registros (ms)','Sessão')
    fig.update_yaxes(autorange='reversed',dtick=1)
    return fig


def storage_chart(before_kib:float,additional_kib:float):
    fig=go.Figure()
    fig.add_bar(y=['Sem índice','Com índice'],x=[before_kib,before_kib],orientation='h',
        name='Tabelas e estrutura anterior',marker_color=COLOR_NO)
    fig.add_bar(y=['Sem índice','Com índice'],x=[0,additional_kib],orientation='h',
        name='Índice adicional',marker_color=COLOR_LOSS,
        text=['',f'+{additional_kib:,.0f} KiB'.replace(',','.')],textposition='outside')
    fig=layout(fig,'Espaço do índice','Tamanho do arquivo SQLite (KiB)',height=310)
    fig.update_layout(barmode='stack');fig.update_yaxes(autorange='reversed',showgrid=False)
    return fig


def break_even_plot(result:dict):
    fig=go.Figure()
    vals=[result['ganho_leituras_ms']/1000,-result['custo_escritas_ms']/1000,result['saldo_ms']/1000]
    fig.add_bar(x=['Tempo economizado<br>nas leituras','Tempo adicional<br>nas inserções','Saldo estimado'],y=vals,
        marker_color=[COLOR_YES,COLOR_LOSS,COLOR_YES if vals[-1]>0 else COLOR_LOSS],
        text=[f'{v:,.2f} s'.replace(',','_').replace('.',',').replace('_','.') for v in vals],textposition='outside')
    fig=layout(fig,'Simulação linear de custo operacional',yaxis='Tempo estimado (segundos)',height=350)
    fig.add_hline(y=0,line_color=COLOR_TEXT,line_width=1)
    return fig
