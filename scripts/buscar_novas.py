"""Procura vídeos novos no canal e abre uma issue de revisão para cada um.

Roda no GitHub Actions (toda semana). Precisa de GITHUB_TOKEN e GITHUB_REPOSITORY.
Com --teste, só imprime o que faria, sem abrir issues.
"""
import json, os, re, subprocess, sys, urllib.request, xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hokmah_dados as H

ROTULO = 'nova-pregacao'
MIN_MINUTOS = 10
QUANTOS = int(os.environ.get('HOKMAH_QUANTOS', '30'))
UA = {'User-Agent': 'Mozilla/5.0 (hokmah-bot)', 'Accept-Language': 'pt-BR,pt;q=0.9'}


def http(url, metodo='GET', corpo=None):
    h = dict(UA)
    if 'api.github.com' in url:
        h.update({'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
                  'Accept': 'application/vnd.github+json'})
    data = None
    if corpo is not None:
        data = json.dumps(corpo).encode()
        h['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=h, method=metodo)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8')


def videos_ytdlp():
    """Últimas transmissões da aba Ao vivo (com duração)."""
    out = {}
    canal_id = ''
    for aba in ('streams', 'videos'):
        try:
            r = subprocess.run(['yt-dlp', '--flat-playlist', '-J', '--playlist-end', str(QUANTOS),
                                f'{H.CANAL}/{aba}'], capture_output=True, text=True, timeout=300)
            j = json.loads(r.stdout)
        except Exception as e:  # noqa: BLE001
            print(f'yt-dlp falhou em /{aba}: {e}', file=sys.stderr)
            continue
        canal_id = canal_id or j.get('channel_id') or ''
        for e in j.get('entries') or []:
            if not e or not e.get('id'):
                continue
            out[e['id']] = dict(id=e['id'], titulo=e.get('title') or '', dur=e.get('duration'),
                                ao_vivo=e.get('live_status'), descricao='', publicado='')
    return out, canal_id


def videos_rss(canal_id):
    """Feed RSS: traz a descrição e a data de publicação (últimos 15 vídeos)."""
    if not canal_id:
        try:
            html = http(H.CANAL)
            m = re.search(r'"(?:externalId|channelId)":"(UC[\w-]{22})"', html)
            canal_id = m.group(1) if m else ''
        except Exception as e:  # noqa: BLE001
            print(f'não achei o id do canal: {e}', file=sys.stderr)
    if not canal_id:
        return {}
    ns = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015',
          'media': 'http://search.yahoo.com/mrss/'}
    try:
        root = ET.fromstring(http(f'https://www.youtube.com/feeds/videos.xml?channel_id={canal_id}'))
    except Exception as e:  # noqa: BLE001
        print(f'RSS falhou: {e}', file=sys.stderr)
        return {}
    out = {}
    for en in root.findall('a:entry', ns):
        vid = en.findtext('yt:videoId', '', ns)
        out[vid] = dict(id=vid, titulo=en.findtext('a:title', '', ns), dur=None, ao_vivo=None,
                        descricao=en.findtext('media:group/media:description', '', ns),
                        publicado=en.findtext('a:published', '', ns)[:10])
    return out


def fmt_dur(s):
    s = int(s or 0)
    return f'{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}'


def issues_existentes(repo):
    ids = set()
    pag = 1
    while True:
        lote = json.loads(http(f'https://api.github.com/repos/{repo}/issues?labels={ROTULO}'
                               f'&state=all&per_page=100&page={pag}'))
        for i in lote:
            m = re.search(r'<!-- video:([\w-]{11}) -->', i.get('body') or '')
            if m:
                ids.add(m.group(1))
        if len(lote) < 100:
            return ids
        pag += 1


def corpo_issue(v, d):
    refs = H.ler_passagens(v['titulo'])
    origem = 'título'
    if not refs and v['descricao']:
        refs = H.ler_passagens(v['descricao'][:600])
        origem = 'descrição'
    ligs, prob = H.ligacoes_de(refs, d['livros'])
    passagem = H.formatar(refs)
    preg = H.pregador(v['titulo']) or H.pregador(v['descricao'][:300])
    data = H.data_do_titulo(v['titulo']) or v['publicado']
    culto = H.R.kind(v['titulo'])
    avisos = []
    if not passagem:
        avisos.append('Não achei a passagem no título. Responda **aprovar** seguido da passagem.')
    elif origem == 'descrição':
        avisos.append('A passagem veio da descrição do vídeo, confira.')
    avisos += [f'Passagem estranha: {p}' for p in prob]
    if not preg:
        avisos.append('Não achei o pregador. Responda com uma linha `Pregador: Rev. Nome`.')
    corpo = f"""<!-- video:{v['id']} -->
### {v['titulo']}

▶️ https://www.youtube.com/watch?v={v['id']}  ({fmt_dur(v['dur']) if v['dur'] else 'duração ?'})

Passagem: {passagem}
Pregador: {preg}
Data: {data}
Culto: {culto}
Duração: {fmt_dur(v['dur']) if v['dur'] else ''}

{chr(10).join('> ⚠️ ' + a for a in avisos)}

---
**Como responder** (comentário aqui embaixo):
- `aprovar` — publica com os dados acima.
- `aprovar Romanos 8.1-11` — publica com outra passagem (pode pôr várias separadas por `;`).
- Para corrigir outro campo, escreva a linha no comentário, por ex. `Pregador: Rev. Bruno César`.
- `não é pregação` — descarta este vídeo para sempre.
"""
    return corpo, (passagem or 'sem passagem'), preg


def main():
    teste = '--teste' in sys.argv
    d = H.carregar_indice()
    conhecidos = {p['id'] for p in d['pregacoes']} | set(H.carregar_ignorados())
    vids, canal_id = videos_ytdlp()
    ytdlp_ok = bool(vids)
    rss = videos_rss(canal_id)
    for vid, r in rss.items():
        if vid in vids:
            vids[vid]['descricao'] = r['descricao']
            vids[vid]['publicado'] = r['publicado']
        else:
            vids[vid] = r
    print(f'{len(vids)} vídeos recentes encontrados no canal')
    if not vids:
        sys.exit('Nenhum vídeo encontrado: o YouTube pode ter bloqueado o acesso.')
    repo = os.environ.get('GITHUB_REPOSITORY', '')
    ja = set() if teste else issues_existentes(repo)
    novos = 0
    for v in vids.values():
        if v['id'] in conhecidos or v['id'] in ja:
            continue
        if v['ao_vivo'] in ('is_live', 'is_upcoming', 'post_live'):
            print(f"pulando (ainda ao vivo/agendado): {v['titulo']}")
            continue
        if ytdlp_ok and v['dur'] is None:
            continue  # só no RSS: agendado ou fora da lista recente
        if v['dur'] is not None and v['dur'] < MIN_MINUTOS * 60:
            print(f"pulando (curto): {v['titulo']}")
            continue
        corpo, passagem, preg = corpo_issue(v, d)
        titulo = f"{H.data_do_titulo(v['titulo']) or v['publicado'] or '?'} · {passagem} · {preg or 'pregador ?'}"
        novos += 1
        if teste:
            print('---', titulo, '\n', corpo)
            continue
        http(f'https://api.github.com/repos/{repo}/issues', 'POST',
             {'title': titulo, 'body': corpo, 'labels': [ROTULO]})
        print('issue aberta:', titulo)
    print(f'{novos} vídeo(s) novo(s) para revisar')


if __name__ == '__main__':
    main()
