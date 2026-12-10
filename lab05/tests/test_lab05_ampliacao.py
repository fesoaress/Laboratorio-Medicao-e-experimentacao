"""Testes do pacote de dados e do modelo de simulação."""
import sys
from pathlib import Path
import pandas as pd
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'dashboard'))
sys.path.insert(0,str(ROOT/'codigo'))
from core import read_bundle,calc_custo,scenario,range_tradeoff,write_sessions
from analise_extensao import analyze_ranges,analyze_writes

@pytest.fixture(scope='module')
def b():return read_bundle(ROOT)

def test_pareamento_historico(b):
    df=b['historico_bruto']
    assert len(df)==160
    assert df.groupby(['sessao','bloco']).tratamento.nunique().eq(2).all()
    assert b['resultado_historico']['n_blocos_pareados']==80

def test_integro_ampliacao(b):
    rd=b['intervalos_brutos'];wr=b['insercoes_brutas']
    assert len(rd)==600 and len(wr)==160
    assert rd.groupby(['seletividade_pct','sessao','bloco']).tratamento.nunique().eq(2).all()
    assert rd.groupby(['seletividade_pct','sessao','bloco']).digest_chaves.nunique().eq(1).all()
    assert wr.groupby(['sessao','bloco']).tratamento.nunique().eq(2).all()
    assert (rd.tempo_por_consulta_ms>0).all() and (wr.tempo_lote_ms>0).all()

def test_analise_reprodutivel(b):
    rs,ss=analyze_ranges(ROOT);write,_=analyze_writes(ROOT)
    assert len(rs)==5 and len(ss)==50
    for a,ref in zip(rs,b['resultado_extensao']['intervalos']):
        assert a['razao_mediana_blocos']==pytest.approx(ref['razao_mediana_blocos'],rel=1e-12)
        assert a['p_unilateral']==pytest.approx(ref['p_unilateral'])
    assert write['sobrecusto_pct']==pytest.approx(b['resultado_extensao']['insercoes']['sobrecusto_pct'])

def test_conclusoes_sao_limitadas(b):
    a=b['resultado_extensao']
    assert scenario(a,.1)['razao_mediana_blocos']>50
    assert scenario(a,1)['razao_mediana_blocos']>5
    assert scenario(a,10)['p_unilateral']>.05
    assert scenario(a,50)['razao_mediana_blocos']<1
    assert scenario(a,100)['razao_mediana_blocos']<1
    assert a['insercoes']['sobrecusto_pct']>0

def test_simulador(b):
    a=b['resultado_extensao']
    z=calc_custo(a,1,10000,3000)
    assert z['saldo_ms']==pytest.approx(z['ganho_leituras_ms']-z['custo_escritas_ms'])
    z2=calc_custo(a,100,10000,3000)
    assert z2['saldo_ms']<0
    z3=calc_custo(a,1,0,0)
    assert z3['saldo_ms']==0
    with pytest.raises(ValueError):calc_custo(a,1,-10,0)

def test_graficos_e_plots(b):
    for i in range(1,7):
        assert any((ROOT/'graficos').glob(f'{i:02}_*.png')) or any((ROOT/'graficos').glob(f'{i:02}_*.svg'))
    assert len(range_tradeoff(b['resultado_extensao']).data)>=1
    assert len(write_sessions(b['extensao']).data)>=2

def test_relatorio_respeita_template():
    from docx import Document
    doc=Document(ROOT/'documentos'/'Relatorio_Lab05_Ampliado_Modelo_Professor.docx')
    h=[p.text for p in doc.paragraphs if p.style.name=='Heading 1']
    assert h==['1. Introdução','2. Contexto','3. Metodologia','4. Resultados','5. Conclusão','6. Referências']
    assert len(doc.inline_shapes)==6
    assert len(doc.tables)>=7
