# OpenDrums — Biblioteca de grooves (browser estilo EZdrummer)

Primeira leva gerada em 28/12/2026. Nada publicado/push.

## Estrutura

```
biblioteca/<Gênero>/<Família BPM>/<Seção>/<secao>-0N.json + .mid
Rock/ Pop/ Worship/ Bossa/ Samba/ Jazz/ Funk/ Metal/ Percussão/
  ex.: Rock/Rock Estrada 112/Verse/verse-01.json|.mid
Seções: Intro, Verse, Pre Chorus, Chorus, Bridge, Fills, Pickups, Endings
```

Compassos por variante: Intro/Verse/Pre Chorus/Chorus/Bridge/Endings = 2,
Fills/Pickups = 1. `index.json` na raiz da biblioteca traz, por variante:
gênero, família, bpm, compasso, seção, variante, compassos, nº de eventos,
peça líder, mão dominante, estilo de tocada (descrição da variação), desenho
rítmico resumido (grades da peça líder/grave/backbeat), levada-fonte, se é
família original e caminhos JSON/MIDI — pronto para o browser filtrar.
Cada JSON traz ainda grade completa, seed, parâmetros do humanize e eventos
com velocity, `time_sec`, `timing_offset_ms` e round-robin; o MIDI carrega o
microtiming (ticks derivados do tempo humanizado, canal 10).

## Contagem desta leva

| Gênero | Famílias | Variantes |
|---|---|---|
| Rock, Pop, Worship, Bossa, Samba, Jazz, Funk, Metal, Percussão (cada) | 4 | 96 |
| **Total** | **36** | **864** (1.728 arquivos JSON+MIDI, ~12 MB) |

Por seção: 108 variantes em cada uma das 8 seções (36 famílias × 3 variantes).
Cada família tem as 8 seções × 3 variantes = 24 arquivos de cada formato.

Famílias (★ = levada aprovada, desenho intocado; demais = novas):

- **Rock**: Rock Estrada 112★, Rock Arrastado 84★, Rock Direto 132, Rock Balada 72
- **Pop**: Pop Pista Leve 104★, Pop Sincopado 92★, Pop Acústico 82, Pop Disco 118
- **Worship**: Worship Anthem 72★, Worship Balada 6/8 60★, Worship Build 74, Worship Íntimo 66
- **Bossa**: Bossa Classica 76★, Bossa Moderna 96★, Bossa Lenta 68, Bossa Samba-Jazz 112
- **Samba**: Samba de Enredo 100★, Pagode 84★, Samba Partido Alto 92, Samba Escola Leve 108
- **Jazz**: Jazz Swing 140★, Jazz Valsa 120★, Jazz Bop 176, Jazz Balada 72
- **Funk**: Funk Classico 98★, Funk Linear 106★, Funk Soul 88, Funk Disco 116
- **Metal**: Metal Galope 160★, Thrash Direto 190★, Metal Doom 72, Metal Groove 124
- **Percussão**: Cajón Acústico 96★, Bobobo Ensemble 88★, Cajón Rumba 104, Afro Ensemble 96

## Contagem-alvo (biblioteca completa)

Meta realista para um browser tipo EZdrummer sem virar ruído: **56 famílias,
1.344 variantes** (24 por família), crescendo por famílias novas compostas/
aprovadas, não por multiplicar variantes da mesma família:

| Gênero | Famílias-alvo | Variantes-alvo | Faltam |
|---|---|---|---|
| Rock | 8 | 192 | 4 famílias |
| Pop | 8 | 192 | 4 |
| Worship | 6 | 144 | 2 |
| Bossa | 5 | 120 | 1 |
| Samba | 6 | 144 | 2 |
| Jazz | 6 | 144 | 2 |
| Funk | 6 | 144 | 2 |
| Metal | 6 | 144 | 2 |
| Percussão | 5 | 120 | 1 |
| **Total** | **56** | **1.344** | **20 famílias** |

## Método

Fonte única: as 18 levadas aprovadas de `../build_grooves.py`. Nas famílias
originais, a variante 01 de Intro/Verse/Chorus/Fills é exatamente a grade
aprovada (conferido por script, 72 variantes). Todo o resto é variação
musical por regra sobre essas grades, nunca sorteio de notas:

- **Variantes**: 01 = desenho-base da seção; 02 = esparsa (líder respirando,
  grave simplificado, sem ghosts, backbeat entrando depois na intro);
  03 = densa/alternada (líder em semicolcheias, ghosts antes/depois do
  backbeat, antecipação de grave, abertura no fim da frase).
- **Seções derivadas**: Pre Chorus abre o líder e faz build de caixa ou
  meio-tempo que densifica; Bridge em meio-tempo, peça alternada (rim/tap) ou
  stop-time; Fills original, descendente pelas peças ou build em crescendo;
  Pickups de 1 tempo, longo (6 passos) ou cheio com antecipação; Endings
  uníssono clássico, virada+resolução ou stop-time com eco.
- **Famílias novas**: caráter próprio sobre a levada-fonte — troca de peça
  líder (ride, shaker, sino, repique, tons), densidade, bumbo nos tempos ou
  sincopado, meio-tempo (doom), backbeat de rim click — mais uma assinatura
  idiomática persistente (pé de chimbal, shaker, clap de disco, comping fixo
  de bop, agogô/repique no partido alto etc.) para a família não colapsar na
  fonte quando a variante pede a mesma densidade do caráter.
- **Performance**: humanize v2 aprovado, mesmos parâmetros por estilo de
  `../humanize_v2.py` (dinâmica por seção/posição/mão, microtiming por peça,
  AR(1), perfil de semicolcheias do samba, swing preservado), com seed
  distinta por variante (`gênero|família|seção|variante|humanize-v2`).
  Dinâmica de seção estendida: Pre Chorus 0,91, Bridge 0,85, Pickups 0,88,
  Endings 0,95 com respiro no compasso final.

Regenerar: `python3 build_biblioteca.py` (determinístico, ~15 s).
Conferir: `python3 verify_biblioteca.py`.

## Tito — conferência

- Contagens fecham: 864 variantes, 36 famílias × 24, 96 por gênero, 108 por
  seção; todo JSON tem MIDI par com cabeçalho válido e nº de eventos igual ao
  desenho; velocities em [0,05; 0,98]; |offset| ≤ 22,5 ms, dentro do envelope
  do humanize v2 aprovado (máx. 22,47 ms nas levadas humanizadas).
- Desenho original intocado nas 72 variantes 01 das famílias aprovadas.
- **Zero clones**: nenhum desenho idêntico dentro do mesmo gênero+seção
  (864 variantes comparadas par a par). Distância de Jaccard mínima sobre
  {(compasso, passo, peça)}: 0,045 entre variantes da mesma família+seção e
  0,029 entre famílias do mesmo gênero+seção — os pares mais próximos são
  variantes densas de famílias já densas (ex.: Chorus 03 do Pop Disco vs.
  Pop Pista Leve), onde a diferença é assinatura (clap) e acentos, não o
  esqueleto. O gerador tem trava anti-clone: se uma receita nova colapsar
  numa variante irmã, a geração falha em vez de entregar clone.

## Severa — julgamento

- **Escala**: sim. O custo por família nova é uma receita de caráter +
  assinatura (declarativa, ~3 linhas); seções e variantes saem das regras.
  Chegar às 56 famílias-alvo não pede código novo, pede levadas-fonte novas
  aprovadas para os gêneros com só 2 fontes (hoje cada gênero tem 2 fontes;
  famílias novas derivam delas, e derivar uma terceira vez da mesma fonte
  começaria a repetir sotaque).
- **Variação musical, não ruído**: as operações são as que um baterista faz
  entre seções — abrir o líder no pré-refrão, meio-tempo na ponte, ghost
  colado no backbeat, antecipação no fim da frase, stop-time no final.
  Backbeat presente em Verse/Chorus de todas as famílias (rim click conta
  como backbeat nas baladas/intimo; meio-tempo do doom/arrastado mantém a
  caixa no 3). Ressalvas honestas: (1) em famílias já esparsas ou já densas,
  a variante esparsa/densa muda pouco o esqueleto — muda respiro, ghosts e
  assinatura, que é diferença de tocada, não de desenho; (2) Fills/Pickups/
  Endings construídos do meta carregam eco do grave do verso e assinatura da
  família para não clonarem, mas são os itens mais genéricos da leva e os
  primeiros candidatos a substituição por viradas compostas à mão;
  (3) nada foi ouvido: a conferência é de desenho e números, a escuta é do
  Gabriel no plugin.
