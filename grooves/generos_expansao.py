#!/usr/bin/env python3
"""Generos novos da biblioteca OpenDrums (31/12/2026).

Padroes ORIGINAIS inspirados nas celulas tradicionais de cada genero
(pesquisa web citada no MANIFEST.md), sem copiar MIDI/transcricao de
nenhum musico. Referencias sao de linguagem/feel, nao de desenho copiado:
ex. one-drop (Carlton Barrett), afrobeat intertravado (Tony Allen),
zabumba/triangulo do baiao (Luiz Gonzaga/Sivuca), cascara/clave (Tito
Puente/Fania), train beat (Buddy Harman), shuffle (Fred Below).
Grade: 16 semicolcheias = 1 compasso 4/4 (ou 2 de 2/4 nos generos em
dois). Cada familia define o verso (2 compassos); intro/refrao/fill sao
montados em build_biblioteca.py e as 8 secoes derivadas por regra.
Todas as pecas tem nota dentro do mapa MIDI do plugin (35-57).
"""
# meta padrao de kit; generos sobrescrevem o que muda
KIT = dict(leader='hat', alt='ride', open='hatopen', back='snare', low='kick',
           fill=['snare', 'tom1', 'tom2', 'floor'], accent='crash')

def F(name, bpm, verse, desc, chorus=None, meta=None):
    return dict(name=name, bpm=bpm, verse=verse, desc=desc, chorus=chorus, meta=meta or {})

GENRES = []
def G(genre, style, swing, meta, families, ref):
    GENRES.append(dict(genre=genre, style=style, swing=swing,
                       meta={**KIT, **meta}, families=families, ref=ref))

# style = parametros humanize (dyn, tim, snare_back ms, kick_push, ghost, hat_accent)
def ST(dyn=1.0, tim=0.9, back=4, push=-2, ghost=0.8, acc=0.28):
    return dict(dyn=dyn, tim=tim, snare_back=back, kick_push=push,
                ghost=ghost, hat_accent=acc)

# ---------------- FORRO (baiao/xote/arrasta-pe/piseiro) ----------------
# Zabumba: grave na figura 3+3+2 (passos 0,3,6 por 2/4), bacalhau (rim)
# nos contratempos; triangulo = chimbal continuo abrindo na 3a semicolcheia.
G('Forró', ST(back=2, push=-3, acc=0.34), 0.0, dict(alt='hatopen'), [
 F('Baião Clássico', 96, [
   dict(kick='X..x..X.X..x..X.', rim='..x...x...x...x.', hat='mmXmmmXmmmXmmmXm'),
   dict(kick='X..x..X.X..x..xx', rim='..x...x...x..x.x', hat='mmXmmmXmmmXmmmXm', snare='..............xx')],
   'baiao: zabumba 3+3+2 no bumbo, bacalhau no aro, triangulo no chimbal'),
 F('Xote Arrastado', 82, [
   dict(kick='X.......X.......', rim='....x.......x...', hat='m.mXm.mXm.mXm.mX'),
   dict(kick='X.....x.X.......', rim='....x.......x.x.', hat='m.mXm.mXm.mXm.mX')],
   'xote lento: uma no bumbo, uma no aro, chimbal arrastado'),
 F('Arrasta-Pé', 152, [
   dict(kick='X..xX..xX..xX..x', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', floor='..x...x...x...x.'),
   dict(kick='X..xX..xX..xX.xx', snare='....X.......X.xx', hat='x.x.x.x.x.x.x.x.', floor='..x...x...x..x..')],
   'arrasta-pe rapido: galope de bumbo e surdo trocando com a caixa'),
 F('Piseiro', 132, [
   dict(kick='X.....x.X.....x.', snare='..x...x...x...x.', hat='xxX.xxX.xxX.xxX.', hatopen='..x...x...x...x.'),
   dict(kick='X.....x.X.....xx', snare='..x...x...x..xxx', hat='xxX.xxX.xxX.xxX.')],
   'piseiro: chimbal em grupos de tres abrindo na terceira, caixa na clave'),
], 'Luiz Gonzaga, Sivuca; zabumba/triangulo do trio pe-de-serra')

# ---------------- AXE / SAMBA-REGGAE ----------------
G('Axé', ST(back=2, push=-2, acc=0.32), 0.0, dict(leader='hat', alt='tamborim'), [
 F('Axé Trio', 104, [
   dict(kick='X..x..x.X..x..x.', snare='....X.......X...', hat='XxXxXxXxXxXxXxXx', tamborim='..x...x...x...x.'),
   dict(kick='X..x..x.X..x..xx', snare='....X.......X.xx', hat='XxXxXxXxXxXxXxXx', tamborim='..x...x...x..x.x')],
   'axe de trio: bumbo sincopado, chimbal em semicolcheias, tamborim no contratempo'),
 F('Samba-Reggae', 92, [
   dict(surdo2='X.......X.......', surdo1='....X.......X...', caixa='ggmXggmXggmXggmX', hat='gmgXgmgXgmgXgmgX', tamborim='X..x..x..x.x..x.'),
   dict(surdo2='X.......X...x...', surdo1='....X.......X...', caixa='ggmXggmXggmXggXX', hat='gmgXgmgXgmgXgmgX', tamborim='X..x..x..x.x..xx', agogo='X.......x.......')],
   'samba-reggae (Olodum): surdos marcando, caixa na 4a, teleco-teco por cima'),
 F('Axé Pagodão', 118, [
   dict(kick='X...X...X...X...', snare='..x...x...x...x.', hat='xxXxxxXxxxXxxxXx', clap='....X.......X...'),
   dict(kick='X...X..xX...X...', snare='..x...x...x..xxx', hat='xxXxxxXxxxXxxxXx', clap='....X.......X...')],
   'pagodao: four-on-the-floor com caixa na clave e clap no backbeat'),
 F('Arrocha', 84, [
   dict(kick='X.....x...x.....', rim='....x.......x...', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X.....x...x...x.', rim='....x.......x.x.', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX')],
   'arrocha: bumbo espaçado e sincopado, aro no backbeat, shaker continuo'),
], 'Olodum, trio eletrico baiano')

# ---------------- SERTANEJO ----------------
G('Sertanejo', ST(back=5, push=-2), 0.02, {}, [
 F('Sertanejo Universitário', 112, [
   dict(kick='X.......X..x....', snare='....X.......X...', hat='X.x.X.x.X.x.X.x.'),
   dict(kick='X.......X..x..x.', snare='....X.......X.g.', hat='X.x.X.x.X.x.X.x.')],
   'universitario: backbeat direto, bumbo antecipando o refrao'),
 F('Modão', 72, [
   dict(kick='X...............', rim='....x.......x...', hat='x...x...x...x...', shaker='g.g.g.g.g.g.g.g.'),
   dict(kick='X.......x.......', rim='....x.......x...', hat='x...x...x...x...', shaker='g.g.g.g.g.g.g.g.')],
   'modao lento: aro, shaker e muito ar'),
 F('Vanerão', 138, [
   dict(kick='X..xX..xX..xX..x', snare='..x...x...x...x.', hat='mmXmmmXmmmXmmmXm'),
   dict(kick='X..xX..xX..xX.xx', snare='..x...x...x..xxx', hat='mmXmmmXmmmXmmmXm')],
   'vanerao gaucho: galope de bumbo e caixa no contratempo'),
 F('Sertanejo Balada', 86, [
   dict(kick='X.....x.X.......', snare='....X.......X...', hat='x.g.x.g.x.g.x.g.', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X.....x.X.....x.', snare='....X..g....X...', hat='x.g.x.g.x.g.x.g.', shaker='gmgXgmgXgmgXgmgX')],
   'balada sertaneja: ghosts de chimbal e shaker costurando'),
], 'duplas sertanejas, vanerao gaucho')

# ---------------- MPB ----------------
G('MPB', ST(back=6, push=-3, ghost=0.7), 0.04, dict(alt='ride'), [
 F('MPB Clássica', 88, [
   dict(kick='m......mm......m', rim='X..x..x.....x...', hat='x.x.x.x.x.x.x.x.', hatfoot='....x.......x...'),
   dict(kick='m......mm......m', rim='....x.....x.....', hat='x.x.x.x.x.x.x.x.', hatfoot='....x.......x...', snare='..g...g...g...g.')],
   'mpb classica: desenho de rim herdado da bossa, bumbo-surdo suave'),
 F('MPB Groove', 102, [
   dict(kick='X.....x...x.....', snare='....X..g....X.g.', hat='XggxXggxXggxXggx'),
   dict(kick='X.....x...x...x.', snare='....X..g....X...', hat='XggxXggxXggxXggx', ride='x...x...x...x...')],
   'mpb groove: funk brasileiro contido, ghosts e ride pontuando'),
 F('Samba-Canção', 66, [
   dict(kick='m.......m.......', rim='..x...x...x...x.', hat='g.g.g.g.g.g.g.g.', shaker='m.m.m.m.m.m.m.m.'),
   dict(kick='m.....m.m.......', rim='..x...x...x..x..', hat='g.g.g.g.g.g.g.g.', shaker='m.m.m.m.m.m.m.m.')],
   'samba-cancao lento e romantico, quase so respiro'),
 F('MPB Instrumental', 118, [
   dict(kick='X..x....x..x....', snare='....X..g..g.X...', ride='x.x.x.x.x.x.x.x.', hatfoot='..x...x...x...x.'),
   dict(kick='X..x....x..x..x.', snare='....X..g..g.X.g.', ride='x.x.x.x.x.x.x.x.', hatfoot='..x...x...x...x.', tom1='..............x.')],
   'instrumental brasileira: ride em colcheias e pe de chimbal sincopado'),
], 'bossa/samba de camara, Hermeto Pascoal (linguagem)')

# ---------------- CHORO ----------------
G('Choro', ST(back=2, push=-4, acc=0.34), 0.0, dict(leader='tamborim', alt='hat', back='rim', low='surdo2'), [
 F('Choro Pandeiro', 112, [
   dict(surdo2='x..x....x..x....', rim='X..x..x..x.x..x.', hat='gmgXgmgXgmgXgmgX', tamborim='..x...x...x...x.'),
   dict(surdo2='x..x....x..x..x.', rim='X..x..x..x.x..xx', hat='gmgXgmgXgmgXgmgX', tamborim='..x...x...x..x.x')],
   'choro: pandeiro no teleco-teco, grave antecipando, tamborim no contratempo'),
 F('Choro Maxixe', 100, [
   dict(surdo2='X...x...X...x...', rim='..x...x...x...x.', hat='mmXmmmXmmmXmmmXm'),
   dict(surdo2='X...x...X...x.x.', rim='..x...x...x..x.x', hat='mmXmmmXmmmXmmmXm', tamborim='X..x..x..x.x..x.')],
   'maxixe: celula de tresillo no grave e contratempos secos'),
 F('Choro Rápido', 140, [
   dict(surdo2='x..x....x..x....', caixa='ggmXggmXggmXggmX', tamborim='X..x..x..x.x..x.', hat='gmgXgmgXgmgXgmgX'),
   dict(surdo2='x..x....x..x..x.', caixa='ggmXggmXggmXggXX', tamborim='X..x..x..x.x..xx', hat='gmgXgmgXgmgXgmgX')],
   'choro rapido de regional: caixa costurando como no samba, mais leve'),
 F('Choro Lento', 84, [
   dict(surdo2='m.......m.......', rim='X..x..x.....x...', hat='x.x.x.x.x.x.x.x.', shaker='g.g.g.g.g.g.g.g.'),
   dict(surdo2='m.....m.m.......', rim='....x.....x.....', hat='x.x.x.x.x.x.x.x.', shaker='g.g.g.g.g.g.g.g.')],
   'choro lento: desenho de rim espacado sobre o grave suave'),
], 'regionais de choro, Pixinguinha (linguagem)')

# ---------------- FREVO ----------------
G('Frevo', ST(dyn=1.1, back=0, push=-2, acc=0.3), 0.0, dict(leader='caixa', alt='tamborim', back='surdo1', low='surdo2'), [
 F('Frevo de Rua', 160, [
   dict(surdo2='x.......x.......', surdo1='....X.......X...', caixa='XggXXggXXggXXggX', hat='gmgXgmgXgmgXgmgX'),
   dict(surdo2='x.......x...x...', surdo1='....X.......X...', caixa='XggXXggXXggXXgXX', hat='gmgXgmgXgmgXgmgX', tamborim='X..x..x..x.x..x.')],
   'frevo de rua: caixa de guerra em semicolcheias a 160, surdos marcando'),
 F('Frevo Canção', 132, [
   dict(surdo2='x.......x.......', surdo1='....X.......X...', caixa='ggmXggmXggmXggmX', tamborim='X..x..x..x.x..x.', hat='gmgXgmgXgmgXgmgX'),
   dict(surdo2='x.......x...x...', surdo1='....X.......X...', caixa='ggmXggmXggmXggXX', tamborim='X..x..x..x.x..xx', hat='gmgXgmgXgmgXgmgX')],
   'frevo-cancao: mesma bateria, andamento cantavel'),
 F('Marcha de Carnaval', 120, [
   dict(kick='X...X...X...X...', snare='x.x.x.x.x.x.x.x.', hat='X.x.X.x.X.x.X.x.'),
   dict(kick='X...X...X...X..x', snare='x.x.x.x.x.x.x.xx', hat='X.x.X.x.X.x.X.x.', crash='x...............')],
   'marchinha: bumbo nos tempos e caixa em colcheias', meta=dict(leader='hat', alt='ride', back='snare', low='kick', fill=['snare','tom1','tom2','floor'])),
 F('Frevo de Bloco', 104, [
   dict(surdo2='x..x....x..x....', surdo1='....X.......X...', caixa='g.gXg.gXg.gXg.gX', tamborim='..x...x...x...x.', agogo='X.......x.......'),
   dict(surdo2='x..x....x..x..x.', surdo1='....X.......X...', caixa='g.gXg.gXg.gXg.XX', tamborim='..x...x...x..x.x', agogo='X.......x...x...')],
   'frevo de bloco: mais lento, agogo e tamborim conversando'),
], 'orquestras de frevo do Recife, carnaval pernambucano')

# ---------------- REGGAE ----------------
G('Reggae', ST(back=8, push=2, ghost=0.7, acc=0.22), 0.06, dict(back='rim', alt='hatopen'), [
 F('One Drop', 74, [
   dict(kick='........X.......', rim='........X.......', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='........X.....x.', rim='........X.......', hat='x.x.x.x.x.x.x.x.', hatopen='..............x.')],
   'one drop: bumbo e aro juntos so no tempo 3, tempo 1 vazio'),
 F('Steppers', 82, [
   dict(kick='X...X...X...X...', rim='....X.......X...', hat='..x...x...x...x.'),
   dict(kick='X...X...X...X..x', rim='....X.......X...', hat='..x...x...x...x.', shaker='gmgXgmgXgmgXgmgX')],
   'steppers: bumbo nos quatro tempos marchando sobre o aro'),
 F('Rockers', 78, [
   dict(kick='X...X...X...X...', rim='........X.......', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='X...X...X...X...', rim='........X.....x.', hat='x.x.x.x.x.x.x.x.', tom1='..............x.')],
   'rockers: four-on-the-floor com o drop no 3'),
 F('Dub', 70, [
   dict(kick='........X.......', rim='........X.......', hat='x...x...x...x...', shaker='g.g.g.g.g.g.g.g.'),
   dict(kick='......x.X.......', rim='........X.......', hat='x...x...x...x...', floor='..............x.')],
   'dub espacoso: drop, eco de chimbal e respiro'),
], 'Carlton Barrett (one drop), Sly Dunbar (steppers)')

# ---------------- SKA ----------------
G('Ska', ST(back=2, push=-3), 0.05, dict(alt='ride'), [
 F('Ska Tradicional', 140, [
   dict(kick='X...X...X...X...', rim='....X.......X...', hat='..x...x...x...x.'),
   dict(kick='X...X...X...X..x', rim='....X.......X...', hat='..x...x...x...x.', ride='x.x.x.x.x.x.x.x.')],
   'ska jamaicano: skank no contratempo, bumbo andando'),
 F('Rocksteady', 92, [
   dict(kick='........X.......', rim='....X...X...X...', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='......x.X.......', rim='....X...X...X...', hat='x.x.x.x.x.x.x.x.', shaker='g.g.g.g.g.g.g.g.')],
   'rocksteady: meio caminho entre ska e reggae, aro sincopado'),
 F('Ska Punk', 172, [
   dict(kick='X...X...X...X...', snare='....X.......X...', hat='..x...x...x...x.', crash='x...............'),
   dict(kick='X...X..xX...X...', snare='....X.......X.xx', hat='..x...x...x...x.')],
   'ska-punk: contratempo rapido com caixa cheia'),
 F('Two Tone', 132, [
   dict(kick='X.......X.......', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', hatopen='..x...x...x...x.'),
   dict(kick='X.....x.X.......', snare='....X.......X.g.', hat='x.x.x.x.x.x.x.x.', hatopen='..x...x...x...x.')],
   '2 tone: chimbal aberto no contratempo sobre backbeat enxuto'),
], 'The Skatalites, Studio One, Madness (linguagem)')

# ---------------- BLUES ----------------
# Shuffle = swing forte no chimbal (swing do humanize) + caixa 2/4.
G('Blues', ST(back=7, push=-2, ghost=0.75, acc=0.36), 0.30, dict(alt='ride'), [
 F('Blues Shuffle', 104, [
   dict(kick='X.......X.......', snare='....X.......X...', hat='X.x.X.x.X.x.X.x.'),
   dict(kick='X.......X.....x.', snare='....X.......X.g.', hat='X.x.X.x.X.x.X.x.')],
   'shuffle de Chicago: chimbal balancando, caixa seca no 2 e 4'),
 F('Slow Blues 6/8', 58, [
   dict(kick='X.....x.....', snare='...X.....X..', hat='x.x.x.x.x.x.'),
   dict(kick='X.....x...x.', snare='...X.....X..', hat='x.x.x.x.x.x.', floor='..........x.')],
   'slow blues em 6/8: balanco de seminima pontuada'),
 F('Texas Shuffle', 132, [
   dict(kick='X...X...X...X...', snare='....X..g....X.g.', hat='X.x.X.x.X.x.X.x.'),
   dict(kick='X...X...X...X..x', snare='....X..g....X...', hat='X.x.X.x.X.x.X.x.', ride='x...x...x...x...')],
   'texas shuffle: bumbo nos tempos empurrando a guitarra'),
 F('Blues Rock', 118, [
   dict(kick='X.....x.X.......', snare='....X.......X...', hat='X.x.X.x.X.x.X.x.', crash='x...............'),
   dict(kick='X.....x.X.....x.', snare='....X.......X.xx', hat='X.x.X.x.X.x.X.x.')],
   'blues-rock: shuffle pesado com crash de abertura'),
], 'Fred Below (Chicago), Double Trouble (Texas)')
GENRES[-1]['families'][1]['meter'] = '6/8'

# ---------------- COUNTRY ----------------
G('Country', ST(back=4, push=-2, acc=0.3), 0.04, dict(alt='ride'), [
 F('Train Beat', 124, [
   dict(kick='X.......X.......', snare='xmxmxmxmXmxmxmxm', hat='x...x...x...x...'),
   dict(kick='X.......X.....x.', snare='xmxmxmxmXmxmxmxx', hat='x...x...x...x...')],
   'train beat: caixa em semicolcheias continuas imitando o trem'),
 F('Country Shuffle', 116, [
   dict(kick='X.......X.......', snare='....X.......X...', hat='X.x.X.x.X.x.X.x.', hatfoot='....x.......x...'),
   dict(kick='X.......X.....x.', snare='....X.......X.g.', hat='X.x.X.x.X.x.X.x.', hatfoot='....x.......x...')],
   'country shuffle leve, pe de chimbal no backbeat'),
 F('Country Balada', 76, [
   dict(kick='X...............', rim='....x.......x...', hat='x.x.x.x.x.x.x.x.', shaker='g.g.g.g.g.g.g.g.'),
   dict(kick='X.......x.......', rim='....x.......x...', hat='x.x.x.x.x.x.x.x.', shaker='g.g.g.g.g.g.g.g.')],
   'balada country de aro e shaker'),
 F('Bluegrass', 148, [
   dict(kick='X...X...X...X...', rim='..x...x...x...x.', hat='x.x.x.x.x.x.x.x.', tamborim='....x.......x...'),
   dict(kick='X...X...X...X..x', rim='..x...x...x..x.x', hat='x.x.x.x.x.x.x.x.', tamborim='....x.......x.x.')],
   'bluegrass: pulso rapido, aro no contratempo como o bandolim'),
], 'Buddy Harman (Nashville), western swing')

# ---------------- HIP HOP ----------------
G('Hip Hop', ST(dyn=1.1, back=9, push=-3, ghost=0.7, acc=0.3), 0.14, {}, [
 F('Boom Bap', 90, [
   dict(kick='X......x..x.....', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='X......x..x...x.', snare='....X.......X.g.', hat='x.x.x.x.x.x.x.x.', hatopen='..............x.')],
   'boom bap: bumbo sincopado (1, antes e depois do 3), swing no chimbal'),
 F('Lo-Fi', 78, [
   dict(kick='X.....x.........', rim='....x.......x...', hat='x.g.x.g.x.g.x.g.', shaker='g.g.g.g.g.g.g.g.'),
   dict(kick='X.....x...x.....', rim='....x.......x.g.', hat='x.g.x.g.x.g.x.g.', shaker='g.g.g.g.g.g.g.g.')],
   'lo-fi: aro abafado, chimbal arrastado, muito swing'),
 F('Old School', 104, [
   dict(kick='X...x...X...x...', snare='....X.......X...', hat='XxXxXxXxXxXxXxXx', clap='....x.......x...'),
   dict(kick='X...x...X...x.x.', snare='....X.......X...', hat='XxXxXxXxXxXxXxXx', clap='....x.......x...')],
   'old school de caixa de ritmos: semicolcheias retas e clap'),
 F('West Coast', 96, [
   dict(kick='X.....x.X.......', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', hatopen='..x...x...x...x.'),
   dict(kick='X.....x.X.....x.', snare='....X..g....X...', hat='x.x.x.x.x.x.x.x.', hatopen='..x...x...x...x.')],
   'west coast: groove elastico com chimbal aberto no contratempo'),
], 'DJ Premier, Pete Rock, J Dilla (linguagem, sem copiar breaks)')

# ---------------- TRAP ----------------
G('Trap', ST(dyn=0.8, tim=0.5, back=0, push=0, ghost=0.9, acc=0.2), 0.0,
  dict(back='clap', open='hatopen'), [
 F('Trap Clássico', 140, [
   dict(kick='X.....x.........', clap='........X.......', hat='x.x.x.x.x.x.x.xx'),
   dict(kick='X.....x...x.....', clap='........X.......', hat='x.x.x.x.x.xxxxx.')],
   'trap em meio-tempo: clap so no 3, rolls de chimbal no fim'),
 F('Trap Melódico', 132, [
   dict(kick='X.......x.......', clap='........X.......', hat='x.x.x.x.x.x.x.x.', hatopen='..............x.'),
   dict(kick='X.......x.....x.', clap='........X.......', hat='x.x.x.x.x.xxxxx.')],
   'trap melodico espacoso, 808 seguindo o bumbo'),
 F('Drill', 144, [
   dict(kick='X....x....x.....', clap='........X..x....', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='X....x....x...x.', clap='........X..x....', hat='x.x.x.x.x.xxxxx.')],
   'drill: clap deslocado e bumbo fora do eixo'),
 F('Phonk', 128, [
   dict(kick='X.....x.X.......', clap='........X.......', hat='XxXxXxXxXxXxXxXx', cowbell='x...x...x...x...') if False else
   dict(kick='X.....x.X.......', clap='........X.......', hat='XxXxXxXxXxXxXxXx', agogo='x...x...x...x...'),
   dict(kick='X.....x.X.....x.', clap='........X.......', hat='XxXxXxXxXxXxXxXx', agogo='x...x...x...x.x.')],
   'phonk: cowbell (agogo) marcando os tempos sobre o meio-tempo'),
], 'produtores de Atlanta/Chicago (linguagem)')

# ---------------- SOUL / R&B ----------------
G('Soul', ST(back=8, push=-3, ghost=0.65, acc=0.36), 0.08, dict(alt='ride'), [
 F('Motown', 112, [
   dict(kick='X...X...X...X...', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', tamborim='x.x.x.x.x.x.x.x.'),
   dict(kick='X...X...X...X..x', snare='....X.......X.g.', hat='x.x.x.x.x.x.x.x.', tamborim='x.x.x.x.x.x.x.x.')],
   'motown: bumbo nos tempos, pandeiro em colcheias dobrando o chimbal'),
 F('Neo Soul', 84, [
   dict(kick='X.....x...x.....', snare='....X..g..g.X.g.', hat='x.g.x.g.x.g.x.g.'),
   dict(kick='X.....x...x...x.', snare='....X..g..g.X...', hat='x.g.x.g.x.g.x.g.', ride='x...x...x...x...')],
   'neo soul atras do tempo: ghosts e bumbo conversando'),
 F('Soul Balada', 70, [
   dict(kick='X...............', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X.......x.......', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX')],
   'balada soul: caixa grande e shaker em semicolcheias suaves'),
 F('R&B Moderno', 94, [
   dict(kick='X.....x.........', clap='....X.......X...', hat='x.x.x.x.x.xxxxxx', snare='..g...g...g...g.'),
   dict(kick='X.....x...x.....', clap='....X.......X...', hat='x.x.x.x.x.x.x.x.', snare='..g...g...g...g.')],
   'r&b moderno: clap, ghosts e roll de chimbal pontuando'),
], 'Funk Brothers, Questlove, D Angelo (linguagem)')

# ---------------- DISCO ----------------
G('Disco', ST(dyn=0.9, tim=0.7, back=3, push=-2, acc=0.3), 0.02, dict(open='hatopen'), [
 F('Disco Clássica', 118, [
   dict(kick='X...X...X...X...', snare='....X.......X...', hatopen='..x...x...x...x.', hat='x...x...x...x...'),
   dict(kick='X...X...X...X...', snare='....X.......X.g.', hatopen='..x...x...x...x.', hat='x...x...x...x...', crash='x...............')],
   'disco: four-on-the-floor e chimbal aberto no contratempo'),
 F('Nu-Disco', 112, [
   dict(kick='X...X...X...X...', clap='....X.......X...', hat='x.x.x.x.x.x.x.x.', hatopen='..x.......x.....'),
   dict(kick='X...X..xX...X...', clap='....X.......X...', hat='x.x.x.x.x.x.x.x.', hatopen='..x.......x...x.')],
   'nu-disco contido: clap e aberturas pontuais'),
 F('Euro Disco', 124, [
   dict(kick='X...X...X...X...', snare='....X.......X...', hat='XxXxXxXxXxXxXxXx', clap='....x.......x...'),
   dict(kick='X...X...X...X...', snare='....X.......X...', hat='XxXxXxXxXxXxXxXx', clap='....x.......x...', tom1='..............xx')],
   'euro disco de caixa de ritmos: semicolcheias retas'),
 F('Disco Funk', 108, [
   dict(kick='X..x..x.X..x..x.', snare='....X..g....X.g.', hatopen='..x...x...x...x.', hat='x.g.x.g.x.g.x.g.'),
   dict(kick='X..x..x.X..x..xx', snare='....X..g....X...', hatopen='..x...x...x...x.', hat='x.g.x.g.x.g.x.g.')],
   'disco-funk: bumbo sincopado sob o chimbal aberto'),
], 'Chic/Tony Thompson, Giorgio Moroder (linguagem)')

# ---------------- ELETRONICA ----------------
G('Eletrônica', ST(dyn=0.7, tim=0.45, back=0, push=0, ghost=0.9, acc=0.18), 0.0,
  dict(back='clap', open='hatopen'), [
 F('House', 124, [
   dict(kick='X...X...X...X...', clap='....X.......X...', hatopen='..x...x...x...x.', hat='x.g.x.g.x.g.x.g.'),
   dict(kick='X...X...X...X...', clap='....X.......X...', hatopen='..x...x...x...x.', hat='x.g.x.g.x.g.x.g.', ride='x...x...x...x...')],
   'house: four-on-the-floor, clap e chimbal aberto no contratempo'),
 F('Techno', 132, [
   dict(kick='X...X...X...X...', hat='..x...x...x...x.', ride='x.x.x.x.x.x.x.x.', clap='............X...'),
   dict(kick='X...X...X...X...', hat='..x...x...x...x.', ride='x.x.x.x.x.x.x.x.', tom1='..............x.')],
   'techno hipnotico: ride em colcheias e clap raro'),
 F('Drum and Bass', 174, [
   dict(kick='X.........x.....', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='X.........x...x.', snare='....X.......X.g.', hat='x.x.x.x.x.x.x.x.', hatopen='..............x.')],
   'dnb two-step: bumbo no 1 e no contratempo do 3, caixa 2 e 4'),
 F('UK Garage', 132, [
   dict(kick='X.........x.....', clap='....X.......X...', hat='x.g.x.g.x.g.x.g.', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X.........x...x.', clap='....X.......X...', hat='x.g.x.g.x.g.x.g.', shaker='gmgXgmgXgmgXgmgX')],
   'uk garage: two-step com swing pesado no chimbal'),
], 'Chicago house, Detroit techno, jungle/dnb (linguagem)')
GENRES[-1]['swing'] = 0.10

# ---------------- AFROBEAT ----------------
G('Afrobeat', ST(back=4, push=-3, ghost=0.65, acc=0.38), 0.06, dict(alt='ride'), [
 F('Afrobeat Clássico', 108, [
   dict(kick='X.....x...x.....', snare='....X..g..g.X.g.', hat='XgmgXgmgXgmgXgmg', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X.....x...x...x.', snare='....X..g..g.X...', hat='XgmgXgmgXgmgXgmg', shaker='gmgXgmgXgmgXgmgX', ride='..x...x...x...x.')],
   'afrobeat intertravado: quatro vozes independentes num kit so'),
 F('Afrobeat Lento', 92, [
   dict(kick='X.......x.......', snare='....X..g....X...', hat='x.g.x.g.x.g.x.g.', agogo='X..x....x..x....'),
   dict(kick='X.......x.....x.', snare='....X..g....X.g.', hat='x.g.x.g.x.g.x.g.', agogo='X..x....x.......')],
   'afrobeat lento com sino marcando o ciclo'),
 F('Highlife', 116, [
   dict(kick='X...X...X...X...', rim='..x...x...x...x.', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X...X...X...X..x', rim='..x...x...x..x.x', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX')],
   'highlife ganes: pulso leve e aro no contratempo'),
 F('Afrobeats Pop', 104, [
   dict(kick='X.....x.X.......', rim='....X.......X...', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X.....x.X.....x.', rim='....X.......X...', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX', clap='....x.......x...')],
   'afrobeats pop: figura 3+3+2 no bumbo e shaker continuo'),
], 'Tony Allen/Fela Kuti, highlife (linguagem)')

# ---------------- CUMBIA ----------------
G('Cumbia', ST(back=3, push=-2, acc=0.3), 0.0, dict(leader='shaker', alt='hat'), [
 F('Cumbia Clássica', 96, [
   dict(kick='X.....x.X.....x.', rim='..x...x...x...x.', shaker='gmgXgmgXgmgXgmgX', hat='x...x...x...x...'),
   dict(kick='X.....x.X.....xx', rim='..x...x...x..x.x', shaker='gmgXgmgXgmgXgmgX', hat='x...x...x...x...')],
   'cumbia: guacharaca continua, tambora no bumbo, aro no contratempo'),
 F('Cumbia Sonidera', 104, [
   dict(kick='X...X...X...X...', snare='....X.......X...', shaker='gmgXgmgXgmgXgmgX', hatopen='..x...x...x...x.'),
   dict(kick='X...X..xX...X...', snare='....X.......X...', shaker='gmgXgmgXgmgXgmgX', hatopen='..x...x...x...x.')],
   'sonidera mexicana: pulso de pista sobre a guacharaca'),
 F('Cumbia Villera', 112, [
   dict(kick='X..x..x.X..x..x.', clap='....X.......X...', hat='XxXxXxXxXxXxXxXx'),
   dict(kick='X..x..x.X..x..xx', clap='....X.......X...', hat='XxXxXxXxXxXxXxXx', tom1='..............xx')],
   'villera argentina: bumbo sincopado e clap de caixa de ritmos'),
 F('Merengue', 132, [
   dict(kick='X...X...X...X...', rim='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX', tamborim='..x...x...x...x.'),
   dict(kick='X...X...X...X..x', rim='x.x.x.x.x.x.x.xx', shaker='gmgXgmgXgmgXgmgX', tamborim='..x...x...x..x.x')],
   'merengue: tambora nos tempos e guira em semicolcheias'),
], 'cumbia colombiana/mexicana, merengue dominicano')

# ---------------- SALSA ----------------
# Clave son 3-2: passos 0,3,6 (lado 3) e 10,12 (lado 2) no ciclo de 16.
G('Salsa', ST(back=2, push=-3, acc=0.32), 0.0,
  dict(leader='ridebell', alt='agogo', back='rim', fill=['tom1', 'tom2', 'floor', 'snare']), [
 F('Salsa Clave 3-2', 96, [
   dict(kick='......x...x.....', rim='X..x..x...x.x...', ridebell='x.xx.x.xx.xx.x.x', hatfoot='....x.......x...'),
   dict(kick='......x...x...x.', rim='X..x..x...x.x...', ridebell='x.xx.x.xx.xx.x.x', hatfoot='....x.......x...', agogo='x...x...x...x...')],
   'salsa: cascara no sino, clave 3-2 no aro, tumbao no bumbo'),
 F('Salsa Clave 2-3', 92, [
   dict(kick='..x.......x.....', rim='..x.x...X..x..x.', ridebell='x.xx.x.xx.xx.x.x', hatfoot='....x.......x...'),
   dict(kick='..x.......x...x.', rim='..x.x...X..x..x.', ridebell='x.xx.x.xx.xx.x.x', hatfoot='....x.......x...')],
   'clave 2-3 invertendo o ciclo, cascara sustentando'),
 F('Cha-Cha-Chá', 116, [
   dict(kick='X.......X.......', rim='....x.......x...', shaker='gmgXgmgXgmgXgmgX', agogo='x...x...x...x...', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='X.......X.....x.', rim='....x.......x...', shaker='gmgXgmgXgmgXgmgX', agogo='x...x...x...x.x.', hat='x.x.x.x.x.x.x.x.')],
   'cha-cha-cha: guiro continuo e sino nos tempos'),
 F('Mambo', 108, [
   dict(kick='......x...x.....', snare='....X.......X...', ridebell='x.xx.x.xx.xx.x.x', agogo='..x...x...x...x.'),
   dict(kick='......x...x...x.', snare='....X.......X.xx', ridebell='x.xx.x.xx.xx.x.x', agogo='..x...x...x..x.x', crash='x...............')],
   'mambo de big band: cascara, caixa de banda e sino de vaca'),
], 'Tito Puente, Fania All-Stars (linguagem da clave)')

# ---------------- TANGO ----------------
G('Tango', ST(back=6, push=-2, ghost=0.7), 0.0, dict(alt='ride', back='rim'), [
 F('Tango Marcato', 112, [
   dict(kick='X...X...X...X...', rim='x...x...x...x...', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='X...X...X...X..x', rim='x...x...x...x.x.', hat='x.x.x.x.x.x.x.x.', floor='..............x.')],
   'marcato em quatro: pulso firme de milonga portenha'),
 F('Tango Síncopa', 104, [
   dict(kick='X.....x...x.....', rim='..x...x...x...x.', hat='x.g.x.g.x.g.x.g.', shaker='g.g.g.g.g.g.g.g.'),
   dict(kick='X.....x...x...x.', rim='..x...x...x..x.x', hat='x.g.x.g.x.g.x.g.', shaker='g.g.g.g.g.g.g.g.')],
   'sincopa 3+3+2 sobre o marcato'),
 F('Milonga', 128, [
   dict(kick='X..x....X..x....', rim='....x.......x...', hat='mmXmmmXmmmXmmmXm'),
   dict(kick='X..x....X..x..x.', rim='....x.......x.x.', hat='mmXmmmXmmmXmmmXm', tamborim='..x...x...x...x.')],
   'milonga campeira: figura habanera no bumbo'),
 F('Tango Nuevo', 96, [
   dict(kick='X.....x.........', snare='....X..g....X...', ride='x.x.x.x.x.x.x.x.', hatfoot='..x...x...x...x.'),
   dict(kick='X.....x...x.....', snare='....X..g....X.g.', ride='x.x.x.x.x.x.x.x.', hatfoot='..x...x...x...x.')],
   'tango nuevo: ride e pe de chimbal deslocado'),
], 'orquestras tipicas, Piazzolla (linguagem)')

# ---------------- FLAMENCO ----------------
# Bulerias: compas de 12 tempos = 2 compassos de 6/8 na grade (12 passos),
# acentos tradicionais em 3,6,8,10,12 (passos 2,5,7,9,11).
G('Flamenco', ST(back=2, push=-3, acc=0.36), 0.0,
  dict(leader='shaker', alt='tamborim', back='rim', low='floor'), [
 F('Bulerías', 150, [
   dict(floor='..X..X.X.X.X', rim='x.x.x.x.x.x.', shaker='gmgmgmgmgmgm', clap='..x..x.x.x.x'),
   dict(floor='..X..X.X.XXX', rim='x.x.x.x.x.x.', shaker='gmgmgmgmgmgm', clap='..x..x.x.x.x')],
   'bulerias: compas de 12 com acentos em 3,6,8,10,12 e palmas'),
 F('Rumba Flamenca', 112, [
   dict(kick='X..x..x.X..x..x.', rim='..x...x...x...x.', hat='mmXmmmXmmmXmmmXm', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X..x..x.X..x..xx', rim='..x...x...x..x.x', hat='mmXmmmXmmmXmmmXm', shaker='gmgXgmgXgmgXgmgX')],
   'rumba flamenca: ventilador no cajon, figura 3+3+2', meta=dict(leader='hat', alt='shaker', back='rim', low='kick')),
 F('Tangos Flamencos', 120, [
   dict(floor='X...X...X...X...', rim='..x...x...x...x.', clap='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX'),
   dict(floor='X...X...X...X..x', rim='..x...x...x..x.x', clap='x.x.x.x.x.x.x.xx', shaker='gmgXgmgXgmgXgmgX')],
   'tangos: palmas em colcheias sobre o pulso em quatro'),
 F('Soleá', 92, [
   dict(floor='..x..x.x.x.x', rim='x...x...x...', shaker='g.g.g.g.g.g.', tamborim='..x..x.x.x.x'),
   dict(floor='..x..x.x.xXX', rim='x...x...x...', shaker='g.g.g.g.g.g.', tamborim='..x..x.x.x.x')],
   'solea lenta: compas de 12 respirando, quase so palmas'),
], 'compas flamenco tradicional (bulerias/solea)')
GENRES[-1]['families'][0]['meter'] = '6/8'
GENRES[-1]['families'][3]['meter'] = '6/8'

# ---------------- GOSPEL ----------------
G('Gospel', ST(dyn=1.15, back=6, push=-3, ghost=0.65, acc=0.36), 0.06, dict(alt='ride'), [
 F('Gospel Chops', 104, [
   dict(kick='X.....x...x.....', snare='....X..g..g.X.g.', hat='XggxXggxXggxXggx'),
   dict(kick='X.....x...x...x.', snare='....X..g..g.X...', hat='XggxXggxXggxXggx', tom1='..............xx')],
   'gospel chops: ghosts densos e viradas curtas entre frases'),
 F('Gospel Shuffle', 96, [
   dict(kick='X.......X.......', snare='....X..g....X.g.', hat='X.x.X.x.X.x.X.x.', clap='....x.......x...'),
   dict(kick='X.......X.....x.', snare='....X..g....X...', hat='X.x.X.x.X.x.X.x.', clap='....x.......x...')],
   'shuffle de igreja com palmas no backbeat'),
 F('Gospel Balada', 68, [
   dict(kick='X...............', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X.......x.......', snare='....X.......X...', hat='x.x.x.x.x.x.x.x.', shaker='gmgXgmgXgmgXgmgX', ride='x...x...x...x...')],
   'balada gospel crescente, shaker costurando'),
 F('Gospel Funk', 112, [
   dict(kick='X..x....x..x....', snare='....X..g....X.g.', hat='XggxXggxXggxXggx', clap='....x.......x...'),
   dict(kick='X..x....x..x..x.', snare='....X..g....X...', hat='XggxXggxXggxXggx', clap='....x.......x...')],
   'gospel-funk: bumbo sincopado e palmas da congregacao'),
], 'igrejas negras americanas, bateristas de gospel moderno')

# ---------------- REGGAETON / DEMBOW ----------------
G('Reggaeton', ST(dyn=0.9, tim=0.6, back=2, push=-2, acc=0.26), 0.02,
  dict(back='clap', open='hatopen'), [
 F('Dembow Clássico', 96, [
   dict(kick='X...X...X...X...', clap='...x..x....x..x.', hat='x.x.x.x.x.x.x.x.'),
   dict(kick='X...X...X...X...', clap='...x..x....x..xx', hat='x.x.x.x.x.x.x.x.', hatopen='..............x.')],
   'dembow: caixa dividindo cada metade em 3+3+2 sobre o pulso'),
 F('Reggaeton Pop', 92, [
   dict(kick='X...X...X...X...', clap='...x..x....x..x.', hat='XxXxXxXxXxXxXxXx', shaker='gmgXgmgXgmgXgmgX'),
   dict(kick='X...X..xX...X...', clap='...x..x....x..x.', hat='XxXxXxXxXxXxXxXx', shaker='gmgXgmgXgmgXgmgX')],
   'reggaeton pop com shaker em semicolcheias'),
 F('Perreo', 100, [
   dict(kick='X..x..x.X..x..x.', snare='...x..x....x..x.', hat='x.x.x.x.x.x.x.x.', floor='X.......X.......'),
   dict(kick='X..x..x.X..x..xx', snare='...x..x....x..xx', hat='x.x.x.x.x.x.x.x.', floor='X.......X...x...')],
   'perreo pesado: surdo dobrando o dembow'),
 F('Moombahton', 108, [
   dict(kick='X.....x...x.....', clap='...x..x....x..x.', hat='x.g.x.g.x.g.x.g.', hatopen='..x...x...x...x.'),
   dict(kick='X.....x...x...x.', clap='...x..x....x..xx', hat='x.g.x.g.x.g.x.g.', hatopen='..x...x...x...x.')],
   'moombahton: dembow desacelerado com house no chimbal'),
], 'dembow panamenho/porto-riquenho (linguagem)')
