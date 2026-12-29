# OpenDrums — NOTICE / atribuições

> **Status:** registro de atribuição do projeto (28/12/2026, a partir de
> `docs/dev/INVENTARIO-SAMPLES.md`). Os packs de samples **não vivem neste
> repositório**: são downloads selecionáveis por kit (Bleed C — padrão sem
> bleed, com bleed opt-in; Studio sem bleed incluso no instalador principal)
> publicados como assets de release. Antes de qualquer release com samples:
> reconfirmar cada licença no download final, guardar cópia do
> `LICENSE`/`README`/`licence.html` de cada pacote junto a este NOTICE e
> resolver os itens marcados **[confirmar]**.
>
> **Garage Kit (ShittyKit) — decisão de Gabriel (29/12/2026):** download
> **opcional separado**, fora do instalador principal e do bundle, com os
> arquivos originais intocados (`originals/ShittyKit/`, incl. `licence.html`
> e `readmefirst.txt`) e a descrição das modificações
> (`MODIFICACOES-OPENDRUMS.txt`) dentro do pacote opcional (seção 4).
>
> **Licença do código do OpenDrums:** [licença a definir pelo autor] — este
> NOTICE cobre só os samples de terceiros (seção 5).
>
> Este documento não é parecer jurídico. É o registro de atribuição do projeto, montado
> para cumprir a CC BY 4.0 (autor, título, fonte, licença e indicação de modificações) e
> para creditar voluntariamente as obras CC0.

---

## 0. Como este NOTICE deve ser usado

1. **No plugin:** tela About/Créditos com o texto pronto da §7 (PT e EN), com links clicáveis.
2. **No instalador/pack:** este arquivo completo (ou a §7.3/§7.4 + link para o texto completo),
   instalado junto aos samples, não só exibido durante a instalação.
3. **Na página do produto/repositório:** mesma lista de créditos, sem esconder atrás de login.
4. **Para quem usa o OpenDrums em música:** onde a fonte pede crédito em créditos de álbum
   (kits DrumGizmo, ver §1), o plugin deve mostrar essa instrução ao usuário — a atribuição
   do plugin não substitui automaticamente o crédito no álbum de quem compõe.
5. Nenhum autor abaixo endossa o OpenDrums ou a Yaguareté Audio. Não usar nome/logo dos
   autores de forma que sugira endosso (a CC BY 4.0 veda isso expressamente).
6. Material CC é fornecido "como está", sem garantia dos licenciantes.

### Agradecimento — SFZ Instruments e comunidade SFZ

A pedido de Gabriel (28/12/2026), fica registrado o agradecimento explícito ao
**SFZ Instruments** e à **comunidade SFZ**, que mantêm o catálogo de instrumentos
SFZ livres em https://sfzinstruments.github.io/drums/ e os repositórios
`github.com/sfzinstruments/*` de onde vieram, no OpenDrums: Studio Kit (DRSKit),
Arena Kit (MuldjordKit), Rusty Kit (Big Rusty Drums), Unruly Kit (Unruly Drums),
Jazz Kit (Virtuosity Drums), Brushes Kit (Swirly Drums), Naked Kit (Naked Drums),
Vintage Kit (Gogodze Phu Vol II), a biblioteca de caixas Frankensnare, a biblioteca
de chimbal The Hat With The Phat e a percussão Gogodze Phu Vol I. Obrigado por
manterem esses instrumentos acessíveis, documentados e em formato aberto. Este
agradecimento soma-se aos créditos por kit/autor das §1–§2 e §7 — não os substitui —
e não sugere endosso do SFZ Instruments ou da comunidade SFZ ao OpenDrums.

### Modificações gerais aplicadas a todos os samples (vale para todas as entradas CC BY)

Salvo indicação contrária por kit, os samples originais foram adaptados para o OpenDrums assim:

- conversão de formato e de taxa de amostragem para FLAC 48 kHz, preservando o bit depth
  de origem quando aplicável (exceção registrada: Sommerhack é float 32-bit — conversão
  com headroom);
- recorte (trim) apenas de silêncio inicial, com o ponto de ataque preservado;
- desmembramento de arquivos multicanais em microfones separados, quando a fonte é assim;
- remapeamento de peças, articulações, camadas de velocity e round-robins para o motor do
  OpenDrums (sem reamostrar o áudio para criar camadas novas);
- agrupamento dos microfones nos buses do mixer (Close / Overhead / Room e extras nomeados)
  e **mixagem de microfones** por preset e pelo usuário — ou seja, o que se ouve é uma
  mistura dos canais originais, não necessariamente a mixagem de referência do autor;
- sem EQ, compressão ou normalização por peça na conversão (níveis relativos originais
  preservados; balanceamento vai nos presets), salvo os ajustes pontuais listados por kit;
- renomeação dos kits na interface (ex.: "Studio Kit", "Garage Kit") mantendo o título
  original neste NOTICE e na tela de créditos.

Em inglês, para as linhas de crédito: *"Samples converted to FLAC 48 kHz, trimmed of leading
silence, split by microphone where applicable, remapped (velocity layers / round-robins /
articulations) and mixed from the original microphone channels in OpenDrums presets."*

---

## 1. Obras CC BY 4.0 — atribuição obrigatória

Licença de todas as obras desta seção: **Creative Commons Attribution 4.0 International
(CC BY 4.0)** — https://creativecommons.org/licenses/by/4.0/

### 1.1 Studio Kit — DRSKit

- **Título original:** DRSKit
- **Autor:** equipe DrumGizmo (Lars Muldjord, Bent Bisballe Nyeng **[confirmar grafia e
  lista completa no LICENSE final]**); kit emprestado por Jes Eiler (DRSDrums); setup de
  microfones de Deva **[confirmar sobrenome]** e Lars Muldjord; porte SFZ por kinwie.
- **Fonte:** https://github.com/sfzinstruments/DrumGizmo.DRSKit e wiki do DrumGizmo
  (`kits:drskit`) — https://drumgizmo.org/wiki/doku.php?id=kits:drskit **[confirmar URL
  exata na reconferência do download]**
- **Licença:** CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/
  (arquivos-fonte sob CC BY 4.0; a wiki exige atribuição em qualquer contexto em que outros
  créditos sejam apresentados — inventário §1)
- **Modificações:** as gerais (§0), incluindo mapeamento dos 13 canais para
  Close/Overhead/Room, com kick front e snare bottom como sub-canais.
- **Linha pronta (EN):** "Studio Kit samples: DRSKit by the DrumGizmo team (Lars Muldjord,
  Bent Bisballe Nyeng), kit lent by Jes Eiler of DRSDrums, licensed under CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/); SFZ port by kinwie. Source:
  https://github.com/sfzinstruments/DrumGizmo.DRSKit. Converted, trimmed, remapped and
  mixed from the original microphone channels for OpenDrums."

### 1.2 Arena Kit — MuldjordKit

- **Título original:** MuldjordKit
- **Autor:** Lars Muldjord / equipe DrumGizmo; porte SFZ por kinwie.
- **Fonte:** https://github.com/sfzinstruments/DrumGizmo.MuldjordKit e wiki do DrumGizmo
  (`kits:muldjordkit`) **[confirmar URL exata]**
- **Licença:** CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/
- **Exigência específica da fonte:** em composições, crédito nos créditos do álbum como
  **"Drum samples provided by DrumGizmo.org"**; onde não houver créditos de álbum, a fonte
  admite omitir (inventário §2). O OpenDrums deve repassar essa instrução ao usuário.
- **Modificações:** as gerais (§0), mais: inversão de fase do snare bottom (aviso da wiki),
  exclusão do canal de trigger (ver §6) e exclusão/substituição dos samples com bug
  conhecidos `3-RideL` (golpe duplo) e `1-HihatOpen` (vazio).
- **Linha pronta (EN):** "Arena Kit samples: MuldjordKit by Lars Muldjord / the DrumGizmo
  team, licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); SFZ port by
  kinwie. Source: https://github.com/sfzinstruments/DrumGizmo.MuldjordKit. Drum samples
  provided by DrumGizmo.org. Converted, trimmed, remapped and mixed from the original
  microphone channels for OpenDrums; snare-bottom phase inverted as advised by the source;
  trigger channel and two known faulty samples omitted."

### 1.3 Metal Kit — CrocellKit

- **Título original:** CrocellKit
- **Autor:** equipe DrumGizmo; kit de Andreas **[confirmar sobrenome]** (banda Crocell);
  setup de microfones de Jacob Olsen (JBOSound); amostragem/preparação de Lars Muldjord
  **[confirmar papéis exatos na página oficial]**.
- **Fonte:** wiki do DrumGizmo (`kits:crocellkit`) —
  https://drumgizmo.org/wiki/doku.php?id=kits:crocellkit
- **Licença:** CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/
  ⚠️ A seção "License" da página não renderizou no crawl de 28/12/2026 nem na reconferência
  desta frente (a página abre, mas o texto da licença não veio no fetch); o manifest da demo
  registrou a licença conferida na wiki. **[confirmar visualmente no download final e
  guardar a página/LICENSE]**
- **Modificações:** as gerais (§0), incluindo mapeamento dos 15 canais com OH center como
  extra; eventual redução de camadas/round-robins por tamanho do instalador ainda **não**
  decidida — se houver, registrar aqui antes de publicar.
- **Linha pronta (EN):** "Metal Kit samples: CrocellKit by the DrumGizmo team — kit of
  Andreas (Crocell), microphone setup by Jacob Olsen (JBOSound), sampled and prepared by
  Lars Muldjord — licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
  Source: https://drumgizmo.org/wiki/doku.php?id=kits:crocellkit. Drum samples provided by
  DrumGizmo.org. Converted, trimmed, remapped and mixed from the original microphone
  channels for OpenDrums."

### 1.4 Extreme Kit — The Aasimonster (Aasimonster2)

- **Título original:** The Aasimonster / Aasimonster2
- **Autor:** equipe DrumGizmo; kit da banda DIE (Execution Room) **[confirmar papéis:
  conversão ao formato 2.0 por Chaot4, conforme inventário §8; demais créditos
  [confirmar na página oficial]]**.
- **Fonte:** wiki do DrumGizmo (`kits:the_aasimonster`) —
  https://drumgizmo.org/wiki/doku.php?id=kits:the_aasimonster
- **Licença:** CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/
  ⚠️ A página oficial falhou ao abrir em 28/12/2026 (erro de rede do fetch, também nesta
  reconferência); os dados vêm do manifest da demo e de espelhos da wiki.
  **[reconfirmar na página oficial no download final]**
- **Modificações:** as gerais (§0), mais a **exclusão do canal DM5 e dos triggers** (§6) e
  auditoria de possíveis golpes duplos de timing em ambiência/bumbo.
- **Linha pronta (EN):** "Extreme Kit samples: The Aasimonster (Aasimonster2) by the
  DrumGizmo team (kit of DIE / Execution Room), licensed under CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/). Source:
  https://drumgizmo.org/wiki/doku.php?id=kits:the_aasimonster. Drum samples provided by
  DrumGizmo.org. Converted, trimmed, remapped and mixed from the original microphone
  channels for OpenDrums; the Alesis DM5 trigger sample channel and trigger channels were
  omitted."

### 1.5 Naked Kit — Naked Drums

- **Título original:** Naked Drums
- **Autor:** Wilkinson Audio; versão SFZ/FLAC por kinwie.
- **Fonte:** https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums
- **Licença:** CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/
  (LICENSE e README do repositório; reconfirmado na página do repositório em 28/12/2026)
- **Modificações:** as gerais (§0), incluindo preservação das camadas de microfone
  (Direct, OH, Close Room, Far Rooms, Mid-Side, Wide OH) como buses nomeados; se o par
  Mid-Side for decodificado na conversão em vez de exposto como Mid/Side, registrar aqui.
- **Linha pronta (EN):** "Naked Kit samples: Naked Drums by Wilkinson Audio, licensed under
  CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); SFZ version by kinwie. Source:
  https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums. Converted, trimmed, remapped
  and mixed from the original microphone channels for OpenDrums."

### 1.6 Garage Kit — ShittyKit

- **Título original:** ShittyKit
- **Autor:** Herr Doktor Sardonicus (inventário §11, a partir do manifest da demo); a wiki
  do DrumGizmo assina apenas "Sardonicus". **[confirmar a forma de crédito preferida no
  `licence.html`/`readmefirst.txt` do zip final e usar uma só forma em todo o produto]**
- **Fonte:** wiki do DrumGizmo (`kits:shittykit`) —
  https://drumgizmo.org/wiki/doku.php?id=kits:shittykit
- **Licença:** CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/
  (wiki + `licence.html` dentro do zip; a seção "License" da wiki também não renderizou no
  fetch desta frente — **[confirmar no zip final]**)
- **Modificações:** as gerais (§0), mais: desmembramento dos WAVs de 8 canais em microfones
  separados, decodificação do par M/S de sala (ou exposição como Mid/Side — registrar a
  escolha), mapeamento dos grupos fixos de velocity sem reamostrar, e ganho de
  balanceamento de overhead/sala apenas nos presets (não gravado nos arquivos).
- **Pedidos extras do autor além da CC BY:** ver §4 — **nada redistribuir antes da decisão
  registrada lá.**
- **Linha pronta (EN):** "Garage Kit samples: ShittyKit by Herr Doktor Sardonicus
  [confirmar forma do nome], licensed under CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/). Source:
  https://drumgizmo.org/wiki/doku.php?id=kits:shittykit. Converted, trimmed, split by
  microphone, remapped and mixed from the original channels for OpenDrums."

### 1.7 Percussão de objetos — Sommerhack 2016 Kit

- **Título original:** Sommerhack 2016 Kit
- **Autor:** DrumGizmo.org / equipe DrumGizmo **[confirmar se a página oficial credita
  pessoas individuais; o inventário só registra DrumGizmo.org]**
- **Fonte:** wiki do DrumGizmo (`kits:sommerhack-kit`) —
  https://drumgizmo.org/wiki/doku.php?id=kits:sommerhack-kit
- **Licença:** CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/, com atribuição nos
  créditos do álbum/produto (inventário §13.1). A seção "License" da wiki não renderizou no
  fetch desta frente — **[confirmar no download final]**.
- **Modificações:** as gerais (§0), mais: conversão do float 32-bit com headroom e
  **exclusão dos samples fracos da caneca de metal (1–19)** truncados (~3 ms) e das
  velocities com clipping em float, conforme inventário §13.1.
- **Linha pronta (EN):** "Object percussion samples: Sommerhack 2016 Kit by DrumGizmo.org,
  licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Source:
  https://drumgizmo.org/wiki/doku.php?id=kits:sommerhack-kit. Converted, trimmed and
  remapped for OpenDrums; faulty/truncated samples omitted."

---

## 2. Obras CC0 1.0 — crédito voluntário (não é exigência da licença)

Licença: **CC0 1.0 Universal** — https://creativecommons.org/publicdomain/zero/1.0/
**[confirmar URL canônica ao guardar os LICENSE]**

As obras abaixo são CC0: a licença **não exige** atribuição, não exige indicar
modificações e permite uso comercial e redistribuição. Os créditos abaixo são **voluntários**
(cortesia e rastreabilidade do projeto) e devem ser apresentados como tal — nunca como se
fossem condição da licença. Mesmo sendo CC0, guardar cópia do `LICENSE` de cada download
final junto a este NOTICE (é a prova da origem e da versão usada).

| Kit/peça no OpenDrums | Título original | Autor (crédito voluntário) | Fonte |
|---|---|---|---|
| Rusty Kit | Big Rusty Drums | Karoryfer Samples | https://github.com/sfzinstruments/karoryfer.big-rusty-drums (página Karoryfer "Free: Big Rusty Drums" **[confirmar URL]**) |
| Unruly Kit | Unruly Drums | Karoryfer Samples | https://github.com/sfzinstruments/karoryfer.unruly-drums **[confirmar URL da página]** |
| Jazz Kit | Virtuosity Drums | Versilian Studios LLC e Karoryfer Lecolds, tocado por Austin McMahon | https://github.com/sfzinstruments/virtuosity_drums (página Versilian Studios **[confirmar URL]**) |
| Brushes Kit | Swirly Drums | Karoryfer Samples | https://github.com/sfzinstruments/karoryfer.swirly-drums **[confirmar URL da página]** |
| Vintage Kit (cascos/chimbal) | Gogodze Phu Vol II | Karoryfer Samples | https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii — ver ressalva §3 |
| Vintage Kit (crash/ride emprestados) | **[a decidir: proposta Unruly Drums 16"/20"; alternativas Big Rusty sizzles ou Swirly brushes — inventário §10]** | conforme a escolha (todas CC0) | registrar a origem peça a peça quando Gabriel julgar |
| Biblioteca de caixas | Frankensnare | Karoryfer Samples | https://github.com/sfzinstruments/karoryfer.frankensnare **[confirmar URL da página]** |
| Biblioteca de chimbal | The Hat With The Phat | Karoryfer Samples | https://github.com/sfzinstruments/Karoryfer.TheHatWithThePhat — ver ressalva §3 |
| Percussão (bobobo ×5 + cajón) | Gogodze Phu Vol I | Karoryfer Samples | https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i **[confirmar URL da página]** |
| Percussão (maioria dos 36) | VCSL (Versilian Community Sample Library) | Versilian Studios LLC | https://github.com/sgossner/VCSL |
| Percussão (mundo) | FreePats World Percussion | Xavimart, Gonzalo e Roberto (claves/conga vêm da VCSL) | https://github.com/freepats/world-percussion (página FreePats **[confirmar URL]**) |

Notas:

- **FreePats × VCSL:** claves e conga do FreePats World Percussion são gravações da VCSL
  (inventário §13.1). Crédito voluntário duplo, para não atribuir a gravação a quem só a
  empacotou: *"Percussion samples: FreePats World Percussion by Xavimart, Gonzalo and
  Roberto (CC0); claves/conga from VCSL by Versilian Studios LLC (CC0)."*
- **Percussão de síntese própria** (timbales, surdo, pandeiro, tamborim, cuíca, caixa de
  samba — inventário §13): sem sample de terceiro; licença do próprio projeto
  **[definir a licença do OpenDrums — decisão de Gabriel, fora deste rascunho]**.
- **Peças reaproveitadas entre kits** (ex.: djembe/bongôs/darbouka/cowbell/cajón do Swirly
  na percussão; woodblock do Unruly; claps/tamborine do Frankensnare; caixas do Naked na
  biblioteca de caixas — esta última é CC BY, §1.5): o crédito segue a **origem do sample**,
  não o kit onde ele aparece. O metadado de origem por arquivo (inventário, formato-alvo
  item 6) é o que garante isso na prática.

### Linhas prontas (EN, crédito voluntário)

- "Rusty Kit samples: Big Rusty Drums by Karoryfer Samples (CC0)."
- "Unruly Kit samples: Unruly Drums by Karoryfer Samples (CC0)."
- "Jazz Kit samples: Virtuosity Drums by Versilian Studios LLC and Karoryfer Lecolds,
  performed by Austin McMahon (CC0)."
- "Brushes Kit samples: Swirly Drums by Karoryfer Samples (CC0)."
- "Vintage Kit samples: Gogodze Phu Vol II by Karoryfer Samples (CC0)" + linha do prato
  emprestado quando decidido.
- "Snare library samples: Frankensnare by Karoryfer Samples (CC0)."
- "Hi-hat library samples: The Hat With The Phat by Karoryfer Samples (CC0)."
- "Percussion samples: Gogodze Phu Vol I by Karoryfer Samples (CC0)."
- "Percussion samples: VCSL by Versilian Studios LLC (CC0)."
- "Percussion samples: FreePats World Percussion by Xavimart, Gonzalo and Roberto (CC0);
  claves/conga from VCSL."

---

## 3. Ressalvas CC0 — usar só a release CC0 e guardar o LICENSE

### 3.1 The Hat With The Phat (chimbal 20")

Divergência registrada no inventário (§12.2): a página do produto ainda diz *"Open source,
released under GPL 3 license"*, mas a página de amostras gratuitas da Karoryfer afirma que
**todas** as bibliotecas gratuitas são CC0 (downloads antigos podiam trazer licença menos
permissiva) e o `LICENSE` do repositório conferido na demo é **CC0 1.0**.

**Regra do projeto:** baixar/usar **somente** a release atual do repositório
`Karoryfer.TheHatWithThePhat` com `LICENSE` CC0, guardar cópia desse `LICENSE` junto a este
NOTICE (com data e hash do download **[registrar na conversão]**) e **não** usar pacotes
antigos sob GPL. Se o download final não trouxer LICENSE CC0, parar e reavaliar — não
publicar o chimbal com base na página do produto.

### 3.2 Gogodze Phu Vol II (Vintage Kit)

Já foi CC-BY no passado; a release atual do repositório é CC0 (inventário §10).
**Regra do projeto:** usar somente a release atual CC0 e guardar cópia do `LICENSE`.
Não misturar arquivos de download antigo (época CC-BY) com a release CC0 — se algum arquivo
antigo entrar, ele volta a exigir atribuição CC BY e esta seção precisa ser refeita.

### 3.3 Regra geral das Karoryfer/Versilian/FreePats

Vale para todas as CC0 da §2: a versão que conta é a do **download final efetivamente
convertido**. Guardar, por biblioteca: `LICENSE`/`README` como baixados, URL, data e hash
do pacote. Página de marketing não substitui o arquivo de licença do pacote.

---

## 4. ShittyKit — pedidos extras do autor além da CC BY 4.0

Fonte dos pedidos: `readmefirst.txt` dentro do zip do ShittyKit, conforme registrado no
manifest da demo e no inventário (§11). **[confirmar o texto literal no zip final — este
rascunho trabalha com o resumo registrado, não com citação literal]**

Leitura honesta (inventário §11): a CC BY 4.0 **não** impõe incluir arquivos originais em
obras derivadas nem manter os arquivos originais; são **pedidos do autor**, não termos da
licença. O projeto os trata como compromisso de cortesia a decidir **antes** de
redistribuir — nunca apresentando os pedidos como se fossem a licença, e nunca apresentando
a licença como se contivesse os pedidos.

| # | Pedido do autor (resumo registrado) | Já é exigência da CC BY? | Como atender na prática | Custo / impacto | Fica para Gabriel decidir |
|---|---|---|---|---|---|
| 1 | Manter os arquivos originais | Não | Opção A: incluir no instalador/pack uma pasta `originals/ShittyKit/` com os WAV/XML originais intocados. Opção B: não incluir, mas apontar para a fonte oficial (§1.6) no NOTICE e na tela de créditos. Opção C: pack separado opcional "fontes originais" para download. | A: +~352,5 MiB (tamanho do zip, inventário §11) no instalador, duplicando o áudio do kit; manutenção simples. B: custo ~zero, mas atende só parcialmente ao espírito do pedido. C: instalador enxuto, custo de hospedar/manter um segundo artefato e de explicar a opção. | Qual opção (A/B/C) — e se a resposta muda se o OpenDrums for vendido vs. gratuito |
| 2 | Descrever as modificações | **Sim** — a CC BY 4.0 exige indicar modificações | Já atendido por este NOTICE (§0 + §1.6) e pela tela de créditos; manter a descrição específica do ShittyKit (desmembrar 8 canais, M/S, grupos de velocity, balanceamento só em preset) sempre que a conversão mudar. | Custo ~zero (texto). Impacto: nenhum no tamanho. | Só aprovar o texto final |
| 3 | Incluir os WAV/XML originais em derivados | Não | Mesmo leque do item 1 (na prática, 1 e 3 se resolvem juntos): pasta de originais no pack, link para a fonte, ou pack opcional. Se for pasta: incluir também `licence.html` e `readmefirst.txt` originais, sem editar. | Idem item 1. Atenção extra: redistribuir os originais é permitido pela CC BY (com atribuição), então o custo é de tamanho/manutenção, não jurídico. | Idem item 1; e se incluir também os originais dos **outros** kits CC BY por consistência (impacto de tamanho muito maior — Crocell/Aasimonster são GBs) ou só do ShittyKit, por ser pedido expresso |

**Decisão de Gabriel (29/12/2026):** Garage como download opcional separado,
fora do instalador principal, com originais intocados e descrição das
modificações no pacote opcional — atendendo aos itens 1, 2 e 3 sem inflar o
instalador principal. O archive de packs do CI deve conter
`garage-originals/` (WAV/XML originais + `licence.html` + `readmefirst.txt`).

---

## 5. Licença do próprio OpenDrums — [a definir pelo autor]

**[licença a definir pelo autor]** — código, presets, grooves MIDI, síntese própria e
arte 3D não são cobertos por este NOTICE e ainda não têm licença publicada (não há
arquivo `LICENSE` neste repositório até Gabriel decidir). Os samples CC BY/CC0 vão em
packs separados por kit, como assets de release — nunca neste repositório.

---

## 6. Exclusões registradas (material de terceiro que NÃO entra)

Estas exclusões fazem parte da conversão e devem ser verificadas arquivo a arquivo
(metadado de origem), não só declaradas:

1. **Aasimonster2 — canal do módulo Alesis DM5** (sample "Speed Metal" disparado por
   trigger): é sample de terceiro, **não** é microfone e a licença dele **não** é a CC BY
   do kit. **Excluir da conversão**; não entra no instalador, em preset nem em demo pública.
2. **Aasimonster2 — canais de trigger** (incl. trigger DDrum da caixa): sinal de trigger,
   não áudio de microfone. Excluir.
3. **MuldjordKit — canal de trigger** (DDrum nos bumbos): idem, não entra como áudio.
   (Os triggers dos demais kits DrumGizmo, quando existirem no pacote, seguem a mesma
   regra: trigger não é microfone e não é redistribuído como sample.)
4. **MuldjordKit — samples com bug conhecidos** `3-RideL` (golpe duplo) e `1-HihatOpen`
   (vazio), em camadas baixas: excluir/substituir na conversão e registrar a substituição
   (se a substituição vier de outra camada do mesmo kit, continua CC BY do mesmo autor).
5. **Sommerhack 2016 — samples defeituosos:** caneca de metal fraca (1–19) truncada
   (~3 ms) e velocities com clipping em float: excluir na conversão (§1.7).
6. **Fora do escopo por decisão anterior** (inventário §14): AVL Drumkits e Salamander
   Drumkit (CC-BY-SA), SM Drums (licença não confirmada), samples sintéticos de teste e
   808/909. Se algum voltar à lista, este NOTICE precisa de seção nova antes do uso.

---

## 7. Texto pronto para o plugin e o instalador

### 7.1 Tela About/Créditos do plugin — PT

> **Créditos dos samples**
>
> O OpenDrums usa gravações de bateria e percussão de autores que as liberaram sob licenças
> Creative Commons. Os samples foram convertidos (FLAC 48 kHz), recortados, remapeados e
> mixados a partir dos canais de microfone originais para este plugin. Nenhum autor abaixo
> endossa o OpenDrums.
>
> **Agradecimento:** obrigado ao SFZ Instruments e à comunidade SFZ
> (https://sfzinstruments.github.io/drums/), que mantêm o catálogo e os
> repositórios de onde vieram vários destes kits em formato SFZ aberto.
>
> **CC BY 4.0 — atribuição obrigatória**
> (https://creativecommons.org/licenses/by/4.0/)
>
> • Studio Kit: DRSKit, da equipe DrumGizmo (Lars Muldjord, Bent Bisballe Nyeng), kit
> emprestado por Jes Eiler (DRSDrums); porte SFZ de kinwie.
> Fonte: https://github.com/sfzinstruments/DrumGizmo.DRSKit
>
> • Arena Kit: MuldjordKit, de Lars Muldjord / equipe DrumGizmo; porte SFZ de kinwie.
> Fonte: https://github.com/sfzinstruments/DrumGizmo.MuldjordKit
>
> • Metal Kit: CrocellKit, da equipe DrumGizmo — kit de Andreas (Crocell), microfones de
> Jacob Olsen (JBOSound), amostragem de Lars Muldjord.
> Fonte: https://drumgizmo.org/wiki/doku.php?id=kits:crocellkit
>
> • Extreme Kit: The Aasimonster, da equipe DrumGizmo (kit da banda DIE / Execution Room).
> O canal de sample do módulo Alesis DM5 e os canais de trigger do pacote original foram
> omitidos.
> Fonte: https://drumgizmo.org/wiki/doku.php?id=kits:the_aasimonster
>
> • Naked Kit: Naked Drums, de Wilkinson Audio; versão SFZ de kinwie.
> Fonte: https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums
>
> • Garage Kit: ShittyKit, de Herr Doktor Sardonicus **[confirmar forma do nome]**.
> Fonte: https://drumgizmo.org/wiki/doku.php?id=kits:shittykit
>
> • Percussão de objetos: Sommerhack 2016 Kit, de DrumGizmo.org.
> Fonte: https://drumgizmo.org/wiki/doku.php?id=kits:sommerhack-kit
>
> Drum samples provided by DrumGizmo.org. Se você publicar música feita com os kits
> DrumGizmo e houver créditos do álbum, inclua essa linha nos créditos.
>
> **CC0 1.0 — crédito voluntário** (a licença não exige atribuição;
> https://creativecommons.org/publicdomain/zero/1.0/)
>
> • Rusty Kit: Big Rusty Drums — Karoryfer Samples (CC0)
> • Unruly Kit: Unruly Drums — Karoryfer Samples (CC0)
> • Jazz Kit: Virtuosity Drums — Versilian Studios LLC e Karoryfer Lecolds, tocado por
> Austin McMahon (CC0)
> • Brushes Kit: Swirly Drums — Karoryfer Samples (CC0)
> • Vintage Kit: Gogodze Phu Vol II — Karoryfer Samples (CC0) **[+ prato emprestado, a
> decidir]**
> • Biblioteca de caixas: Frankensnare — Karoryfer Samples (CC0)
> • Biblioteca de chimbal: The Hat With The Phat — Karoryfer Samples (CC0)
> • Percussão: Gogodze Phu Vol I — Karoryfer Samples (CC0); VCSL — Versilian Studios LLC
> (CC0); FreePats World Percussion — Xavimart, Gonzalo e Roberto (CC0), com claves/conga da
> VCSL
>
> Parte da percussão brasileira é síntese própria do OpenDrums, sem samples de terceiros.
>
> Texto completo de atribuições e modificações: arquivo NOTICE instalado com o plugin
> **[confirmar caminho/nome final]**.

### 7.2 Plugin About/Credits screen — EN

> **Sample credits**
>
> OpenDrums uses drum and percussion recordings released by their authors under Creative
> Commons licences. The samples were converted (FLAC 48 kHz), trimmed, remapped and mixed
> from the original microphone channels for this plugin. None of the authors below endorse
> OpenDrums.
>
> **Thank you:** thanks to SFZ Instruments and the SFZ community
> (https://sfzinstruments.github.io/drums/), who maintain the catalogue and the
> repositories several of these kits came from, in open SFZ format.
>
> **CC BY 4.0 — attribution required**
> (https://creativecommons.org/licenses/by/4.0/)
>
> • Studio Kit: DRSKit by the DrumGizmo team (Lars Muldjord, Bent Bisballe Nyeng), kit lent
> by Jes Eiler (DRSDrums); SFZ port by kinwie.
> Source: https://github.com/sfzinstruments/DrumGizmo.DRSKit
>
> • Arena Kit: MuldjordKit by Lars Muldjord / the DrumGizmo team; SFZ port by kinwie.
> Source: https://github.com/sfzinstruments/DrumGizmo.MuldjordKit
>
> • Metal Kit: CrocellKit by the DrumGizmo team — kit of Andreas (Crocell), microphone
> setup by Jacob Olsen (JBOSound), sampled by Lars Muldjord.
> Source: https://drumgizmo.org/wiki/doku.php?id=kits:crocellkit
>
> • Extreme Kit: The Aasimonster by the DrumGizmo team (kit of DIE / Execution Room). The
> Alesis DM5 trigger sample channel and the trigger channels of the original package were
> omitted.
> Source: https://drumgizmo.org/wiki/doku.php?id=kits:the_aasimonster
>
> • Naked Kit: Naked Drums by Wilkinson Audio; SFZ version by kinwie.
> Source: https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums
>
> • Garage Kit: ShittyKit by Herr Doktor Sardonicus **[confirm name form]**.
> Source: https://drumgizmo.org/wiki/doku.php?id=kits:shittykit
>
> • Object percussion: Sommerhack 2016 Kit by DrumGizmo.org.
> Source: https://drumgizmo.org/wiki/doku.php?id=kits:sommerhack-kit
>
> Drum samples provided by DrumGizmo.org. If you release music made with the DrumGizmo kits
> and there are album credits, please include that line in the credits.
>
> **CC0 1.0 — voluntary credit** (the licence does not require attribution;
> https://creativecommons.org/publicdomain/zero/1.0/)
>
> • Rusty Kit: Big Rusty Drums — Karoryfer Samples (CC0)
> • Unruly Kit: Unruly Drums — Karoryfer Samples (CC0)
> • Jazz Kit: Virtuosity Drums — Versilian Studios LLC and Karoryfer Lecolds, performed by
> Austin McMahon (CC0)
> • Brushes Kit: Swirly Drums — Karoryfer Samples (CC0)
> • Vintage Kit: Gogodze Phu Vol II — Karoryfer Samples (CC0) **[+ borrowed cymbal, to be
> decided]**
> • Snare library: Frankensnare — Karoryfer Samples (CC0)
> • Hi-hat library: The Hat With The Phat — Karoryfer Samples (CC0)
> • Percussion: Gogodze Phu Vol I — Karoryfer Samples (CC0); VCSL — Versilian Studios LLC
> (CC0); FreePats World Percussion — Xavimart, Gonzalo and Roberto (CC0), with claves/conga
> from VCSL
>
> Part of the Brazilian percussion is OpenDrums' own synthesis, with no third-party samples.
>
> Full attribution and modification notice: the NOTICE file installed with the plugin
> **[confirm final path/name]**.

### 7.3 Instalador — PT (tela de licença/créditos e arquivo instalado)

> **Samples de terceiros e licenças**
>
> Este instalador contém samples de bateria e percussão de terceiros, convertidos,
> recortados, remapeados e mixados a partir dos canais originais para o OpenDrums:
>
> • Sob **CC BY 4.0** (atribuição obrigatória —
> https://creativecommons.org/licenses/by/4.0/): DRSKit e MuldjordKit (equipe DrumGizmo /
> Lars Muldjord, kit DRS emprestado por Jes Eiler/DRSDrums, portes SFZ de kinwie),
> CrocellKit (equipe DrumGizmo; kit de Andreas/Crocell, microfones de Jacob Olsen/JBOSound),
> The Aasimonster (equipe DrumGizmo; kit da banda DIE — canal DM5 e triggers omitidos),
> Naked Drums (Wilkinson Audio; SFZ de kinwie), ShittyKit (Herr Doktor Sardonicus
> **[confirmar]**) e Sommerhack 2016 Kit (DrumGizmo.org).
> Drum samples provided by DrumGizmo.org.
>
> • Sob **CC0 1.0** (sem exigência de atribuição; crédito voluntário no arquivo NOTICE):
> Big Rusty Drums, Unruly Drums, Swirly Drums, Gogodze Phu Vol I e Vol II, Frankensnare e
> The Hat With The Phat (Karoryfer Samples); Virtuosity Drums e VCSL (Versilian Studios
> LLC; Virtuosity também Karoryfer Lecolds, tocado por Austin McMahon); FreePats World
> Percussion (Xavimart, Gonzalo e Roberto; claves/conga da VCSL).
>
> O texto completo, com fonte e modificações de cada kit, está no arquivo NOTICE instalado
> junto ao plugin **[confirmar caminho]** e na tela About/Créditos. Nenhum autor endossa o
> OpenDrums. Material Creative Commons é fornecido "como está", sem garantia.
>
> **[Se Gabriel decidir incluir os originais do ShittyKit (§4): acrescentar aqui a frase
> sobre a pasta de arquivos originais e o caminho dela.]**

### 7.4 Installer — EN

> **Third-party samples and licences**
>
> This installer contains third-party drum and percussion samples, converted, trimmed,
> remapped and mixed from the original channels for OpenDrums:
>
> • Under **CC BY 4.0** (attribution required —
> https://creativecommons.org/licenses/by/4.0/): DRSKit and MuldjordKit (DrumGizmo team /
> Lars Muldjord, DRS kit lent by Jes Eiler/DRSDrums, SFZ ports by kinwie), CrocellKit
> (DrumGizmo team; kit of Andreas/Crocell, microphones by Jacob Olsen/JBOSound), The
> Aasimonster (DrumGizmo team; kit of the band DIE — DM5 channel and triggers omitted),
> Naked Drums (Wilkinson Audio; SFZ by kinwie), ShittyKit (Herr Doktor Sardonicus
> **[confirm]**) and Sommerhack 2016 Kit (DrumGizmo.org).
> Drum samples provided by DrumGizmo.org.
>
> • Under **CC0 1.0** (no attribution required; voluntary credit in the NOTICE file): Big
> Rusty Drums, Unruly Drums, Swirly Drums, Gogodze Phu Vol I and Vol II, Frankensnare and
> The Hat With The Phat (Karoryfer Samples); Virtuosity Drums and VCSL (Versilian Studios
> LLC; Virtuosity also Karoryfer Lecolds, performed by Austin McMahon); FreePats World
> Percussion (Xavimart, Gonzalo and Roberto; claves/conga from VCSL).
>
> The full text, with the source and modifications of each kit, is in the NOTICE file
> installed with the plugin **[confirm path]** and on the About/Credits screen. No author
> endorses OpenDrums. Creative Commons material is provided "as is", without warranty.
>
> **[If Gabriel decides to ship the ShittyKit originals (§4): add the sentence about the
> originals folder and its path here.]**

---

## 8. Pendências de confirmação (checklist antes de publicar)

1. [ ] Reconfirmar visualmente a seção License de **CrocellKit, ShittyKit e Sommerhack** na
   wiki/pacote final (não renderizou nos fetches de 28/12/2026) e a página oficial do
   **Aasimonster** (falhou ao abrir); guardar cópia de cada LICENSE/README/licence.html.
2. [ ] Grafias e papéis: Bent Bisballe Nyeng e lista completa da equipe DrumGizmo no DRSKit;
   sobrenome de Deva; sobrenome de Andreas (Crocell) e papéis exatos no CrocellKit; papéis
   no Aasimonster (Chaot4 e demais); forma do crédito do ShittyKit ("Herr Doktor
   Sardonicus" × "Sardonicus"); autores individuais do Sommerhack, se houver.
3. [ ] URLs exatas: wiki `kits:drskit` e `kits:muldjordkit`; páginas Karoryfer de cada
   biblioteca; página Versilian do Virtuosity; página FreePats; URL canônica da CC0.
4. [ ] Texto literal dos pedidos extras do ShittyKit no `readmefirst.txt` do zip final +
   decisão de Gabriel na §4 (pasta de originais × link × pack opcional).
5. [ ] Crash/ride emprestados do Vintage Kit (decisão de ouvido de Gabriel) → completar
   §2 e §7 com a origem escolhida.
6. [ ] Hat With The Phat e Gogodze Vol II: baixar só a release CC0, guardar LICENSE com
   data/hash (§3); idem para todas as CC0.
7. [ ] Decisões de conversão que mudam a descrição de modificações: decodificar M/S
   (ShittyKit, Naked) × expor Mid/Side; eventual redução de camadas/RR (Crocell/
   Aasimonster/Hat) — registrar na §0/§1 antes de publicar.
8. [ ] Verificação arquivo a arquivo das exclusões da §6 (DM5, triggers, samples com bug/
   defeituosos) via metadado de origem.
9. [ ] Licença do próprio OpenDrums e caminho/nome final do NOTICE instalado (§5, §7).
10. [ ] Revisão final do texto PT/EN com os nomes confirmados — nenhuma linha de crédito
    vai ao ar com **[confirmar]** dentro.

---

*Base: `INVENTARIO-SAMPLES.md` (28/12/2026) e manifests das demos citados nele.
Reconfirmações desta frente em 28/12/2026: página do repositório do Naked Drums (CC BY 4.0,
Wilkinson Audio, SFZ de kinwie) e páginas da wiki do DrumGizmo de CrocellKit, ShittyKit e
Sommerhack (abriram, mas a seção License não veio no fetch — por isso o [confirmar]);
página do Aasimonster falhou ao abrir. Nada foi publicado nem enviado (push) nesta frente.*
