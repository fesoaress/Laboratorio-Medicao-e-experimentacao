#!/usr/bin/env python3
"""LAB05 - SQLite com e sem indice: experimento local, replicavel.

Requer apenas Python 3.9+ com sqlite3. Nao usa rede nem dados pessoais.

Exemplo:
    python codigo/experimento_sqlite.py --outdir dados

Os resultados representam apenas o ambiente local de execucao.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import random
import sqlite3
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ARMS = ('sem_indice', 'com_indice')
SQL = {
    'sem_indice': 'SELECT valor FROM pedidos_sem WHERE chave = ?',
    'com_indice': 'SELECT valor FROM pedidos_com WHERE chave = ?',
}


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rows', type=int, default=60000)
    p.add_argument('--sessions', type=int, default=10)
    p.add_argument('--blocks-per-session', type=int, default=8)
    p.add_argument('--queries', type=int, default=50)
    p.add_argument('--seed', type=int, default=20261121)
    p.add_argument('--outdir', type=Path, default=Path('dados'))
    a = p.parse_args()
    if min(a.rows, a.sessions, a.blocks_per_session, a.queries) < 1 or a.queries > a.rows:
        p.error('rows, sessions, blocks e queries positivos; queries <= rows')
    return a


def write_csv(path, rows, fieldnames):
    with path.open('w', newline='', encoding='utf-8') as out:
        writer = csv.DictWriter(out, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_database(db, n, rng):
    if db.exists():
        db.unlink()
    conn = sqlite3.connect(db)
    conn.execute('PRAGMA automatic_index = OFF')
    conn.execute('PRAGMA cache_size = -2048')  # 2 MiB aprox.
    conn.execute('PRAGMA temp_store = MEMORY')
    conn.execute('PRAGMA journal_mode = DELETE')
    conn.execute('CREATE TABLE pedidos_sem (id INTEGER PRIMARY KEY, chave INTEGER NOT NULL, valor TEXT NOT NULL)')
    keys = list(range(1, n + 1))
    rng.shuffle(keys)
    conn.executemany('INSERT INTO pedidos_sem VALUES (?, ?, ?)',
                     ((i + 1, keys[i], f'pedido_sintetico_{i+1:08d}') for i in range(n)))
    conn.execute('CREATE TABLE pedidos_com (id INTEGER PRIMARY KEY, chave INTEGER NOT NULL, valor TEXT NOT NULL)')
    conn.execute('INSERT INTO pedidos_com SELECT * FROM pedidos_sem')
    conn.commit()
    pages_before = conn.execute('PRAGMA page_count').fetchone()[0]
    page_size = conn.execute('PRAGMA page_size').fetchone()[0]
    conn.execute('CREATE INDEX idx_chave_pedidos_com ON pedidos_com(chave)')
    conn.commit()
    pages_after = conn.execute('PRAGMA page_count').fetchone()[0]
    extra_bytes = (pages_after - pages_before) * page_size

    # Invariantes de integridade dos dados: mesmo conteudo, mesmas chaves.
    assert conn.execute('SELECT COUNT(*) FROM pedidos_sem').fetchone()[0] == n
    assert conn.execute('SELECT COUNT(*) FROM pedidos_com').fetchone()[0] == n
    unequal = conn.execute('''SELECT COUNT(*) FROM pedidos_sem s JOIN pedidos_com c ON s.id=c.id
                              WHERE s.chave!=c.chave OR s.valor!=c.valor''').fetchone()[0]
    assert unequal == 0
    plans = {arm: [r[3] for r in conn.execute('EXPLAIN QUERY PLAN ' + SQL[arm], (1,))]
             for arm in ARMS}
    assert any('SCAN pedidos_sem' in x for x in plans['sem_indice']), plans
    assert any('SEARCH pedidos_com USING INDEX idx_chave_pedidos_com' in x for x in plans['com_indice']), plans
    conn.close()
    return {'planos': plans, 'page_size_bytes': page_size, 'pages_before': pages_before,
            'pages_after': pages_after, 'extra_index_bytes': extra_bytes}


def measure(db, n, sessions, blocks, queries, rng):
    rows = []
    for sess in range(1, sessions + 1):
        # Reabre conexao a cada sessao; cada bloco pareia as mesmas chaves.
        conn = sqlite3.connect(db)
        conn.execute('PRAGMA automatic_index=OFF')
        conn.execute('PRAGMA cache_size=-2048')
        conn.execute('PRAGMA temp_store=MEMORY')
        cursors = {a: conn.cursor() for a in ARMS}
        # Aquecimento fora da janela de medicao.
        warm = rng.sample(range(1, n+1), min(n, 40))
        for arm in ARMS:
            for key in warm:
                assert cursors[arm].execute(SQL[arm], (key,)).fetchone() is not None
        for block in range(1, blocks+1):
            keys = rng.sample(range(1, n+1), queries)
            # Ordem equilibrada por sessao: metade A-B, metade B-A (exceto bloco impar).
            first = ARMS[(block + sess) % 2]
            order = [first, ARMS[1-ARMS.index(first)]]
            for pos, arm in enumerate(order, 1):
                start = time.perf_counter_ns()
                for key in keys:
                    v = cursors[arm].execute(SQL[arm], (key,)).fetchone()
                    assert v is not None
                total_ms = (time.perf_counter_ns() - start) / 1_000_000.0
                rows.append({
                    'sessao': sess, 'bloco': block, 'ordem_na_dupla': pos,
                    'tratamento': arm, 'consultas': queries,
                    'tempo_total_ms': round(total_ms, 8),
                    'tempo_por_consulta_ms': round(total_ms / queries, 9),
                })
        conn.close()
        print(f'Sessao {sess}/{sessions} concluida.', flush=True)
    assert len(rows) == sessions * blocks * 2
    return rows


def main():
    a = parse_args()
    out = a.outdir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat(timespec='seconds')
    rng = random.Random(a.seed)
    db = out / 'sqlite_experimento.db'
    info = build_database(db, a.rows, rng)
    rows = measure(db, a.rows, a.sessions, a.blocks_per_session, a.queries, rng)
    filename = out / 'medicoes_blocos.csv'
    write_csv(filename, rows,
              ['sessao','bloco','ordem_na_dupla','tratamento','consultas','tempo_total_ms','tempo_por_consulta_ms'])
    data = {}
    by = {t: [r['tempo_por_consulta_ms'] for r in rows if r['tratamento'] == t] for t in ARMS}
    for t in ARMS:
        data[t] = {'mediana_bloco_ms': statistics.median(by[t]),
                   'media_bloco_ms': statistics.mean(by[t]),
                   'min_bloco_ms': min(by[t]), 'max_bloco_ms': max(by[t])}
    info.update({
        'tipo': 'experimento local controlado com dados sinteticos; nao e benchmark em producao',
        'data_inicio_utc': started,
        'data_fim_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'seed': a.seed, 'sqlite_version': sqlite3.sqlite_version,
        'python': platform.python_version(), 'sistema': platform.platform(),
        'maquina': platform.machine(), 'processador': platform.processor(),
        'cpu_count_logico': os.cpu_count(),
        'rows_per_table': a.rows, 'sessions': a.sessions,
        'blocks_per_session': a.blocks_per_session, 'queries_per_block': a.queries,
        'n_queries_per_treatment': a.sessions*a.blocks_per_session*a.queries,
        'PRAGMA': {'automatic_index':'OFF','cache_size':'-2048 KiB','temp_store':'MEMORY'},
        'resumo_blocos': data,
        'sha256_medicoes_csv': hashlib.sha256(filename.read_bytes()).hexdigest(),
        'observacao': 'resultados dependem de cache, carga, versao, hardware e consulta; somente conclusoes locais'
    })
    (out / 'metadados.json').write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'sqlite': sqlite3.sqlite_version, 'sessions': a.sessions,
                      'n_block_pairs': a.sessions*a.blocks_per_session,
                      'mediana_ms': {k: round(v['mediana_bloco_ms'],6) for k,v in data.items()},
                      'extra_index_bytes': info['extra_index_bytes']}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
