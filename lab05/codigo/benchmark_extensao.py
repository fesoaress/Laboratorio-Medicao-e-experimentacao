#!/usr/bin/env python3
"""Extensao Lab05: consultas por intervalo e custos de insercao do SQLite.

Executa o SQLite real em ambiente local, usando dados SINTETICOS. Nunca faz
benchmark no servidor do Streamlit. Os dados da extensao NAO substituem a
coleta pontual historica de 21/11/2026 (outra campanha).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import random
import shutil
import sqlite3
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


WIDTH_PCT = (0.1, 1.0, 10.0, 50.0, 100.0)
READ_QUERIES = {0.1: 35, 1.0: 24, 10.0: 12, 50.0: 5, 100.0: 3}
READ_SQL = {
    "sem_indice": "SELECT SUM(LENGTH(valor)) FROM pedidos_sem WHERE chave BETWEEN ? AND ?",
    "com_indice": "SELECT SUM(LENGTH(valor)) FROM pedidos_com WHERE chave BETWEEN ? AND ?",
}
WRITE_SQL = {
    "sem_indice": "INSERT INTO pedidos_sem (id,chave,valor) VALUES (?,?,?)",
    "com_indice": "INSERT INTO pedidos_com (id,chave,valor) VALUES (?,?,?)",
}
TRATAMENTOS = ("sem_indice", "com_indice")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=int, default=60000)
    p.add_argument("--read-sessions", type=int, default=10)
    p.add_argument("--read-blocks", type=int, default=6)
    p.add_argument("--write-sessions", type=int, default=10)
    p.add_argument("--write-blocks", type=int, default=8)
    p.add_argument("--insert-batch", type=int, default=150)
    p.add_argument("--seed", type=int, default=20261128)
    p.add_argument("--outdir", type=Path, default=Path(__file__).resolve().parents[1]/"dados")
    p.add_argument("--keep-databases", action="store_true")
    a=p.parse_args()
    if min(a.rows,a.read_sessions,a.read_blocks,a.write_sessions,a.write_blocks,a.insert_batch)<1:
        p.error("Todos os tamanhos devem ser positivos")
    if a.rows<1000:p.error("Utilize ao menos 1000 registros")
    return a


def build_database(db:Path, n:int, rng:random.Random):
    """Constrói duas tabelas idênticas; índice secundário apenas no tratamento B."""
    if db.exists():db.unlink()
    con=sqlite3.connect(db)
    con.execute("PRAGMA automatic_index=OFF")
    con.execute("PRAGMA cache_size=-2048")
    con.execute("PRAGMA temp_store=MEMORY")
    con.execute("CREATE TABLE pedidos_sem(id INTEGER PRIMARY KEY,chave INTEGER NOT NULL,valor TEXT NOT NULL)")
    keys=list(range(1,n+1));rng.shuffle(keys)
    con.executemany("INSERT INTO pedidos_sem VALUES(?,?,?)",[(i+1,keys[i],f"pedido_sintetico_{i+1:08d}") for i in range(n)])
    con.execute("CREATE TABLE pedidos_com(id INTEGER PRIMARY KEY,chave INTEGER NOT NULL,valor TEXT NOT NULL)")
    con.execute("INSERT INTO pedidos_com SELECT * FROM pedidos_sem")
    con.commit()
    before=con.execute("PRAGMA page_count").fetchone()[0]
    page_size=con.execute("PRAGMA page_size").fetchone()[0]
    con.execute("CREATE INDEX idx_chave_pedidos_com ON pedidos_com(chave)")
    con.commit()
    after=con.execute("PRAGMA page_count").fetchone()[0]
    assert con.execute("SELECT COUNT(*) FROM pedidos_sem").fetchone()[0]==n
    assert con.execute("SELECT COUNT(*) FROM pedidos_com").fetchone()[0]==n
    mismatch=con.execute("SELECT COUNT(*) FROM pedidos_sem s JOIN pedidos_com c ON s.id=c.id WHERE s.chave<>c.chave OR s.valor<>c.valor").fetchone()[0]
    assert mismatch==0
    plans={t:[r[3] for r in con.execute("EXPLAIN QUERY PLAN SELECT valor FROM "+('pedidos_sem' if t=='sem_indice' else 'pedidos_com')+" WHERE chave=?",(1,))] for t in TRATAMENTOS}
    assert any('SCAN pedidos_sem' in x for x in plans['sem_indice'])
    assert any('USING INDEX idx_chave_pedidos_com' in x for x in plans['com_indice'])
    con.close()
    return {'planos':plans,'page_size_bytes':page_size,'pages_before':before,'pages_after':after,'extra_index_bytes':(after-before)*page_size}

def config(con):
    con.execute("PRAGMA automatic_index=OFF")
    con.execute("PRAGMA cache_size=-2048")
    con.execute("PRAGMA temp_store=MEMORY")
    con.execute("PRAGMA synchronous=FULL")
    return con


def to_csv(path, items, fields):
    with path.open("w",newline="",encoding="utf-8") as out:
        w=csv.DictWriter(out,fieldnames=fields);w.writeheader();w.writerows(items)


def run_ranges(db, n, rng, sessions, blocks):
    data=[]
    for s in range(1,sessions+1):
        conn=config(sqlite3.connect(db))
        cursors={t:conn.cursor() for t in TRATAMENTOS}
        # Aquecimento fora do tempo medido.
        for t in TRATAMENTOS:
            for k in rng.sample(range(1,n+1),min(n,30)):
                v=cursors[t].execute(READ_SQL[t],(k,k)).fetchone()[0]
                if v is None:raise ValueError("Busca de aquecimento sem registro")
        for b in range(1,blocks+1):
            options=list(WIDTH_PCT);rng.shuffle(options)
            for pct in options:
                width=max(1,round(n*pct/100))
                count=READ_QUERIES[pct]
                starts=[rng.randint(1,n-width+1) for _ in range(count)]
                digest=hashlib.sha256(','.join(str(k) for k in starts).encode()).hexdigest()
                first=TRATAMENTOS[(s+b+round(pct*10))%2]
                order=(first,TRATAMENTOS[1-TRATAMENTOS.index(first)])
                check={}
                for pos,t in enumerate(order,1):
                    checksum=0
                    begin=time.perf_counter_ns()
                    for lo in starts:
                        res=cursors[t].execute(READ_SQL[t],(lo,lo+width-1)).fetchone()[0]
                        if res is None:raise AssertionError(f"Empty range, scenario {pct}")
                        checksum+=res
                    elapsed_ms=(time.perf_counter_ns()-begin)/1e6
                    check[t]=checksum
                    data.append(dict(sessao=s,bloco=b,seletividade_pct=pct,
                        registros_intervalo=width,tratamento=t,ordem=pos,consultas=count,
                        tempo_total_ms=round(elapsed_ms,8),tempo_por_consulta_ms=round(elapsed_ms/count,9),
                        digest_chaves=digest))
                if check["sem_indice"]!=check["com_indice"]:
                    raise AssertionError(f"Resultados diferentes em intervalo pct {pct}")
        conn.close()
        print(f"Leitura: sessão {s}/{sessions}",flush=True)
    return data


def run_writes(base,n,out,rng,sessions,blocks,batch,keep):
    data=[]
    for s in range(1,sessions+1):
        path=out/f"_tmp_escrita_s{s:02}.sqlite"
        shutil.copyfile(base,path)  # mesmo estado inicial por sessao
        conn=config(sqlite3.connect(path))
        all_keys=list(range(n+1,n+blocks*batch+1))
        rng.shuffle(all_keys)
        for b in range(1,blocks+1):
            start_idx=(b-1)*batch
            values=[(n+start_idx+i+1,all_keys[start_idx+i],f"registro_adicional_{n+start_idx+i+1:08d}") for i in range(batch)]
            first=TRATAMENTOS[(s+b)%2]
            order=(first,TRATAMENTOS[1-TRATAMENTOS.index(first)])
            for pos,t in enumerate(order,1):
                start=time.perf_counter_ns()
                conn.execute("BEGIN IMMEDIATE")
                conn.executemany(WRITE_SQL[t],values)
                conn.commit()
                elapsed=(time.perf_counter_ns()-start)/1e6
                data.append(dict(sessao=s,bloco=b,tratamento=t,ordem=pos,
                    linhas_inseridas=batch,tempo_lote_ms=round(elapsed,8),
                    tempo_por_insercao_ms=round(elapsed/batch,9),
                    linhas_apos=n+b*batch))
            a=conn.execute("SELECT COUNT(*) FROM pedidos_sem").fetchone()[0]
            z=conn.execute("SELECT COUNT(*) FROM pedidos_com").fetchone()[0]
            assert a==z==n+b*batch,(a,z)
            for id_,key,val in values[::max(1,batch//4)]:
                a=conn.execute("SELECT valor FROM pedidos_sem WHERE id=?",(id_,)).fetchone()
                z=conn.execute("SELECT valor FROM pedidos_com WHERE id=?",(id_,)).fetchone()
                assert a==z==(val,)
        conn.close()
        if not keep:path.unlink()
        print(f"Escrita: sessão {s}/{sessions}",flush=True)
    return data


def main():
    a=parser();t0=time.monotonic();out=a.outdir.resolve();out.mkdir(parents=True,exist_ok=True)
    started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")
    rng=random.Random(a.seed)
    base=out/"_tmp_base_extensao.sqlite"
    base_info=build_database(base,a.rows,rng)
    con=config(sqlite3.connect(base))
    plans={}
    for pct in WIDTH_PCT:
        w=max(1,round(a.rows*pct/100)); plans[str(pct)]={}
        for t in TRATAMENTOS:
            plans[str(pct)][t]=[r[3] for r in con.execute("EXPLAIN QUERY PLAN "+READ_SQL[t],(1,w))]
    con.close()
    rows_r=run_ranges(base,a.rows,rng,a.read_sessions,a.read_blocks)
    rows_w=run_writes(base,a.rows,out,rng,a.write_sessions,a.write_blocks,a.insert_batch,a.keep_databases)
    f_r=out/"medicoes_intervalos.csv";f_w=out/"medicoes_insercoes.csv"
    to_csv(f_r,rows_r,["sessao","bloco","seletividade_pct","registros_intervalo","tratamento","ordem","consultas","tempo_total_ms","tempo_por_consulta_ms","digest_chaves"])
    to_csv(f_w,rows_w,["sessao","bloco","tratamento","ordem","linhas_inseridas","tempo_lote_ms","tempo_por_insercao_ms","linhas_apos"])
    meta={
      "tipo":"benchmark local controlado, dados sintéticos; não representam produção",
      "campanha":"Extensao 28/11/2026. Separada do experimento de 21/11/2026",
      "inicio_utc":started_utc,"fim_utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
      "sqlite_version":sqlite3.sqlite_version,"python":platform.python_version(),"sistema":platform.platform(),
      "cpu_count_logico":os.cpu_count(),"seed":a.seed,"n_registros_iniciais":a.rows,
      "read_sessions":a.read_sessions,"read_blocks":a.read_blocks,
      "write_sessions":a.write_sessions,"write_blocks":a.write_blocks,"insert_batch":a.insert_batch,
      "seletividades_pct":list(WIDTH_PCT),"consultas_intervalo_por_bloco":{str(k):v for k,v in READ_QUERIES.items()},
      "PRAGMA":{"automatic_index":"OFF","cache_size":"-2048 KiB","temp_store":"MEMORY","synchronous":"FULL"},
      "consulta":"SELECT SUM(LENGTH(valor)) WHERE chave BETWEEN ? AND ?",
      "escrita":"BEGIN IMMEDIATE; INSERT ... (n linhas); COMMIT;",
      "controle":"mesmos dados e parâmetros para os braços; ordem alternada; nova cópia do banco por sessão de escrita; resultados SQL checados",
      "metadados_base":base_info,"planos_intervalos":plans,
      "sha256_csv_intervalos":hashlib.sha256(f_r.read_bytes()).hexdigest(),
      "sha256_csv_insercoes":hashlib.sha256(f_w.read_bytes()).hexdigest(),
      "n_linhas_intervalos":len(rows_r),"n_linhas_insercoes":len(rows_w),
      "duracao_segundos_aproximada":round(time.monotonic()-t0,2),
      "validade":"Sessões sequenciais no mesmo host; cache, Python, SO e hardware podem alterar os valores; inferir por sessão, não por chamada SQL"
    }
    (out/"metadados_extensao.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding="utf-8")
    if not a.keep_databases:base.unlink()
    print(json.dumps({k:meta[k] for k in ("sqlite_version","n_linhas_intervalos","n_linhas_insercoes","duracao_segundos_aproximada")},ensure_ascii=False,indent=2))

if __name__=="__main__":main()
