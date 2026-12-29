#!/usr/bin/env python3
"""OpenDrums - biblioteca de grooves expandida (browser estilo EZdrummer).

Estrutura: biblioteca/<Genero>/<Familia BPM>/<Secao>/<secao>-0N.json|.mid
Fonte: as 18 levadas aprovadas de ../build_grooves.py (desenho intocado nas
familias originais: a variante 01 de Intro/Verse/Chorus/Fills e exatamente a
grade aprovada). Familias novas e secoes derivadas (Pre Chorus, Bridge,
Pickups, Endings) nascem por variacao musical regra-based sobre essas grades:
densidade da peca lider, troca de peca lider, aberturas no fim da frase,
ghost notes antes do backbeat, antecipacoes de bumbo, meio-tempo, stop-time,
viradas descendentes e builds. Performance: humanize v2 (mesmos parametros
por estilo de ../humanize_v2.py), seed distinta por variante.
Deterministico: rodar de novo regenera a mesma biblioteca.
"""
import copy, json, math, os, random, shutil, struct, sys, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from build_grooves import GROOVES, STEPS, VEL, GM

HERE = os.path.dirname(os.path.abspath(__file__))
RANK = {'.': 0, 'g': 1, 'm': 2, 'x': 3, 'X': 4}
UNRANK = {v: k for k, v in RANK.items()}

# parametros do humanize v2 aprovado (copia fiel de ../humanize_v2.py STYLE)
STYLE = {
 'Rock': dict(dyn=1.0, tim=1.0, snare_back=9, kick_push=-2, ghost=0.85, hat_accent=0.30),
 'Pop': dict(dyn=0.8, tim=0.7, snare_back=3, kick_push=-1, ghost=0.9, hat_accent=0.22),
 'Worship': dict(dyn=1.1, tim=1.0, snare_back=11, kick_push=-2, ghost=0.8, hat_accent=0.26),
 'Bossa Nova': dict(dyn=1.0, tim=0.9, snare_back=4, kick_push=-4, ghost=0.7, hat_accent=0.20),
 'Samba': dict(dyn=1.1, tim=1.0, snare_back=2, kick_push=0, ghost=0.75, hat_accent=0.30),
 'Jazz': dict(dyn=1.2, tim=1.1, snare_back=6, kick_push=0, ghost=0.7, hat_accent=0.34),
 'Funk': dict(dyn=1.2, tim=0.9, snare_back=5, kick_push=-3, ghost=0.65, hat_accent=0.42),
 'Metal': dict(dyn=0.7, tim=0.45, snare_back=-1, kick_push=-1, ghost=0.9, hat_accent=0.18),
 'Percussão': dict(dyn=1.1, tim=1.0, snare_back=6, kick_push=-2, ghost=0.75, hat_accent=0.30),
}
SECTION_DYN = {'Intro': 0.80, 'Verse': 0.88, 'Pre Chorus': 0.91, 'Chorus': 0.94,
               'Bridge': 0.85, 'Fills': 0.90, 'Pickups': 0.88, 'Endings': 0.95}
SAMBA_PROFILE = [0, 7, -9, -14]
SECTIONS = ['Intro', 'Verse', 'Pre Chorus', 'Chorus', 'Bridge', 'Fills', 'Pickups', 'Endings']

# meta musical por levada aprovada: peca lider, lider alternativo (abertura),
# backbeat, peca grave, pecas de virada (agudo->grave), acento de frase
META = {
 'Rock Estrada':      dict(leader='hat', alt='ride', open='hatopen', back='snare', low='kick', fill=['snare', 'tom1', 'tom2', 'floor'], accent='crash'),
 'Rock Arrastado':    dict(leader='hat', alt='ride', open='hatopen', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Pop Pista Leve':    dict(leader='hat', alt='hatopen', open='hatopen', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Pop Sincopado':     dict(leader='hat', alt='ride', open='hatopen', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Worship Anthem':    dict(leader='hat', alt='ride', open='ride', back='snare', low='kick', fill=['floor', 'tom1', 'snare'], accent='crash'),
 'Worship Balada 6/8': dict(leader='hat', alt='ride', open='ride', back='snare', low='kick', fill=['tom1', 'floor', 'snare'], accent='crash'),
 'Bossa Classica':    dict(leader='hat', alt='ride', open='ride', back='rim', low='kick', fill=['rim', 'snare', 'tom1', 'floor'], accent=None),
 'Bossa Moderna':     dict(leader='ride', alt='hat', open='ridebell', back='rim', low='kick', fill=['snare', 'tom1', 'floor'], accent=None),
 'Samba de Enredo':   dict(leader='tamborim', alt='agogo', open='agogo', back='surdo1', low='surdo2', fill=['caixa', 'tamborim', 'repique'], accent='crash'),
 'Pagode':            dict(leader='tamborim', alt='repique', open='agogo', back='surdo1', low='surdo2', fill=['repique', 'caixa', 'tamborim'], accent=None),
 'Jazz Swing':        dict(leader='ride', alt='hat', open='ridebell', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Jazz Valsa':        dict(leader='ride', alt='hat', open='ridebell', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Funk Classico':     dict(leader='hat', alt='ride', open='hatopen', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Funk Linear':       dict(leader='hat', alt='ride', open='hatopen', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Metal Galope':      dict(leader='hat', alt='ride', open='ridebell', back='snare', low='kick', fill=['snare', 'tom1', 'floor'], accent='crash'),
 'Thrash Direto':     dict(leader='hat', alt='ridebell', open='ridebell', back='snare', low='kick', fill=['tom1', 'tom2', 'floor'], accent='crash'),
 'Cajón Acústico':    dict(leader='cajon_tap', alt='shaker', open='shaker', back='cajon_slap', low='cajon_bass', fill=['cajon_slap', 'cajon_tap', 'cajon_bass'], accent=None),
 'Bobobo Ensemble':   dict(leader='bobobo_tenor', alt='shaker', open='shaker', back='bobobo_tenor2', low='bobobo_bass', fill=['bobobo_tenor', 'bobobo_tenor2', 'bobobo_bass'], accent=None),
}
GENRE = {'Bossa Nova': 'Bossa'}  # nome de pasta pedido; estilo interno segue 'Bossa Nova'

# familias novas: (nome, bpm, levada-fonte, carater, descricao)
# carater: leader_map troca peca lider; density -1/+1; kick_beats bumbo nos tempos;
# kick_extra antecipacoes; halftime caixa so no meio do compasso; back_map troca backbeat
NEW_FAMILIES = [
 ('Rock', 'Rock Direto', 132, 'Rock Estrada', dict(leader_map={'hat': 'ride'}, density=1, kick_extra=True, signature=('hatfoot','beats','m')), 'ride conduzindo, bumbo mais presente, andamento de estrada rapida'),
 ('Rock', 'Rock Balada', 72, 'Rock Arrastado', dict(density=-1, back_map={'snare': 'rim'}, signature=('shaker','eighths','g')), 'balada de rim click, chimbal espacado, muito ar'),
 ('Pop', 'Pop Acústico', 82, 'Pop Pista Leve', dict(leader_map={'hat': 'shaker', 'hatopen': 'shaker'}, density=-1, back_map={'snare': 'rim', 'clap': 'rim'}, signature=('hatfoot','backbeat','m')), 'shaker e rim click, versao acustica do four-on-the-floor'),
 ('Pop', 'Pop Disco', 118, 'Pop Pista Leve', dict(density=1, kick_beats=True, signature=('clap','backbeat','x')), 'disco: bumbo nos 4 tempos, chimbal em semicolcheias com abertura'),
 ('Worship', 'Worship Build', 74, 'Worship Anthem', dict(leader_map={'hat': 'tom1'}, density=1, signature=('shaker','eighths','g')), 'tons conduzindo o build, refrao lavado maior'),
 ('Worship', 'Worship Íntimo', 66, 'Worship Anthem', dict(leader_map={'hat': 'shaker', 'ride': 'hat'}, density=-1, back_map={'snare': 'rim'}, signature=('hatfoot','backbeat','g')), 'intimo: shaker, rim click, refrao contido'),
 ('Bossa', 'Bossa Lenta', 68, 'Bossa Classica', dict(density=-1, signature=('shaker','eighths','g')), 'bossa lenta e espacada, desenho de rim classico respirando'),
 ('Bossa', 'Bossa Samba-Jazz', 112, 'Bossa Moderna', dict(leader_map={'ride': 'ridebell'}, density=1, signature=('shaker','sixteenths','g')), 'samba-jazz: sino do ride, ghosts mais presentes'),
 ('Samba', 'Samba Partido Alto', 92, 'Pagode', dict(leader_map={'tamborim': 'repique'}, density=1, signature=[('agogo',[0,6,8],'m'),('repique',[3,11],'g')]), 'partido alto: repique conduz, caixa costura'),
 ('Samba', 'Samba Escola Leve', 108, 'Samba de Enredo', dict(density=-1, signature=('repique',[14],'m')), 'escola leve: mesma marcacao, caixa e shaker mais espacados'),
 ('Jazz', 'Jazz Bop', 176, 'Jazz Swing', dict(density=1, signature=('snare',[7,15],'m')), 'bop rapido: comping mais ativo sobre o spang-a-lang'),
 ('Jazz', 'Jazz Balada', 72, 'Jazz Swing', dict(density=-1, signature=('shaker','eighths','g')), 'balada de jazz: ride espacado, comping raro'),
 ('Funk', 'Funk Soul', 88, 'Funk Classico', dict(density=-1, signature=('shaker','eighths','g')), 'soul arrastado: chimbal em colcheias, ghosts suaves'),
 ('Funk', 'Funk Disco', 116, 'Funk Classico', dict(leader_map={'hat': 'hatopen'}, density=1, kick_beats=True, signature=('clap','backbeat','x')), 'funk-disco: chimbal aberto, bumbo nos tempos'),
 ('Metal', 'Metal Doom', 72, 'Metal Galope', dict(density=-1, halftime=True, signature=[('floor','half','X'),('crash',[0],'x')]), 'doom em meio-tempo: caixa so no 3, peso espacado'),
 ('Metal', 'Metal Groove', 124, 'Metal Galope', dict(leader_map={'hat': 'ridebell'}, kick_extra=True, signature=('snare',[7,15],'g')), 'groove metal: sino do ride, bumbo sincopado'),
 ('Percussão', 'Cajón Rumba', 104, 'Cajón Acústico', dict(leader_map={'cajon_tap': 'shaker'}, density=1, signature=('shaker','sixteenths','g')), 'cajon de rumba com shaker conduzindo'),
 ('Percussão', 'Afro Ensemble', 96, 'Bobobo Ensemble', dict(leader_map={'bobobo_tenor': 'shaker'}, density=1, signature=[('bobobo_tenor2',[14],'m'),('bobobo_tenor',[6,14],'m')]), 'ensemble afro: shaker na frente, tenores respondem'),
]

# ---------------- grade: helpers ----------------
def to_grid(bars):
    return [{p: list(g) for p, g in bar.items()} for bar in bars]
def clone(bars):
    return [{p: list(g) for p, g in bar.items()} for bar in bars]
def ensure(bar, piece, S):
    if piece not in bar: bar[piece] = ['.'] * S
    return bar[piece]
def put(bar, piece, step, ch, S):
    g = ensure(bar, piece, S)
    if 0 <= step < S and RANK[ch] > RANK[g[step]]: g[step] = ch
def put_force(bar, piece, step, ch, S):
    g = ensure(bar, piece, S)
    if 0 <= step < S: g[step] = ch
def clean(bars):
    return [{p: g for p, g in bar.items() if any(c != '.' for c in g)} for bar in bars]
def swap(bars, a, b):
    if a == b: return bars
    for bar in bars:
        if a in bar:
            g = bar.pop(a)
            if b in bar:
                bar[b] = [UNRANK[max(RANK[x], RANK[y])] for x, y in zip(bar[b], g)]
            else:
                bar[b] = g
    return bars
def strip_ghosts(bars):
    for bar in bars:
        for g in bar.values():
            for i, c in enumerate(g):
                if c == 'g': g[i] = '.'
    return bars
def thin(bars, pieces, keep_mod):
    for bar in bars:
        for p in pieces:
            if p in bar:
                for i in range(len(bar[p])):
                    if i % keep_mod: bar[p][i] = '.'
    return bars
def densify(bars, piece, S, ch='g'):
    for bar in bars:
        g = ensure(bar, piece, S)
        for i in range(S):
            if g[i] == '.': g[i] = ch if i % 2 else 'm'
    return bars
def beats(meter, S):
    step = {'4/4': 4, '3/4': 4, '6/8': 3}[meter]
    return list(range(0, S, step)), step
def backbeat_steps(meter, S):
    return {'4/4': [4, 12], '3/4': [4, 8], '6/8': [3, 9]}[meter]

def signature_steps(spec, meter, S):
    if isinstance(spec, list): return [i for i in spec if i < S]
    bs, _ = beats(meter, S)
    return {'beats': bs, 'backbeat': backbeat_steps(meter, S),
            'eighths': list(range(0, S, 2)), 'sixteenths': list(range(S)),
            'half': [S // 2]}[spec]

def apply_signature(bars, meter, S, ch, first_only=False):
    if not ch or 'signature' not in ch: return bars
    sigs = ch['signature'] if isinstance(ch['signature'], list) else [ch['signature']]
    for piece, spec, char in sigs:
        for bar in (bars[:1] if first_only else bars):
            for st in signature_steps(spec, meter, S):
                put(bar, piece, st, char, S)
    return bars

# ---------------- carater da familia ----------------
def apply_character(bars_by_sec, meta, meter, S, ch):
    if not ch: return bars_by_sec
    leader = ch.get('leader_map', {}).get(meta['leader'], meta['leader'])
    back = ch.get('back_map', {}).get(meta['back'], meta['back'])
    for sec, bars in bars_by_sec.items():
        for a, b in ch.get('leader_map', {}).items(): swap(bars, a, b)
        for a, b in ch.get('back_map', {}).items(): swap(bars, a, b)
        if ch.get('density', 0) < 0:
            strip_ghosts(bars)
            thin(bars, [leader, 'shaker', 'caixa', 'hat'], 2)
        if ch.get('density', 0) > 0 and sec in ('verse', 'chorus', 'intro'):
            densify(bars, leader, S)
            for bar in bars:  # ghosts antes do backbeat
                for st in backbeat_steps(meter, S):
                    put(bar, back, st - 1, 'g', S)
        if ch.get('kick_beats'):
            bs, _ = beats(meter, S)
            for bar in bars:
                for st in bs: put(bar, meta['low'], st, 'X', S)
        if ch.get('kick_extra') and sec in ('verse', 'chorus'):
            for bar in bars:
                put(bar, meta['low'], S - 2, 'x', S)
                put(bar, meta['low'], S // 2 - 2, 'm', S)
        apply_signature(bars, meter, S, ch)
        if ch.get('halftime') and sec in ('verse', 'chorus', 'intro'):
            for bar in bars:
                if back in bar:
                    g = bar[back]
                    for i in range(S):
                        if i != S // 2: g[i] = '.'
                    g[S // 2] = 'X'
    return bars_by_sec

def echo_low(bar, base, meta, S):
    """Assinatura da levada-fonte: eco suave do desenho do grave do verso."""
    g = base['verse'][0].get(meta['low'])
    if g:
        for i, c in enumerate(g):
            if c != '.' and i:
                put(bar, meta['low'], i, 'm', S)

def stamp_character(bars, sec, meta, meter, S, ch):
    """Carimbo do carater da familia nova nas secoes construidas do meta
    (Fills/Pickups/Endings), para nao clonarem a familia-fonte."""
    if not ch:
        return bars
    apply_signature(bars, meter, S, ch, first_only=(sec == 'Endings'))
    if sec not in ('Fills', 'Pickups', 'Endings', 'Pre Chorus', 'Bridge'):
        return clean(bars)
    bs, _ = beats(meter, S)
    if ch.get('density', 0) > 0:
        for bar in bars[:1]:
            g = ensure(bar, meta['leader'], S)
            for i in range(1, S, 2):
                if g[i] == '.': g[i] = 'g'
    if ch.get('density', 0) < 0:
        for bar in bars:
            for p in (meta['leader'], meta['fill'][0]):
                if p in bar:
                    for i in range(S):
                        if i % 2: bar[p][i] = '.'
            if meta['leader'] in bar:  # lider apaga depois do meio
                for i in range(S // 2 + 1, S):
                    if i not in bs: bar[meta['leader']][i] = '.'
    if ch.get('kick_beats'):
        for st in bs: put(bars[0], meta['low'], st, 'x', S)
    if ch.get('kick_extra'):
        put(bars[0], meta['low'], S - 2, 'x', S)
    if ch.get('halftime'):
        for bar in bars:
            if meta['back'] in bar:
                for i in range(S):
                    if i != S // 2 and i: bar[meta['back']][i] = '.'
    return clean(bars)

# ---------------- secoes derivadas ----------------
def derive(sec, var, base, meta, meter, S):
    """Retorna (bars, descricao PT da variacao). var 1..3."""
    intro, verse, chorus, fill = (clone(base[s]) for s in ('intro', 'verse', 'chorus', 'fill'))
    bs, bstep = beats(meter, S)
    bb = backbeat_steps(meter, S)
    L, ALT, OP, BK, LOW, FILL, ACC = (meta[k] for k in ('leader', 'alt', 'open', 'back', 'low', 'fill', 'accent'))
    half = S // 2
    if sec == 'Intro':
        if var == 1: return intro, 'intro original da levada'
        if var == 2:
            b = strip_ghosts(intro)
            thin(b, [L, ALT, OP, 'shaker', 'caixa'], 2)  # lider em colcheias
            keep = {L, ALT, OP, LOW, 'shaker'}
            b = [{p: g for p, g in bar.items() if p in keep} for bar in b]
            return clean(b), 'intro esparsa: so grave e lider, backbeat entra depois'
        b = swap(intro, L, ALT)
        keep = {L, ALT, OP, LOW, BK}  # bar1 so lider+grave; a banda entra no bar2
        b[0] = {p: g for p, g in b[0].items() if p in keep}
        for p in (L, ALT, FILL[0]):  # abre espaco p/ a chamada ser audivel
            if p in b[-1]:
                for st in range(S - 4, S): b[-1][p][st] = '.'
        for i, st in enumerate(range(S - 4, S)): put_force(b[-1], FILL[0], st, 'm.xx'[i], S)
        if ACC: put(b[0], ACC, 0, 'x', S)
        return clean(b), f'intro com {ALT} conduzindo e chamada no fim do 2o compasso'
    if sec == 'Verse':
        if var == 1: return verse, 'verso original da levada'
        if var == 2:
            b = strip_ghosts(verse); thin(b, [L, ALT, 'shaker', 'caixa'], 2)
            if LOW in b[0]:  # grave simplificado no 1o compasso; 2o mantem a assinatura
                for i in range(S):
                    if i not in bs: b[0][LOW][i] = '.'
            if BK != 'rim':  # comping fora do backbeat sai se o backbeat existe
                for bar in b:
                    if BK in bar and any(bar[BK][i] != '.' for i in bb):
                        for i in range(S):
                            if i not in bb: bar[BK][i] = '.'
            for bar in b:  # lider so no contratempo -> esparso move p/ os tempos
                g = bar.get(L)
                if g and not any(g[i] != '.' for i in bs) and any(c != '.' for c in g):
                    shift = bstep // 2
                    bar[L] = [g[(i + shift) % S] for i in range(S)]
            keep = {L, ALT, OP, LOW, BK}  # respostas secundarias so nos tempos
            for bar in b:
                for p, g in bar.items():
                    if p not in keep:
                        for i in range(S):
                            if i not in bs: g[i] = '.'
            # lider respira: 1o compasso so 1 e 3, 2o volta aos tempos
            if L in b[0]:
                for i in range(S):
                    if i not in (0, half): b[0][L][i] = '.'
            if len(b) > 1 and L in b[1]:
                for i in range(S):
                    if i not in bs: b[1][L][i] = '.'
            return clean(b), 'verso esparso: lider respirando no 1o compasso, grave simplificado'
        b = densify(verse, L, S)
        for bar in b:
            for st in bb:
                put(bar, BK, st - 1, 'g', S)
                put(bar, BK, st + 1, 'g', S)  # drag depois do backbeat
            put(bar, LOW, S - 2, 'x', S)
        if L == 'hat':  # abertura no fim da frase
            g = b[-1].get('hat')
            if g and g[S - 1] != '.': swap([b[-1]], 'hat', 'hatopen') if False else None
            if g:
                last = max([i for i, c in enumerate(g) if c != '.'] or [S - 2])
                ch = g[last]; g[last] = '.'
                put_force(b[-1], 'hatopen', last, ch, S)
        return clean(b), 'verso denso: lider em semicolcheias, ghosts e antecipacao no fim'
    if sec == 'Pre Chorus':
        if var == 1:
            b = swap(verse, L, OP)
            for st in bs: put(b[-1], LOW, st, 'X', S)
            for i, st in enumerate(range(S - 4, S)): put_force(b[-1], BK, st, 'mmxx'[i], S)
            return clean(b), 'pre-refrao abrindo: lider aberto, grave nos tempos, build de caixa'
        if var == 2:
            b = strip_ghosts(verse); thin(b, [L, ALT], bstep); thin([b[0]], [L, ALT], bstep)
            densify([b[-1]], L, S, 'm')
            for bar in b:
                if BK in bar:
                    for i in range(S):
                        if i != half: bar[BK][i] = '.'
                    bar[BK][half] = 'X'
                put(bar, FILL[-1], 0, 'x', S); put(bar, FILL[-1], half, 'x', S)
            return clean(b), 'pre-refrao em meio-tempo que densifica no 2o compasso'
        b = strip_ghosts(verse); thin(b, [L, ALT, 'shaker', 'caixa'], bstep)
        for i, st in enumerate(range(half, S)):
            put_force(b[-1], FILL[min(i // max(1, (S - half) // len(FILL)), len(FILL) - 1)], st, 'x', S)
        put(b[-1], LOW, 0, 'X', S)
        return clean(b), 'pre-refrao contido com virada descendente na segunda metade'
    if sec == 'Chorus':
        if var == 1: return chorus, 'refrao original da levada'
        if var == 2:
            # alterna o lider do refrao: se quem conduz e o ALT, volta pro L
            present = {p for bar in chorus for p in bar}
            b = strip_ghosts(swap(chorus, ALT, L) if ALT in present and L not in present
                             else swap(chorus, L, ALT))
            thin([b[0]], [ALT, L], bstep)  # respiro do lider no 1o compasso
            if ACC: put(b[-1], ACC, half, 'x', S)
            for bar in b:
                for st in bs: put(bar, LOW, st, 'm', S)
            return clean(b), 'refrao com lider alternado, respiro no 1o compasso e acento no meio do 2o'
        b = densify(chorus, L, S)
        for bar in b:
            for st in bb:
                put(bar, BK, st - 1, 'g', S)
                put(bar, BK, st + 1, 'g', S)
            put(bar, LOW, half - 2, 'x', S); put(bar, LOW, S - 2, 'x', S)
        if ACC: put(b[-1], ACC, S - bstep, 'x', S)
        return clean(b), 'refrao denso: lider cheio, ghosts, grave sincopado'
    if sec == 'Bridge':
        if var == 1:
            b = strip_ghosts(verse); thin(b, [L, ALT, 'shaker', 'caixa'], bstep)
            for bar in b:
                if BK in bar:
                    for i in range(S):
                        if i != half: bar[BK][i] = '.'
                put_force(bar, BK, half, 'X', S)
                put(bar, FILL[-1], 0, 'x', S)
            return clean(b), 'ponte em meio-tempo: backbeat so no meio do compasso'
        if var == 2:
            alt_back = {'snare': 'rim', 'rim': 'snare', 'cajon_slap': 'cajon_tap',
                        'bobobo_tenor2': 'bobobo_tenor', 'surdo1': 'repique'}.get(BK, BK)
            b = swap(strip_ghosts(verse), BK, alt_back)
            thin(b, [L, ALT], 2)
            for bar in b:
                put(bar, FILL[-1], half - 2, 'm', S); put(bar, FILL[-1], S - 2, 'm', S)
            return clean(b), f'ponte de {alt_back} com respostas graves no fim de cada metade'
        b = strip_ghosts(verse)
        stops = [0, half - 2, half] if S == 16 else [0, half]
        for i in range(S):
            if i not in stops:
                for g in b[0].values(): g[i] = '.'
        for st in stops:
            put_force(b[0], LOW, st, 'X', S); put_force(b[0], BK, st, 'X', S)
            if ACC: put_force(b[0], ACC, st, 'x', S)
        thin([b[-1]], [L, ALT], 2)
        for i, st in enumerate(range(S - 4, S)): put_force(b[-1], BK, st, 'mmxx'[i], S)
        return clean(b), 'ponte stop-time: unissonos e build de volta'
    if sec == 'Fills':
        if var == 1: return fill, 'virada original da levada'
        if var == 2:
            bar = {}
            seg = S // len(FILL)
            for j, piece in enumerate(FILL):
                for st in range(j * seg, S if j == len(FILL) - 1 else (j + 1) * seg):
                    put_force(bar, piece, st, 'x' if st % 2 == 0 else 'm', S)
            put_force(bar, LOW, 0, 'X', S)
            for st in bs: put(bar, L, st, 'm', S)
            echo_low(bar, base, meta, S)
            return clean([bar]), 'virada descendente pelas pecas, lider marcando os tempos'
        bar = {}
        ramp = 'ggmm' + 'x' * max(0, S - 8) + 'XXXX'
        for st in range(S - 4): put_force(bar, FILL[0], st, ramp[st], S)
        put_force(bar, FILL[-2], S - 4, 'X', S); put_force(bar, FILL[-2], S - 3, 'X', S)
        put_force(bar, FILL[-1], S - 2, 'X', S); put_force(bar, FILL[-1], S - 1, 'X', S)
        put_force(bar, LOW, 0, 'X', S); put_force(bar, LOW, half, 'x', S)
        for st in bs: put(bar, L, st, 'm', S)
        echo_low(bar, base, meta, S)
        return clean([bar]), 'virada build: semicolcheias em crescendo ate a peca grave'
    if sec == 'Pickups':
        if var == 1:
            b = [strip_ghosts(verse)[0]]; thin(b, [L, ALT], 2)
            for i, st in enumerate(range(S - 4, S)): put_force(b[0], BK, st, 'mmxx'[i], S)
            return clean(b), 'pickup de um tempo: verso esparso e chamada final'
        if var == 2:
            bar = {}
            for st in bs: put_force(bar, L, st, 'm', S)
            put_force(bar, LOW, 0, 'X', S)
            echo_low(bar, base, meta, S)
            for i, st in enumerate(range(S - 6, S)):
                put_force(bar, FILL[0] if i < 4 else FILL[-1], st, 'ggmmxx'[i], S)
            return clean([bar]), 'pickup longo: so lider nos tempos e subida de 6 passos'
        b = [densify(verse, L, S)[0]]
        put(b[0], LOW, S - 2, 'x', S); put(b[0], BK, S - 1, 'g', S)
        if ACC: put(b[0], ACC, S - bstep, 'm', S)
        return clean(b), 'pickup cheio: verso denso com antecipacao e acento final'
    if sec == 'Endings':
        if var == 1:
            b = [{}, {}]
            put_force(b[0], LOW, 0, 'X', S); put_force(b[0], FILL[-1], 0, 'X', S)
            if ACC: put_force(b[0], ACC, 0, 'X', S)
            for st in bs[1:]: put_force(b[0], L, st, 'm', S)
            put_force(b[0], BK, half, 'x', S)
            echo_low(b[0], base, meta, S)
            put_force(b[1], LOW, 0, 'm', S)
            if ACC: put_force(b[1], ACC, 0, 'm', S)
            put_force(b[1], FILL[-1], 0, 'm', S)
            return clean(b), 'final classico: unissono, respiro e golpe final suave'
        if var == 2:
            fbar, _ = derive('Fills', 2, base, meta, meter, S)
            b = [fbar[0], {}]
            put_force(b[1], LOW, 0, 'X', S); put_force(b[1], BK, 0, 'X', S)
            put_force(b[1], FILL[-1], 0, 'X', S)
            if ACC: put_force(b[1], ACC, 0, 'X', S)
            return clean(b), 'final com virada descendente e unissono de resolucao'
        b = [{}, {}]
        for st in (0, half):
            put_force(b[0], LOW, st, 'X', S); put_force(b[0], BK, st, 'X', S)
            if ACC: put_force(b[0], ACC, st, 'x', S)
        for st, ch in zip(bs, 'xmg.'):
            if ch != '.': put_force(b[0], L, st, ch, S)
        put_force(b[1], LOW, 0, 'X', S); put_force(b[1], FILL[-1], 0, 'X', S)
        if ACC: put_force(b[1], ACC, 0, 'X', S)
        put_force(b[1], BK, half, 'g', S)
        echo_low(b[0], base, meta, S)
        return clean(b), 'final stop-time: dois unissonos, lider apagando e eco final'
    raise ValueError(sec)

# ---------------- humanize v2 (generalizado p/ 1 secao) ----------------
class AR:
    def __init__(self, rng, rho=0.65, sigma=1.0):
        self.rng, self.rho, self.sigma, self.x = rng, rho, sigma, 0.0
    def next(self):
        self.x = self.rho * self.x + math.sqrt(1 - self.rho ** 2) * self.rng.gauss(0, self.sigma)
        return self.x

def humanize(style, seed, meter, bpm, swing, sec, bars):
    S = STEPS[meter]
    spb = 60.0 / bpm
    step_dur = spb / 4 if meter in ('4/4', '3/4') else spb / 3
    P = STYLE[style]
    rng = random.Random(seed)
    bar_energy, e_ar = [], AR(rng, rho=0.55, sigma=0.06)
    for i in range(len(bars)):
        bar_energy.append(1.0 + e_ar.next() + (0.02 if i % 2 == 1 else 0.0))
    vel_ar, tim_ar, pos_offset, hit_count = {}, {}, {}, {}
    def ar(store, piece, rho, sigma):
        if piece not in store: store[piece] = AR(rng, rho, sigma)
        return store[piece].next()
    events = []
    for bar_no, bar in enumerate(bars):
        for piece, grid in bar.items():
            for i, ch in enumerate(grid):
                if ch == '.': continue
                base = VEL[ch]; beat = i % 4 == 0; eighth = i % 2 == 0
                vel = base * SECTION_DYN[sec] * bar_energy[bar_no]
                if sec in ('Fills', 'Pickups'):
                    vel *= 0.88 + 0.30 * (i / max(S - 1, 1))
                if sec == 'Endings' and bar_no == len(bars) - 1:
                    vel *= 0.92
                if ch == 'g': vel *= P['ghost']
                if piece in ('hat', 'hatopen', 'ride', 'shaker', 'caixa', 'tamborim'):
                    if beat: vel *= 1 + P['hat_accent'] * 0.5
                    elif eighth: vel *= 1 - P['hat_accent'] * 0.35
                    else: vel *= 1 - P['hat_accent'] * 0.8
                if piece in ('kick', 'surdo1', 'surdo2', 'cajon_bass', 'bobobo_bass'):
                    vel *= 1.05 if beat else 0.92
                if piece in ('snare', 'caixa', 'cajon_slap') and beat and ch == 'X':
                    vel *= 1.04
                n = hit_count.get(piece, 0); hit_count[piece] = n + 1
                if piece == 'kick' and style == 'Metal':
                    vel *= 1.0 if n % 2 == 0 else 0.93
                if sec == 'Fills' and piece in ('snare', 'tom1', 'tom2', 'floor', 'caixa'):
                    vel *= 1.0 if n % 2 == 0 else 0.94
                vel *= 1 + ar(vel_ar, piece, 0.65, 0.09) * P['dyn']
                if vel > 0.85: vel = 0.85 + 0.13 * (1 - math.exp(-(vel - 0.85) / 0.13))
                vel = max(0.05, min(vel, 0.98))
                t = 0.25 + (bar_no * S + i) * step_dur
                if swing and i % 4 == 2: t += swing * step_dur
                off = 0.0
                if piece in ('snare', 'cajon_slap') and beat and ch == 'X': off += P['snare_back']
                elif piece in ('snare', 'caixa') and ch == 'g': off -= 3
                if piece in ('kick', 'cajon_bass', 'bobobo_bass'):
                    off += P['kick_push'] if beat else P['kick_push'] - 3
                if piece in ('hat', 'hatopen') and style in ('Funk', 'Pop'): off -= 3
                if piece == 'ride' and style == 'Jazz': off += 4 if beat else 0
                if style == 'Samba' and piece in ('caixa', 'tamborim', 'shaker', 'agogo'):
                    off += SAMBA_PROFILE[i % 4] * (100.0 / bpm)
                    if piece == 'tamborim': off -= 5
                if style == 'Bossa Nova' and piece == 'kick' and not beat: off -= 6
                if sec in ('Fills', 'Pickups'): off -= 6 * (i / max(S - 1, 1))
                off += (0.75 - vel) * 6
                off *= P['tim']
                key = (bar_no, i)
                if key not in pos_offset:
                    pos_offset[key] = rng.gauss(0, 2.2) * P['tim'] * (0.4 if beat else 1.0)
                off = pos_offset[key] + max(-11.0, min(11.0, off))
                off += ar(tim_ar, piece, 0.6, 2.6) * P['tim'] * (0.45 if beat else 1.0)
                t += off / 1000.0
                events.append(dict(section=sec, bar=bar_no + 1, step=i, piece=piece,
                                   midi_note=GM[piece], velocity=round(vel, 3),
                                   time_sec=round(t, 4), timing_offset_ms=round(off, 2), rr=n))
    events.sort(key=lambda e: e['time_sec'])
    return events, step_dur

def write_midi(path, meter, bpm, events, step_dur):
    ppq = 480
    msgs = []
    us = int(60_000_000 / (bpm * 1.5 if meter == '6/8' else bpm))
    msgs.append((0, b'\xff\x51\x03' + us.to_bytes(3, 'big')))
    num, den = map(int, meter.split('/'))
    msgs.append((0, bytes([0xff, 0x58, 4, num, int(math.log2(den)), 24, 8])))
    for e in events:
        tick = int(round((e['time_sec'] - 0.25) / step_dur * (ppq // 4 if meter != '6/8' else ppq // 2)))
        v = max(1, min(127, int(e['velocity'] * 127)))
        msgs.append((max(tick, 0), bytes([0x99, e['midi_note'], v])))
        msgs.append((max(tick, 0) + 60, bytes([0x89, e['midi_note'], 0])))
    msgs.sort(key=lambda m: m[0])
    def vlq(n):
        b = [n & 0x7f]; n >>= 7
        while n: b.append((n & 0x7f) | 0x80); n >>= 7
        return bytes(reversed(b))
    track, last = b'', 0
    for tick, data in msgs:
        track += vlq(tick - last) + data; last = tick
    track += vlq(0) + b'\xff\x2f\x00'
    with open(path, 'wb') as f:
        f.write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, ppq))
        f.write(b'MTrk' + struct.pack('>I', len(track)) + track)

# ---------------- metadados ----------------
HAND = {'hat': 'direita', 'hatopen': 'direita', 'ride': 'direita', 'ridebell': 'direita',
        'tamborim': 'direita', 'shaker': 'direita', 'agogo': 'direita', 'rim': 'esquerda',
        'snare': 'esquerda', 'caixa': 'ambas', 'repique': 'ambas', 'surdo1': 'ambas',
        'surdo2': 'ambas', 'cajon_tap': 'ambas', 'cajon_slap': 'ambas',
        'bobobo_tenor': 'ambas', 'bobobo_tenor2': 'ambas', 'tom1': 'ambas', 'floor': 'ambas'}
def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return '-'.join(s.replace('/', ' ').split())
def desenho(bars, meta):
    parts = []
    for piece in dict.fromkeys([meta['leader'], meta['low'], meta['back']]):
        grids = [''.join(bar.get(piece, ['.'] * len(next(iter(bar.values()))))) if bar else '' for bar in bars]
        if any(any(c != '.' for c in g) for g in grids):
            parts.append(f"{piece}:{'|'.join(grids)}")
    return ' '.join(parts)
def leader_of(bars, meta):
    counts = {}
    for bar in bars:
        for p, g in bar.items():
            counts[p] = counts.get(p, 0) + sum(c != '.' for c in g)
    cands = [meta['leader'], meta['alt'], meta['open'], 'shaker', 'hat', 'ride', 'tamborim']
    present = [c for c in cands if counts.get(c)]
    return max(present, key=lambda c: counts[c]) if present else meta['leader']

def main():
    by_name = {g['name']: g for g in GROOVES}
    families = []
    for g in GROOVES:  # 18 aprovadas = primeiras familias, desenho intocado
        families.append(dict(genre=GENRE.get(g['style'], g['style']), name=g['name'],
                             bpm=g['bpm'], source=g['name'], character=None,
                             desc=g['note'], original=True))
    for genre, name, bpm, source, character, desc in NEW_FAMILIES:
        families.append(dict(genre=genre, name=name, bpm=bpm, source=source,
                             character=character, desc=desc, original=False))
    # limpa apenas pastas de genero geradas (preserva scripts/MANIFEST)
    for genre in {f['genre'] for f in families}:
        d = os.path.join(HERE, genre)
        if os.path.isdir(d): shutil.rmtree(d)
    index = []
    for fam in families:
        src = by_name[fam['source']]
        meta = copy.deepcopy(META[fam['source']])
        meter, S = src['meter'], STEPS[src['meter']]
        base = {s: to_grid(src['sections'][s]) for s in ('intro', 'verse', 'chorus', 'fill')}
        if fam['character']:
            base = apply_character(base, meta, meter, S, fam['character'])
            for a, b in fam['character'].get('leader_map', {}).items():
                if meta['leader'] == a: meta['leader'] = b
            for a, b in fam['character'].get('back_map', {}).items():
                if meta['back'] == a: meta['back'] = b
        fam_dir = f"{fam['name']} {fam['bpm']}"
        for sec in SECTIONS:
            seen = set()
            for var in (1, 2, 3):
                bars, desc = derive(sec, var, base, meta, meter, S)
                bars = stamp_character(bars, sec, meta, meter, S, fam['character'])
                key = json.dumps([{p: ''.join(g) for p, g in bar.items()} for bar in bars],
                                   sort_keys=True)
                assert key not in seen, ('clone', fam['name'], sec, var)
                seen.add(key)
                assert all(len(g) == S for bar in bars for g in bar.values()), (fam, sec, var)
                seed = f"{fam['genre']}|{fam['name']}|{sec}|{var}|humanize-v2"
                events, step_dur = humanize(src['style'], seed, meter, fam['bpm'], src['swing'], sec, bars)
                rel_dir = os.path.join(fam['genre'], fam_dir, sec)
                os.makedirs(os.path.join(HERE, rel_dir), exist_ok=True)
                stem = f"{slug(sec)}-{var:02d}"
                rel_json = os.path.join(rel_dir, stem + '.json')
                rel_midi = os.path.join(rel_dir, stem + '.mid')
                lead = leader_of(bars, meta)
                doc = dict(name=f"{fam['name']} {fam['bpm']} - {sec} {var:02d}",
                           genre=fam['genre'], style=src['style'], family=fam['name'],
                           bpm=fam['bpm'], meter=meter, swing=src['swing'], section=sec,
                           variant=var, bars=len(bars), source_groove=fam['source'],
                           original_family=fam['original'], humanize='v2', seed=seed,
                           style_params=STYLE[src['style']], leader_piece=lead,
                           dominant_hand=HAND.get(lead, 'ambas'), variation=desc,
                           grid=[{p: ''.join(g) for p, g in bar.items()} for bar in bars],
                           events=events)
                with open(os.path.join(HERE, rel_json), 'w') as f:
                    json.dump(doc, f, ensure_ascii=False, indent=1)
                write_midi(os.path.join(HERE, rel_midi), meter, fam['bpm'], events, step_dur)
                index.append(dict(genre=fam['genre'], family=fam['name'], bpm=fam['bpm'],
                                  meter=meter, section=sec, variant=var, bars=len(bars),
                                  events=len(events), leader_piece=lead,
                                  dominant_hand=HAND.get(lead, 'ambas'),
                                  playing_style=desc, pattern=desenho(bars, meta),
                                  source_groove=fam['source'], original_family=fam['original'],
                                  json=rel_json, midi=rel_midi))
    with open(os.path.join(HERE, 'index.json'), 'w') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    from collections import Counter
    print('variantes:', len(index))
    print('por genero:', dict(Counter(e['genre'] for e in index)))
    print('familias:', len(families))

if __name__ == '__main__':
    main()
