#!/usr/bin/env python3
"""Analise da extensao; sessoes como unidade inferencial, em separado da campanha original."""
from __future__ import annotations
import json
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from scipy.stats import binomtest


def conf_interval_ratio(arr: np.ndarray, seed: int) -> list[float]:
    """Bootstrap de sessões para razão de medianas (SEM/COM)."""
    a=np.asarray(arr,dtype=float)
    if len(a)<2: return [float('nan'),float('nan')]
    rng=np.random.default_rng(seed)
    ix=rng.integers(0,len(a),size=(20000,len(a)))
    med=np.median(a[ix],axis=1)
    return [float(v) for v in np.quantile(med[:,0]/med[:,1],[.025,.975])]


def signtest(values):
    v=np.asarray(values,dtype=float)
    positives=int(np.sum(v>0));negatives=int(np.sum(v<0))
    return {"sessoes_favoraveis":positives,"sessoes_contrarias":negatives,
            "p_unilateral":float(binomtest(positives,positives+negatives,0.5,alternative="greater").pvalue) if positives+negatives else 1.0}


def analyze_ranges(root:Path):
    df=pd.read_csv(root/'dados'/'medicoes_intervalos.csv')
    meta=json.loads((root/'dados'/'metadados_extensao.json').read_text())
    assert set(df.tratamento)=={'sem_indice','com_indice'}
    assert df.shape[0]==meta['n_linhas_intervalos']
    assert not df.isna().any().any() and (df.tempo_por_consulta_ms>0).all()
    key=['seletividade_pct','sessao','bloco']
    assert not df.duplicated(key+['tratamento']).any()
    assert df.groupby(key).tratamento.nunique().eq(2).all()
    assert df.groupby(key).digest_chaves.nunique().eq(1).all()
    # Pares de consultas sobre as mesmas chaves, mesma largura.
    summary=[];session=[]
    for i,pct in enumerate(sorted(df.seletividade_pct.unique())):
        g=df[df.seletividade_pct==pct]
        pivot=g.pivot(index=['sessao','bloco'],columns='tratamento',values='tempo_por_consulta_ms')
        per_session=pivot.groupby(level='sessao').median()
        per_session['ganho_ms']=per_session.sem_indice-per_session.com_indice
        per_session['razao_aceleracao']=per_session.sem_indice/per_session.com_indice
        for s,r in per_session.iterrows():
            session.append({'tipo':'intervalo','seletividade_pct':float(pct),'sessao':int(s),
                'sem_indice_ms':float(r.sem_indice),'com_indice_ms':float(r.com_indice),
                'ganho_ms':float(r.ganho_ms),'razao_aceleracao':float(r.razao_aceleracao)})
        a=float(g[g.tratamento=='sem_indice'].tempo_por_consulta_ms.median())
        b=float(g[g.tratamento=='com_indice'].tempo_por_consulta_ms.median())
        test=signtest(per_session.ganho_ms)
        summary.append({'seletividade_pct':float(pct),'linhas_intervalo':int(g.registros_intervalo.iloc[0]),
            'n_sessoes':int(len(per_session)),'n_pares_blocos':int(len(pivot)),
            'consultas_por_tratamento':int(g[g.tratamento=='sem_indice'].consultas.sum()),
            'sem_indice_mediana_ms':a,'com_indice_mediana_ms':b,
            'razao_mediana_blocos':a/b,'reducao_latencia_pct':100*(1-b/a),
            'mediana_razoes_sessoes':float(per_session.razao_aceleracao.median()),
            'ic95_razao_medianas_sessoes':conf_interval_ratio(per_session[['sem_indice','com_indice']].to_numpy(),20261128+i),
            'teste':'teste exato unilateral dos sinais em 10 sessões; H1: sem índice mais lento',**test})
    return summary,session


def analyze_writes(root:Path):
    df=pd.read_csv(root/'dados'/'medicoes_insercoes.csv')
    meta=json.loads((root/'dados'/'metadados_extensao.json').read_text())
    assert set(df.tratamento)=={'sem_indice','com_indice'}
    assert df.shape[0]==meta['n_linhas_insercoes']
    assert not df.isna().any().any() and (df.tempo_lote_ms>0).all()
    assert not df.duplicated(['sessao','bloco','tratamento']).any()
    assert df.groupby(['sessao','bloco']).tratamento.nunique().eq(2).all()
    pivot=df.pivot(index=['sessao','bloco'],columns='tratamento',values='tempo_lote_ms')
    bysess=pivot.groupby(level='sessao').median()
    bysess['custo_extra_ms']=bysess.com_indice-bysess.sem_indice
    per=[]
    for s,r in bysess.iterrows():
        per.append({'tipo':'insercao','seletividade_pct':None,'sessao':int(s),
            'sem_indice_ms':float(r.sem_indice),'com_indice_ms':float(r.com_indice),
            'ganho_ms':float(-r.custo_extra_ms),'razao_aceleracao':float(r.sem_indice/r.com_indice)})
    sem=float(df[df.tratamento=='sem_indice'].tempo_lote_ms.median())
    com=float(df[df.tratamento=='com_indice'].tempo_lote_ms.median())
    boot=conf_interval_ratio(bysess[['sem_indice','com_indice']].to_numpy(),20261129)
    item={'n_sessoes':int(len(bysess)),'n_pares_blocos':int(len(pivot)),
          'linhas_por_lote':int(meta['insert_batch']),
          'total_insercoes_por_tratamento':int(df[df.tratamento=='sem_indice'].linhas_inseridas.sum()),
          'sem_indice_mediana_lote_ms':sem,'com_indice_mediana_lote_ms':com,
          'sobrecusto_pct':100*(com/sem-1),
          'sobrecusto_por_linha_ms_estimado':(com-sem)/meta['insert_batch'],
          'razao_sem_sobre_com':sem/com,
          'ic95_razao_sem_sobre_com_sessoes':boot,
          'teste':'teste exato unilateral dos sinais em 10 sessões; H1: lotes com índice mais lentos',
          **signtest(bysess.custo_extra_ms)}
    return item,per


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]); a=p.parse_args()
    summary,rs=analyze_ranges(a.root)
    writes,ws=analyze_writes(a.root)
    data={'proveniencia':'campanha independente 28/11/2026, SQLite real em Linux e dados sintéticos',
        'alpha_exploratorio':0.05,
        'avisos':[
         'Comparações por intervalo são exploratórias e múltiplas; p-valores não têm ajuste por multiplicidade.',
         'Sessões do mesmo host não garantem independência estatística; os intervalos descrevem variação local.',
         'O resultado histórico de busca pontual é de outra campanha; não combinar níveis absolutos para um mesmo cenário de SLA.',
         'Medidas de inserção são por lote com BEGIN/COMMIT; a diferença por linha é uma média derivada e não uma medição unitária de INSERT.',
         'A seletividade é a porcentagem de chaves numéricas selecionadas; valores são retornados agregados em SQL.'
        ],'intervalos':summary,'insercoes':writes}
    (a.root/'dados'/'analise_extensao.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    pd.DataFrame(rs+ws).to_csv(a.root/'dados'/'resumo_sessoes_extensao.csv',index=False,float_format='%.9f')
    print(json.dumps(data,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
