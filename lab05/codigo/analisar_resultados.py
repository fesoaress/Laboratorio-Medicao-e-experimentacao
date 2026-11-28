#!/usr/bin/env python3
"""LAB05 - Analise independente da coleta local, usando sessao como unidade inferencial.

Requisitos: pandas, numpy, scipy, matplotlib.
Saidas: dados/analise.json, dados/resumo_sessoes.csv, graficos/*.png.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import binomtest
import matplotlib.pyplot as plt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    a = ap.parse_args()
    root=a.root
    src=root/'dados'/'medicoes_blocos.csv'
    meta=json.loads((root/'dados'/'metadados.json').read_text())
    data=pd.read_csv(src)
    n_session=int(meta['sessions']); n_blocks=int(meta['blocks_per_session'])
    arms={'sem_indice','com_indice'}
    assert len(data)==2*n_session*n_blocks
    assert set(data['tratamento'])==arms
    assert not data.isna().any().any()
    assert (data['tempo_por_consulta_ms']>0).all()
    assert set(data['consultas'])=={meta['queries_per_block']}
    assert data.groupby(['sessao','bloco'])['tratamento'].nunique().eq(2).all()
    assert data.duplicated(['sessao','bloco','tratamento']).sum()==0
    # Cada par usa as mesmas chaves geradas pelo script; tempos sao medios por bloco.
    paired=data.pivot(index=['sessao','bloco'],columns='tratamento',values='tempo_por_consulta_ms')
    assert len(paired)==n_session*n_blocks
    session=paired.groupby(level='sessao').median()
    session['diferenca_ms']=session['sem_indice']-session['com_indice']
    session['aceleracao_x']=session['sem_indice']/session['com_indice']
    session['reducao_pct']=100*(1-session['com_indice']/session['sem_indice'])
    session.to_csv(root/'dados'/'resumo_sessoes.csv',float_format='%.9f')
    positives=int((session['diferenca_ms']>0).sum()); negatives=int((session['diferenca_ms']<0).sum())
    n_effective=positives+negatives
    p_one=float(binomtest(positives,n_effective,0.5,alternative='greater').pvalue)
    # IC bootstrap percentil resampleando as SESSOES, evitando contar queries como replicas independentes.
    rng=np.random.default_rng(20261121)
    values=session[['sem_indice','com_indice']].to_numpy()
    n=len(values)
    ix=rng.integers(0,n,size=(20000,n))
    medians=np.median(values[ix],axis=1)
    diffs=medians[:,0]-medians[:,1]
    speed=medians[:,0]/medians[:,1]
    ci_diff=np.quantile(diffs,[.025,.975]).tolist()
    ci_speed=np.quantile(speed,[.025,.975]).tolist()
    no=float(np.median(data.loc[data.tratamento=='sem_indice','tempo_por_consulta_ms']))
    yes=float(np.median(data.loc[data.tratamento=='com_indice','tempo_por_consulta_ms']))
    diff=no-yes
    ratio=no/yes
    session_no=float(session['sem_indice'].median()); session_yes=float(session['com_indice'].median())
    outcome={
      'status':'analise de experimento local com dados sinteticos; nao extrapolar para producao',
      'unidade_descritiva':'bloco de 50 consultas',
      'unidade_inferencial':'sessao: mediana dos blocos pareados',
      'alpha':0.05,'hipotese_nula':'mediana da diferenca entre sessoes <= 0',
      'hipotese_alternativa':'mediana da diferenca entre sessoes > 0',
      'n_sessoes':n,'n_blocos_pareados':len(paired),
      'n_consultas_por_tratamento':int(meta['n_queries_per_treatment']),
      'mediana_blocos_sem_indice_ms':no,
      'mediana_blocos_com_indice_ms':yes,
      'diferenca_de_medianas_blocos_ms':diff,
      'aceleracao_razao_de_medianas_blocos':ratio,
      'reducao_latencia_pct':100*(1-yes/no),
      'mediana_sessoes_sem_indice_ms':session_no,
      'mediana_sessoes_com_indice_ms':session_yes,
      'mediana_diferenca_pareada_sessoes_ms':float(session['diferenca_ms'].median()),
      'mediana_aceleracao_pareada_sessoes_x':float(session['aceleracao_x'].median()),
      'n_sessoes_positivas':positives,'n_sessoes_negativas':negatives,
      'teste':'teste exato unilateral dos sinais, sobre diferencas de medianas por sessao',
      'p_valor_unilateral':p_one,
      'ic95_bootstrap_percentil_diferenca_razao_medianas_sessoes_ms':ci_diff,
      'ic95_bootstrap_percentil_aceleracao_razao_medianas_sessoes_x':ci_speed,
      'bootstrap_n':20000,'bootstrap_seed':20261121,
      'armazenamento_adicional_indice_bytes':int(meta['extra_index_bytes']),
      'armazenamento_adicional_indice_kib':meta['extra_index_bytes']/1024,
      'exemplo_10000_consultas_sem_indice_s':no*10000/1000,
      'exemplo_10000_consultas_com_indice_s':yes*10000/1000,
      'exemplo_10000_consultas_economia_s':diff*10000/1000,
      'limite_ci':'IC bootstrap apenas variabilidade entre as 10 sessoes consecutivas neste mesmo ambiente; nao inclui variabilidade de outros computadores ou workloads',
    }
    (root/'dados'/'analise.json').write_text(json.dumps(outcome,ensure_ascii=False,indent=2),encoding='utf-8')
    plt.rcParams.update({'font.size':11,'font.family':'DejaVu Sans','figure.dpi':160})
    fig,ax=plt.subplots(figsize=(9.8,4.1))
    colors=['#1F3756','#16857A']; names=['Sem índice','Com índice']
    bars=ax.barh(names,[no,yes],color=colors,height=.52)
    ax.invert_yaxis(); ax.set_xlim(0,no*1.32);ax.set_xlabel('Tempo mediano por consulta (ms)')
    ax.set_title('Consulta pontual | latência por bloco de 50 consultas',fontweight='bold',loc='left')
    for b,val in zip(bars,[no,yes]):
        ax.text(val+no*.02,b.get_y()+b.get_height()/2,f'{val:.4f} ms',va='center',fontsize=11,fontweight='bold')
    ax.spines[['right','top','left']].set_visible(False); ax.grid(axis='x',alpha=.17);ax.set_axisbelow(True)
    fig.tight_layout();fig.savefig(root/'graficos'/'01_latencia.png',bbox_inches='tight');plt.close(fig)

    fig,ax=plt.subplots(figsize=(9.8,4.1))
    ax.plot(session.index,session['aceleracao_x'],marker='o',linewidth=2.2,color='#16857A')
    ax.axhline(session['aceleracao_x'].median(),color='#1F3756',linestyle='--',label=f'Mediana: {session["aceleracao_x"].median():.1f}x')
    ax.set_xticks(session.index);ax.set_ylim(0,max(session['aceleracao_x'])*1.20)
    ax.set_xlabel('Sessão (nova conexão)');ax.set_ylabel('Aceleração: sem / com índice (vezes)')
    ax.set_title('Aceleração observada em 10 sessões de medição',fontweight='bold',loc='left')
    ax.grid(axis='y',alpha=.22);ax.legend(frameon=False);ax.spines[['right','top']].set_visible(False)
    fig.tight_layout();fig.savefig(root/'graficos'/'02_aceleracao_sessoes.png',bbox_inches='tight');plt.close(fig)

    fig,ax=plt.subplots(figsize=(9.8,4.1))
    bp=ax.boxplot([paired.sem_indice,paired.com_indice],tick_labels=['Sem índice','Com índice'],patch_artist=True,showfliers=True)
    for patch,col in zip(bp['boxes'],colors):patch.set_facecolor(col);patch.set_alpha(.75)
    ax.set_yscale('log');ax.set_ylabel('Tempo por consulta (ms) · escala logarítmica')
    ax.set_title('Distribuição das 80 médias de bloco por cenário',fontweight='bold',loc='left')
    ax.grid(axis='y',alpha=.2,which='both');ax.spines[['right','top']].set_visible(False)
    fig.tight_layout();fig.savefig(root/'graficos'/'03_distribuicao_blocos.png',bbox_inches='tight');plt.close(fig)

    print(json.dumps({k:outcome[k] for k in ('n_sessoes','n_blocos_pareados','aceleracao_razao_de_medianas_blocos','reducao_latencia_pct','p_valor_unilateral','ic95_bootstrap_percentil_aceleracao_razao_medianas_sessoes_x','armazenamento_adicional_indice_kib')},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
