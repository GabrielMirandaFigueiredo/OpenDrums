# OpenDrums — Biblioteca de grooves (browser estilo EZdrummer)

Leva expandida em 31/12/2026 (samba refeito + 22 gêneros novos + fills
extras). Nada publicado/push. Demos MP3 por gênero em
`../../demos/biblioteca-expandida/` (síntese clara por peça; julgamento é
do desenho, não do timbre do kit).

## Estrutura (formato inalterado, UI lê do index)

```
biblioteca/<Gênero>/<Família BPM>/<Seção>/<secao>-NN.json + .mid
Seções (8, taxonomia da UI): Intro, Verse, Pre Chorus, Chorus, Bridge,
Fills, Pickups, Endings
Variantes: 01-03 por seção; Fills tem 01-11 (viradas extras)
```

`index.json` traz por variante: gênero, família, bpm, compasso, seção,
variante, compassos, nº de eventos, peça líder, mão dominante, estilo de
tocada, desenho resumido, levada-fonte, caminhos JSON/MIDI. Cada JSON traz
grade completa, seed, parâmetros do humanize e eventos humanizados
(velocity, `time_sec`, `timing_offset_ms`, round-robin); o MIDI carrega o
microtiming (canal 10). Compassos: 2 por variante, 1 em Fills/Pickups.
Grade de 16 semicolcheias (4/4 ou 2×2/4), 12 em 6/8 e 3/4.

## Contagem

| | Antes | Agora |
|---|---|---|
| Gêneros | 9 | **31** (22 novos) |
| Famílias | 36 | **144** |
| Variantes | 864 | **4.608** (32/família) |
| Fills | 108 | **1.584** (11/família; 1.152 extras novos) |

Gêneros novos (4 famílias cada, 128 variantes): Forró, Axé, Sertanejo,
MPB, Choro, Frevo, Reggae, Ska, Blues, Country, Hip Hop, Trap, Soul,
Disco, Eletrônica, Afrobeat, Cumbia, Salsa, Tango, Flamenco, Gospel,
Reggaeton. Existentes expandidos p/ a meta anterior (Rock/Pop 8 famílias,
Worship/Jazz/Funk/Metal/Samba 6, Bossa/Percussão 5).

## Samba refeito (prioridade do Gabriel: "não parece samba")

Diagnóstico do desenho antigo: tratado como rock 4/4 — tamborim idêntico
nos dois compassos (sem teleco-teco), caixa acentuando a 1ª semicolcheia,
sem surdo de terceira (corte), sem pé de chimbal, enredo a 100 BPM e
**agogo (67) e shaker (70) fora do mapa MIDI do plugin = mudos**.

Agora (grade de 16 = 2 compassos de 2/4, peso no tempo 2):
- surdo de 1ª (marcação, mais grave) no 2 de cada 2/4; surdo de 2ª
  (resposta) no 1; surdo de 3ª (corte) sincopado entre eles;
- tamborim teleco-teco = linha do partido alto (passos 0,3,6,9,11,14,
  assimétrica nos dois compassos); carreteiro no refrão;
- caixa em semicolcheias contínuas acentuando a **4ª** de cada tempo;
- chocalho contínuo acentuando 2ª/4ª; agogô de **dois sons** (grave/
  agudo); repique faz chamadas/viradas **sobre a marcação** (a bateria
  não para, nem em fill/ending; final resolve no tempo 2);
- 6 famílias: Enredo 132, Escola Leve 118, Pagode 96, Partido Alto 98,
  Samba de Roda 100 e **Samba no Kit 104** (bumbo-surdo com antecipação,
  pé de chimbal na 3ª semicolcheia, rim no teleco-teco).

Mapa de peças p/ o kit (todas as notas dentro de 35–57, mapa padrão do
plugin): marcação=kick 36, resposta=floor 43, corte=tom3 45,
tamborim=54, agogô grave=cowbell 56, agogô agudo=ride bell 53,
chocalho=hat 42, caixa=38, repique=48. Correção global: agogo 67→56,
shaker 70→54, clap 39→40 (antes mudos no plugin).

## Método dos gêneros novos

Padrões **originais inspirados nas células tradicionais**, sem copiar
MIDI/transcrição de nenhum músico; referências são de linguagem/feel
(declaradas em `generos_expansao.py`): zabumba 3+3+2 e triângulo do
baião, one-drop/steppers (Carlton Barrett/Sly Dunbar), clave 3-2 e
cáscara (Tito Puente/Fania), afrobeat intertravado (Tony Allen), train
beat (Buddy Harman), shuffle (Fred Below), boom bap, dembow 3+3+2,
compás de bulerías (acentos 3,6,8,10,12), guacharaca da cumbia,
marcato/síncopa do tango, four-on-the-floor + chimbal aberto
(disco/house), meio-tempo + rolls (trap), two-step (dnb/garage).

Cada família tem verso composto próprio (2 compassos); intro/refrão/fill
montados dele e as 8 seções derivadas por regra musical (densidade,
líder alternado, build, meio-tempo, stop-time, viradas). Fills 04–11:
descendente, grupos de três, linear, flams, meio-tempo, pergunta-
resposta, uníssono 3+3+2 e cascata — no samba, sobre a marcação.
Performance: humanize v2 com parâmetros por gênero e perfil de
semicolcheias do samba; seed distinta por variante. Determinístico:
`python3 build_biblioteca.py` regenera tudo; `python3 qa_musical.py`
confere.

## QA (juízes) — `qa_musical.py`

- 4.608 variantes = 144 famílias × 32; 31 gêneros; fills 1.584.
- Todo JSON tem MIDI par válido; eventos = desenho; velocities
  [0,05; 0,98]; |offset| ≤ 25 ms; compassos/grade por seção/compasso.
- **Zero notas fora do mapa** do plugin (notas usadas: 36–56).
- **Zero clones** dentro de gênero+seção (conjunto de golpes, entre
  famílias também); distância de Jaccard mínima 0,007 (Enredo × Escola
  Leve no refrão denso — mesma bateria, andamento diferente; declarado).
- Assinaturas conferidas na grade: samba (marcação/teleco/caixa-4ª/pé
  de chimbal), one-drop (só no 3), trap (clap só no 3), house/disco
  (chimbal aberto no contratempo), dembow, clave 3-2, baião 3+3+2,
  train beat, bulerías, boom bap, dnb two-step.
- Desenho-fonte das 18 levadas aprovadas intacto nas variantes 01
  (72 conferidas; samba entra com a fonte nova refeita).

## UI / limites (p/ ligar no plugin)

`interface/Source/GrooveLibrary.h` lê gênero/família/variante do
`index.json` dinamicamente — gêneros novos e fills 04–11 aparecem sem
mudança. Limites conhecidos: (1) seções são hardcoded (8) — mantidas;
(2) `sourceGrooveIndex` só conhece as 18 levadas antigas: família nova
cai no índice 0 p/ estado/transporte (bpm vem do index, ok), vale mapear
p/ uma levada próxima; (3) `leadLabel`/lanes do desenho conhecem poucas
peças (agogo_hi, surdo2/3, caixa, rim etc. caem no rótulo/lane padrão);
(4) biblioteca embutida no binário (EmbeddedData) cresce: ~60 MB de
JSON+MIDI sem compressão (tar.gz bem menor) — conferir o empacotamento.

## Fontes da pesquisa (31/12/2026)

Samba: armonai.app/en/genres/latin-samba; gigplay.app/pt/blog/levada-de-samba;
vectree.io/c/samba-rhythmic-evolution (partido alto 1,4,7,10,12,15).
Forró/baião: gigplay.app/pt/blog/ritmo-de-baiao (3+3+2, triângulo);
villelastay.com.br (zabumba passos 1,4,5). Reggae/ska/blues/country:
en.wikipedia.org/wiki/One_drop_rhythm; drumdesk.net/styles.
Afrobeat/salsa/cumbia/tango/flamenco: armonai.app/en/rhythms;
drumdash.com (clave/cáscara, Tony Allen). Boom bap/trap/disco/house/dnb:
armonai.app/en/lessons/drum-grooves-by-genre; audio.com/blog/drum-patterns.
