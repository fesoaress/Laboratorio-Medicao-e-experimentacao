#!/usr/bin/env python3
"""Figuras legíveis para o relatório Lab05 (cada gráfico responde a uma RQ)."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import json

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'dados'; OUT=ROOT/'graficos';OUT.mkdir(exist_ok=True)
BLU='#224B76';GREEN='#11857B';ORANGE='#CF653E';BLACK='#203248';GRAY='#63758A'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':17,
    'axes.labelsize':11,'figure.facecolor':'white','axes.facecolor':'white',
    'savefig.facecolor':'white','axes.spines.top':False,'axes.spines.right':False})

def save(fig,name):
    fig.savefig(OUT/name,dpi=210,bbox_inches='tight',pad_inches=.24)
    fig.savefig((OUT/name).with_suffix('.svg'),bbox_inches='tight',pad_inches=.24)
    plt.close(fig)

def ax_title(ax,title,subtitle):
    ax.set_title(title,loc='left',pad=25,weight='bold',color=BLACK)
    ax.text(0,1.04,subtitle,transform=ax.transAxes,color=GRAY,fontsize=10,va='bottom')

# 1: pontos pareados, nunca oculta o tratamento de menor latência
old=pd.read_csv(DATA/'resumo_sessoes.csv')
fig,ax=plt.subplots(figsize=(10,5.4))
y=np.arange(1,len(old)+1)
for yy,x1,x2 in zip(y,old['sem_indice'],old['com_indice']):
    ax.plot([x2,x1],[yy,yy],color='#CAD5DD',lw=2,zorder=1)
ax.scatter(old['sem_indice'],y,color=BLU,s=52,label='Sem índice',zorder=2)
ax.scatter(old['com_indice'],y,color=GREEN,s=52,label='Com índice',zorder=2)
ax.set_xscale('log');ax.set_yticks(y);ax.invert_yaxis()
ax.set_xlabel('Tempo por consulta (ms, escala logarítmica)');ax.set_ylabel('Sessão de medição')
ax_title(ax,'RQ1 · Busca pontual: comparação pareada','As linhas ligam os dois tratamentos da mesma sessão. 60 mil registros; 10 sessões em 21/11.')
ax.legend(frameon=False,ncol=2,loc='lower center',bbox_to_anchor=(.5,-.23))
ax.grid(axis='x',which='both',color='#E7ECF0',alpha=.8)
fig.subplots_adjust(left=.12,right=.96,top=.83,bottom=.22)
save(fig,'01_busca_pontual_pareada.png')

# 2: aceleração e IC bootstrap sobre sessões, escala y log: 1x é o limiar
ext=json.loads((DATA/'analise_extensao.json').read_text())
rg=pd.DataFrame(ext['intervalos']).sort_values('seletividade_pct')
x=rg['seletividade_pct'].to_numpy(float); y=rg['razao_mediana_blocos'].to_numpy(float)
low=np.array([v[0] for v in rg['ic95_razao_medianas_sessoes']]); high=np.array([v[1] for v in rg['ic95_razao_medianas_sessoes']]);
fig,ax=plt.subplots(figsize=(10,5.6))
ax.axhline(1,color=BLACK,ls='--',lw=1.4,alpha=.7,label='Equivalência descritiva: 1×')
ax.plot(x,y,ls='-',color=GRAY,lw=1.5,zorder=1)
for xx,yy,lo,hi in zip(x,y,low,high):
    c=GREEN if yy>1 else ORANGE
    ax.vlines(xx,lo,hi,color=c,lw=4,alpha=.28,zorder=2)
    ax.scatter(xx,yy,s=90,color=c,zorder=3)
    ax.annotate(f'{yy:.1f}×'.replace('.',','),xy=(xx,yy),xytext=(5,14 if yy>1 else -22),textcoords='offset points',fontsize=11,color=c,weight='bold')
ax.set_xscale('log');ax.set_yscale('log');ax.set_xticks(x,[f'{z:g}%'.replace('.',',') for z in x]);
ax.set_xlabel('Parcela da tabela consultada (%)');ax.set_ylabel('Aceleração: tempo sem / com índice (×)')
ax_title(ax,'RQ2 · O índice compensa em todos os intervalos?','Acima de 1×: índice ajuda. Abaixo de 1×: índice atrapalha. Traços: IC bootstrap local de 95%.')
ax.grid(axis='y',which='both',alpha=.2); ax.set_ylim(.1,130);ax.set_xlim(.07,150)
fig.subplots_adjust(left=.12,right=.94,top=.82,bottom=.14)
save(fig,'02_intervalos_aceleracao.png')

# 3: comparação por grupo log em ms: duas séries exibidas em todos os intervalos
fig,ax=plt.subplots(figsize=(10,5.0))
ind=np.arange(len(rg));w=.36
ax.bar(ind-w/2,rg['sem_indice_mediana_ms'],width=w,color=BLU,label='Sem índice')
ax.bar(ind+w/2,rg['com_indice_mediana_ms'],width=w,color=GREEN,label='Com índice')
ax.set_yscale('log');ax.set_xticks(ind,[f'{v:g}%'.replace('.',',') for v in x]);ax.set_xlabel('Parcela dos registros consultada (%)')
ax.set_ylabel('Latência mediana (ms; eixo logarítmico)')
ax_title(ax,'RQ2 · Latência por seletividade','Agregação SUM(LENGTH(valor)), com os mesmos intervalos SQL nos dois tratamentos.')
ax.legend(frameon=False,ncol=2);ax.grid(axis='y',which='both',alpha=.15);ax.set_axisbelow(True)
fig.subplots_adjust(left=.12,right=.96,top=.82,bottom=.15)
save(fig,'03_intervalos_latencia.png')

# 4: custo da escrita; custo por lote e diferença por sessão
wrs=pd.read_csv(DATA/'resumo_sessoes_extensao.csv');wrs=wrs[wrs.tipo=='insercao'];wr=ext['insercoes']
fig,ax=plt.subplots(figsize=(9.5,5.2));yy=wrs['sessao'].astype(int)
for _,r in wrs.iterrows():
    ax.plot([r.sem_indice_ms,r.com_indice_ms],[r.sessao,r.sessao],color='#CAD5DD',lw=2,zorder=1)
ax.scatter(wrs['sem_indice_ms'],yy,color=BLU,s=60,label='Sem índice',zorder=2)
ax.scatter(wrs['com_indice_ms'],yy,color=ORANGE,s=60,label='Com índice',zorder=2)
ax.set_yticks(yy);ax.invert_yaxis();ax.set_xlabel('Tempo mediano por lote (ms)');ax.set_ylabel('Sessão')
ax_title(ax,'RQ3 · Custo adicional de manter o índice','Cada lote: 150 INSERTs + COMMIT. Dez sessões com pares de tratamentos.')
ax.legend(frameon=False,ncol=2);ax.grid(axis='x',alpha=.17)
fig.subplots_adjust(left=.12,right=.96,top=.82,bottom=.16)
save(fig,'04_insercoes_pareadas.png')

# 5: barra horizontal empilhada: base + índice, sem esconder a parcela
meta=json.loads((DATA/'metadados.json').read_text());base=meta['pages_before']*meta['page_size_bytes']/1024;extra=meta['extra_index_bytes']/1024
fig,ax=plt.subplots(figsize=(9.6,3.9))
ax.barh(['Banco original'],[base],color=BLU,height=.34)
ax.barh(['Após criar índice'],[base],color=BLU,height=.34,label='Estrutura anterior')
ax.barh(['Após criar índice'],[extra],left=[base],color=ORANGE,height=.34,label='Espaço adicional do índice')
ax.invert_yaxis();ax.set_xlim(0,(base+extra)*1.18)
ax.text(base+extra+60,1,f'+{extra:.0f} KiB',va='center',weight='bold',color=ORANGE)
ax.set_xlabel('Espaço do arquivo SQLite (KiB)')
ax_title(ax,'RQ4 · Quanto espaço ocupa o índice?','Antes: 4.404 KiB • Após: 5.048 KiB • acréscimo medido de 644 KiB.')
ax.legend(frameon=False,loc='lower center',ncol=2,bbox_to_anchor=(.48,-.43))
ax.grid(axis='x',alpha=.12);ax.set_axisbelow(True)
fig.subplots_adjust(left=.18,right=.98,top=.73,bottom=.23)
save(fig,'05_armazenamento.png')

print('Gráficos gerados:')
for f in OUT.glob('*.png'): print(f.name,f.stat().st_size)

# 6: ilustrar o mecanismo; o texto corresponde ao EXPLAIN QUERY PLAN real
fig,ax=plt.subplots(figsize=(10,3.9));ax.axis('off')
from matplotlib.patches import FancyBboxPatch
for x0,c,title,subtitle,plan in [(.05,BLU,'Sem índice','Varredura da tabela','SCAN pedidos_sem'),(.53,GREEN,'Com índice','Busca guiada por B-tree','SEARCH ... USING INDEX')]:
    ax.add_patch(FancyBboxPatch((x0,.20),.42,.58,boxstyle='round,pad=0.02',
        edgecolor=c,facecolor='#f6f9fc',linewidth=2,transform=ax.transAxes))
    ax.text(x0+.21,.65,title,ha='center',weight='bold',size=18,color=c,transform=ax.transAxes)
    ax.text(x0+.21,.48,subtitle,ha='center',color=BLACK,size=12,transform=ax.transAxes)
    ax.text(x0+.21,.34,plan,ha='center',family='monospace',color=c,size=11,transform=ax.transAxes)
ax.text(.5,.92,'RQ5 · Como a presença do índice altera o plano SQL?',ha='center',weight='bold',size=17,color=BLACK,transform=ax.transAxes)
ax.text(.5,.08,'Evidência: EXPLAIN QUERY PLAN para SELECT valor WHERE chave = ?',ha='center',size=11,color=GRAY,transform=ax.transAxes)
save(fig,'06_plano_execucao.png')
