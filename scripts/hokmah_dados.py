"""Funções comuns: ler/gravar dados/indice.json e transformar passagens em ligações."""
import json, os, re

import regras_titulo as R

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDICE = os.path.join(RAIZ, 'dados', 'indice.json')
IGNORADOS = os.path.join(RAIZ, 'dados', 'ignorados.json')
CANAL = 'https://www.youtube.com/@igrejacongregacionalscc'


def carregar_indice():
    with open(INDICE, encoding='utf-8') as f:
        return json.load(f)


def gravar_indice(d):
    with open(INDICE, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))


def carregar_ignorados():
    try:
        with open(IGNORADOS, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def gravar_ignorados(ig):
    with open(IGNORADOS, 'w', encoding='utf-8') as f:
        json.dump(ig, f, ensure_ascii=False, indent=0, sort_keys=True)


def data_do_titulo(titulo):
    """Só datas com barra (dd/mm/aaaa), para não confundir com '8.1-11'."""
    m = re.search(r'\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b', titulo)
    if not m:
        return ''
    d, mo, y = (int(x) for x in m.groups())
    if y < 100:
        y += 2000
    if not (1 <= d <= 31 and 1 <= mo <= 12 and 2000 <= y <= 2100):
        return ''
    return f'{y:04d}-{mo:02d}-{d:02d}'


def pregador(titulo):
    nome, _ = R.find_preacher(titulo)
    if re.search(r'gabriel', R.strip(nome or '')):
        nome = 'Rev. Gabriel'
    return nome


def ler_passagens(texto):
    """Lista de refs estruturadas a partir de um texto livre (título ou resposta)."""
    return R.find_refs(texto)


def formatar(refs):
    return '; '.join(R.fmt(r) for r in refs)


def ligacoes_de(refs, livros):
    """Converte refs em [(slug, cap, v_ini, cap_fim, v_fim)] validando contra o nº de versos.
    Devolve (ligacoes, problemas)."""
    por_nome = {R.strip(b['nome']): b for b in livros}
    out, prob = [], []
    for r in refs:
        b = por_nome.get(R.strip(r['livro']))
        if not b:
            prob.append(f"livro desconhecido: {r['livro']}")
            continue
        vs = b['versos']
        c1, c2 = r['cap'], r['cap_fim'] or r['cap']
        if not (1 <= c1 <= len(vs)) or not (c1 <= c2 <= len(vs)):
            prob.append(f"{R.fmt(r)}: {b['nome']} tem {len(vs)} capítulos")
            continue
        v1 = r['v_ini'] or 1
        v2 = r['v_fim'] or (r['v_ini'] if (r['v_ini'] and c2 == c1) else vs[c2 - 1])
        if v1 > vs[c1 - 1] or v2 > vs[c2 - 1]:
            prob.append(f"{R.fmt(r)}: versículo fora do capítulo")
            continue
        out.append((b['slug'], c1, v1, c2, v2))
    return out, prob


def inserir_pregacao(d, preg, ligs):
    """Insere a pregação no topo da lista (mais recente primeiro) e ajusta as ligações."""
    d['pregacoes'].insert(0, preg)
    for slug, L in d['ligacoes'].items():
        for l in L:
            l[0] += 1
    for slug, c1, v1, c2, v2 in ligs:
        d['ligacoes'].setdefault(slug, []).append([0, c1, v1, c2, v2])
        d['ligacoes'][slug].sort(key=lambda l: (l[0], l[1], l[2]))
    contar(d)


def contar(d):
    for b in d['livros']:
        b['n_pregacoes'] = len({l[0] for l in d['ligacoes'].get(b['slug'], [])})
