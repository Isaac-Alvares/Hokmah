"""Regras para ler passagem, pregador, data e tipo de culto a partir do título do vídeo.
Copiado de parse.py (catálogo original)."""
import re, unicodedata

def strip(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').lower()

# canonical name, abbreviation, variants (accent-free, lowercase)
BOOKS = [
 ("Gênesis","Gn",["genesis","gen","gn"]),("Êxodo","Ex",["exodo","ex"]),("Levítico","Lv",["levitico","lv"]),
 ("Números","Nm",["numeros","nm"]),("Deuteronômio","Dt",["deuteronomio","dt"]),("Josué","Js",["josue","js"]),
 ("Juízes","Jz",["juizes","jz"]),("Rute","Rt",["rute","rt"]),("1 Samuel","1Sm",["1 samuel","1samuel","1 sm"]),
 ("2 Samuel","2Sm",["2 samuel","2samuel","2 sm"]),("1 Reis","1Rs",["1 reis","1reis"]),("2 Reis","2Rs",["2 reis","2reis"]),
 ("1 Crônicas","1Cr",["1 cronicas","1cronicas"]),("2 Crônicas","2Cr",["2 cronicas","2cronicas"]),
 ("Esdras","Ed",["esdras"]),("Neemias","Ne",["neemias"]),("Ester","Et",["ester"]),("Jó","Jó",["jo"]),
 ("Salmos","Sl",["salmos","salmo","sl"]),("Provérbios","Pv",["proverbios","pv"]),("Eclesiastes","Ec",["eclesiastes","eclesiates","ec"]),
 ("Cantares","Ct",["cantares","canticos","ct"]),("Isaías","Is",["isaias","is"]),("Jeremias","Jr",["jeremias","jr"]),
 ("Lamentações","Lm",["lamentacoes","lm"]),("Ezequiel","Ez",["ezequiel","ez"]),("Daniel","Dn",["daniel","dn"]),
 ("Oséias","Os",["oseias"]),("Joel","Jl",["joel"]),("Amós","Am",["amos"]),("Obadias","Ob",["obadias"]),
 ("Jonas","Jn",["jonas"]),("Miquéias","Mq",["miqueias"]),("Naum","Na",["naum"]),("Habacuque","Hc",["habacuque"]),
 ("Sofonias","Sf",["sofonias"]),("Ageu","Ag",["ageu"]),("Zacarias","Zc",["zacarias"]),("Malaquias","Ml",["malaquias"]),
 ("Mateus","Mt",["mateus","matheus","mt"]),("Marcos","Mc",["marcos","macos","marcus","mc"]),("Lucas","Lc",["lucas","lc"]),
 ("João","Jo",["joao"]),("Atos","At",["atos","at"]),("Romanos","Rm",["romanos","rm"]),
 ("1 Coríntios","1Co",["1 corintios","1corintios","1co","1 co"]),("2 Coríntios","2Co",["2 corintios","2corintios","2co","2 co"]),
 ("Gálatas","Gl",["galatas","gl"]),("Efésios","Ef",["efesios","ef"]),("Filipenses","Fp",["filipenses","fp"]),
 ("Colossenses","Cl",["colossenses","cl"]),("1 Tessalonicenses","1Ts",["1 tessalonicenses","1tessalonicenses","1 tessaloniscenses"]),
 ("2 Tessalonicenses","2Ts",["2 tessalonicenses","2tessalonicenses"]),("1 Timóteo","1Tm",["1 timoteo","1timoteo"]),
 ("2 Timóteo","2Tm",["2 timoteo","2timoteo"]),("Tito","Tt",["tito"]),("Filemom","Fm",["filemom","filemon"]),
 ("Hebreus","Hb",["hebreus","hb"]),("Tiago","Tg",["tiago"]),("1 Pedro","1Pe",["1 pedro","1pedro"]),("2 Pedro","2Pe",["2 pedro","2pedro"]),
 ("1 João","1Jo",["1 joao","1joao"]),("2 João","2Jo",["2 joao","2joao"]),("3 João","3Jo",["3 joao","3joao"]),
 ("Judas","Jd",["judas"]),("Apocalipse","Ap",["apocalipse","apocalise","ap"]),
]
VAR = {}
for name, ab, vs in BOOKS:
    for v in vs: VAR[v] = (name, ab)
# longest first
names_re = '|'.join(sorted((re.escape(v) for v in VAR), key=len, reverse=True))
# number prefix like "1º", "1ª", "I " handled by normalising text first
REF = re.compile(r'(?<![a-z])(' + names_re + r')\s*[:.]?\s*(\d{1,3})(?:\s*[:.,]?\s*(\d{1,3}))?(?:\s*[-–]\s*(\d{1,3})(?:\s*[:.]\s*(\d{1,3}))?)?')

def norm_text(t):
    s = strip(t)
    s = re.sub(r'(\d)\s*[ºª°]\s*', r'\1 ', s)
    s = re.sub(r'\b(\d)\s*(?=[a-z])', r'\1 ', s)
    s = re.sub(r'\d{1,2}/\d{1,2}/\d{2,5}', ' ', s)  # remove dates
    s = re.sub(r'\d{1,2}[.-]\d{1,2}[.-](19|20)\d{2,3}', ' ', s)
    s = re.sub(r'\d{1,2}/\d{1,2}', ' ', s)
    return s

def find_refs(title):
    s = norm_text(title)
    out = []
    for m in REF.finditer(s):
        key = m.group(1)
        # avoid false positives: short abbreviations need digits right after
        name, ab = VAR[key]
        if key in ('jo',) and name == 'Jó':
            # "jo" alone (accents stripped) is ambiguous João/Jó; check original title
            orig = strip(title)
            name, ab = ('Jó','Jó') if re.search(r'\bjó\b', title.lower()) else ('João','Jo')
        if len(key) <= 2 and not re.search(r'\b' + re.escape(key) + r'\s*\d', s):
            continue
        ch, v1, a, b = m.group(2), m.group(3), m.group(4), m.group(5)
        ch = int(ch)
        if ch > 150: continue
        if b:  # ch:v1 - a:b  (cross chapter)
            ref = dict(livro=name, cap=ch, v_ini=int(v1) if v1 else None, cap_fim=int(a), v_fim=int(b))
        elif a and v1:
            ref = dict(livro=name, cap=ch, v_ini=int(v1), cap_fim=ch, v_fim=int(a))
        elif a and not v1:
            ref = dict(livro=name, cap=ch, v_ini=None, cap_fim=int(a), v_fim=None)  # chapter range
        else:
            ref = dict(livro=name, cap=ch, v_ini=int(v1) if v1 else None, cap_fim=ch, v_fim=int(v1) if v1 else None)
        if ref['v_ini'] and ref['v_fim'] and ref['cap_fim']==ref['cap'] and ref['v_fim']<ref['v_ini']:
            ref['v_fim']=ref['v_ini']
        out.append(ref)
    return out

def fmt(r):
    s = f"{r['livro']} {r['cap']}"
    if r['v_ini']:
        s += f".{r['v_ini']}"
        if r['cap_fim'] != r['cap']: s += f"-{r['cap_fim']}.{r['v_fim']}"
        elif r['v_fim'] and r['v_fim'] != r['v_ini']: s += f"-{r['v_fim']}"
    elif r['cap_fim'] != r['cap']:
        s += f"-{r['cap_fim']}"
    return s

PREACHERS = [  # (regex on stripped text, canonical)
 (r'gabriel', 'Rev. Gabriel'),
 (r'bruno ?c[ea]sar', 'Rev. Bruno César'), (r'a?l[iy]s?son arruda|rev\.? ?a?l[iy]ss?(on)?\b', 'Rev. Álisson Arruda'),
 (r'osvaldo (junior|jr)', 'Rev. Osvaldo Júnior'), (r'osvaldo cordeiro', 'Rev. Osvaldo Cordeiro'), (r'(rev|presb)\.? ?osvaldo\b', 'Rev. Osvaldo Júnior'),
 (r'el[iy][sz]eu( bispo)?', 'Rev. Elizeu Bispo'), (r'lui[sz] galdino', 'Rev. Luís Galdino'),
 (r'thomas magnum', 'Rev. Thomas Magnum'), (r'[vw]alker neves', 'Rev. Valker Neves'), (r'idauro', 'Rev. Idauro Campos'),
 (r'anderson firmino', 'Rev. Anderson Firmino'), (r'ismael ornilo', 'Rev. Ismael Ornilo'),
 (r'heliomar', 'Pb. Heliomar Júnior'), (r'ivanildo', 'Pb. Ivanildo Silva'), (r'e[vw]erton', 'Pb. Everton'),
 (r'eduardo magrin', 'Rev. Eduardo Magrin'), (r'bruno barros', 'Rev. Bruno Barros'), (r'rubens', 'Rev. Rubens Rodrigues'),
 (r'eriberto', 'Rev. Eriberto Júnior'), (r'auriva[nm]', 'Rev. Aurivan Marinho'), (r'vinic[iu]os raoni', 'Rev. Vinícius Raoni'), (r'augustus? nicodemus', 'Rev. Augustus Nicodemus'), (r'pedro silva', 'Rev. Pedro Silva'), (r'graham', 'Pr. Graham McGeoch'), (r'marcos gladstone', 'Rev. Marcos Gladstone'),
 (r'felipe oliveira', 'Rev. Felipe Oliveira'), (r'rovanildo', 'Rev. Rovanildo Soares'), (r'danyel oliveira', 'Rev. Danyel Oliveira'),
 (r'h[eé]lder c[eé]sar', 'Rev. Hélder César'),
]
TITLE_RE = re.compile(r'\b(rev|pr|pb|presb|pres|pastor|semin|seminarista|miss|missionari[oa])\b\.?\s*([a-z]+(?:\s+(?!e\b|de\b|parte\b)[a-z]+)?)')

def find_preacher(title):
    s = strip(title)
    for rx, canon in PREACHERS:
        if re.search(rx, s): return canon, True
    m = re.search(r'\b(Rev|Pr|Pb|Presb|Pres|Pastor|Semin|Seminarista|Miss|Missionári[oa])\b\.?\s*([A-ZÁÉÍÓÚÂÊÔÃÕ][\wáéíóúâêôãõçÁÉÍÓÚ]+(?:\s+[A-ZÁÉÍÓÚ][\wáéíóúâêôãõç]+)?)', title)
    if m: return f"{m.group(1)}. {m.group(2)}".replace('..','.'), False
    m = re.search(r'\b(Nyedson Moura|Augusto Nicodemus|Widafa)\b', title)
    if m: return m.group(1), False
    return '', False

def find_date(title):
    m = re.search(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,5})', title)
    if not m: return ''
    d, mo, y = m.groups()
    if len(y) == 2: y = '20' + y
    if len(y) > 4: y = y[:2] + y[-2:] if y.startswith('20') else y[:4]
    try: return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
    except: return ''

def kind(title):
    s = strip(title)
    for k, rx in [('Culto Matutino', r'matutino|matinal|manha'), ('Culto Vespertino', r'vespertino|noite|tarde'),
                  ('Reunião de Doutrina', r'doutrina'), ('Retiro', r'retiro'), ('Semana da Família', r'semana da familia'),
                  ('Reunião de Oração', r'oracao'), ('Estudo/Curso', r'aula|credo|deserto|parte \d|conferencia|seminario|manha teologica'),
                  ('Culto especial', r'natal|pascoa|cantata|aniversario|solene|amigo|celebracao')]:
        if re.search(rx, s): return k
    return 'Outro'

