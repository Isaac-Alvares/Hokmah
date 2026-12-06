"""Aplica a resposta do Isaac numa issue de revisão.

Disparado por um comentário em issue com o rótulo nova-pregacao.
- "aprovar [passagem]"  -> insere a pregação em dados/indice.json
- "não é pregação"      -> guarda o vídeo em dados/ignorados.json
Linhas "Campo: valor" no comentário corrigem os campos da issue.
Escreve em $GITHUB_OUTPUT: acao, mensagem.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hokmah_dados as H

CAMPOS = ('Passagem', 'Pregador', 'Data', 'Culto', 'Duração')


def campos(texto):
    out = {}
    for c in CAMPOS:
        m = re.search(rf'^\s*{c}\s*:[ \t]*(.*)$', texto, re.M | re.I)
        if m:
            out[c] = m.group(1).strip()
    return out


def saida(acao, msg):
    print(acao, '-', msg)
    with open(os.environ.get('GITHUB_OUTPUT', '/dev/null'), 'a', encoding='utf-8') as f:
        f.write(f'acao={acao}\n')
        f.write('mensagem<<FIM\n' + msg + '\nFIM\n')


def main():
    ev = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8'))
    issue, coment = ev['issue'], ev['comment']['body']
    m = re.search(r'<!-- video:([\w-]{11}) -->', issue.get('body') or '')
    if not m:
        return saida('nada', 'Issue sem vídeo marcado.')
    vid = m.group(1)
    primeira = coment.strip().splitlines()[0].strip() if coment.strip() else ''
    p = H.R.strip(primeira)

    if re.match(r'^(nao (e|eh) pregacao|ignorar|descartar)\b', p):
        ig = H.carregar_ignorados()
        ig[vid] = issue['title']
        H.gravar_ignorados(ig)
        return saida('ignorado', 'Combinado, este vídeo não vai aparecer de novo.')

    if not re.match(r'^(aprovar|aprovado|ok|sim)\b', p):
        return saida('nada', '')

    d = H.carregar_indice()
    if any(x['id'] == vid for x in d['pregacoes']):
        return saida('ja', 'Esta pregação já está no site.')

    f = campos(issue['body'])
    f.update(campos(coment))
    resto = re.sub(r'^(aprovar|aprovado|ok|sim)\b[\s:,-]*', '', primeira, flags=re.I).strip()
    if resto:
        f['Passagem'] = resto
    refs = H.ler_passagens(f.get('Passagem', ''))
    ligs, prob = H.ligacoes_de(refs, d['livros'])
    if not ligs or prob:
        return saida('erro', 'Não consegui ler a passagem "' + f.get('Passagem', '') + '". '
                     + ' '.join(prob) + ' Responda de novo, por exemplo: `aprovar Romanos 8.1-11`.')
    preg = f.get('Pregador', '').strip()
    if re.search(r'gabriel', H.R.strip(preg)):
        preg = 'Rev. Gabriel'
    titulo_yt = re.search(r'^### (.*)$', issue['body'], re.M)
    nova = dict(id=vid, d=f.get('Data', ''), t=f.get('Culto', '') or 'Outro', p=preg,
                ti=titulo_yt.group(1).strip() if titulo_yt else '', du=f.get('Duração', ''),
                ref=H.formatar(refs))
    H.inserir_pregacao(d, nova, ligs)
    H.gravar_indice(d)
    saida('publicado', f"Publicado: **{nova['ref']}** · {preg or 'sem pregador'} · {nova['d']}. "
          'O site atualiza em 1 ou 2 minutos.')


if __name__ == '__main__':
    main()
