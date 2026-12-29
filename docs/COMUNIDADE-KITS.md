# OpenDrums — envio de kits da comunidade (desenho completo)

> **Status:** rascunho de desenho, 28/12/2026, a pedido de Gabriel (17:22 -03):
> usuários criam kits **sonoros e visuais** e solicitam o acréscimo ao projeto.
> Nada publicado, nenhum push, nenhum canal de envio aberto por este documento.
> Base: `../IMPORTAR-SFZ.md` (importador SFZ já prototipado e testado) e o pack
> interno `kit.json` + FLAC por stem (`packs/studio-kit/`, `packs/percussao/`).
> Itens marcados **[decidir]** são decisão de Gabriel antes de abrir o canal.
> Este documento não é parecer jurídico.

## 0. Princípios (valem para todo o resto)

1. **Enviar ≠ entrar.** O envio é uma *solicitação* de inclusão. **Não há
   promessa de inclusão**, de prazo de resposta, de posição no catálogo nem de
   permanência em versões futuras. A decisão final é humana e do mantenedor
   (Gabriel), inclusive por critério estético/sonoro, sem obrigação de
   justificativa detalhada.
2. **Comunidade ≠ importação local.** Importar SFZ para uso próprio
   (`IMPORTAR-SFZ.md`) é uso local, sem redistribuição, com licença apenas
   *declarada* pelo usuário. Kit da comunidade é **redistribuído** pelo
   projeto — por isso licença, procedência e qualidade são verificadas antes,
   e o padrão é muito mais estrito. Um kit que importa bem localmente pode ser
   recusado para distribuição.
3. **Nada executável, nunca.** Kit é dado: áudio, imagem, texto, JSON. Nenhum
   código do remetente roda em nenhuma etapa (nem no plugin, nem na revisão).
4. **Atribuição é parte do kit**, não rodapé opcional: viaja no pack, no
   plugin (About/Créditos e página do kit) e na página do projeto.
5. **O autor continua dono do que é dele.** O envio concede ao projeto uma
   licença de distribuição nos termos declarados (§6); não transfere
   propriedade. Retirada e correção têm caminho próprio (§11).
6. **Transparência de estado:** o remetente sempre sabe em que estado o envio
   está (§9), mesmo quando a resposta é "não".

## 1. O que pode ser enviado

| Tipo | Descrição | Destino se aprovado |
|---|---|---|
| **Kit de bateria completo** | Conjunto de peças mapeadas nos slots canônicos (kick, snare, tom1–3, floor, hihat, crash1/2, ride, splash, china, cowbell, tambourine) | Browser lateral, seção "Comunidade" |
| **Kit de percussão** | Instrumentos de percussão (um stem close por golpe é aceitável, como no pack `percussao`) | Seção Percussão / Comunidade |
| **Peça avulsa** | Uma caixa, um chimbal, um prato etc. para troca de peça dentro de outros kits (como Frankensnare / Hat With The Phat) | Biblioteca de peças da família |
| **Só visual (acabamento)** | Acabamento/finish aplicável a peças existentes, sem áudio novo | Lista de acabamentos **[decidir se entra na v1]** |

Fora do escopo: presets/grooves avulsos (fluxo próprio, se um dia houver),
kits melódicos/multisample de teclado (o motor é one-shot de bateria),
drum machines 808/909 (plugins separados, decisão de 28/12/2026) e qualquer
coisa que exija código novo no motor para soar (envelope, filtro, LFO,
keyswitch, condições de CC — limites herdados do importador SFZ).

## 2. Formatos aceitos

Duas vias equivalentes; nas duas, o destino final é o mesmo pack interno
(`kit.json` + `audio/*.flac` + `LICENSE.txt` + `NOTICE.txt` +
`manifest.sha256`), gerado/conferido pela equipe do projeto — **o pack
distribuído é sempre reconstruído e revalidado do nosso lado**, nunca o
arquivo do remetente republicado como veio.

### Via A — pack OpenDrums pronto (preferida para quem já usa o plugin)

Pasta (zipada para envio) no formato interno atual:

```
meu-kit/
  kit.json            # schema_version 1: id, name, source{...}, slots, pieces[]
  audio/*.flac        # um FLAC por stem (close/overhead/room/bleed)
  LICENSE.txt
  NOTICE.txt
  manifest.sha256
  visual/             # §4
  envio.json          # metadados do envio (§5)
```

- `pieces[]` com `family`, `label`, `diameter_in`, `depth_in`, `finish_id`,
  `gain_db` e `articulations[]` (camadas de velocity cobrindo 1–127 sem
  buraco, takes de round-robin inteiros, stems por mic).
- `mic_layout`: `full` (close+overhead+room[+bleed]), `close-only` ou
  `imported` (parcial) — **não se inventa mic que a gravação não tem**; kit
  com um sample estéreo mixado por golpe entra como stem close estéreo e a
  sala vem do reverb.
- Validação local antes de enviar: o mesmo `validar_pack.py` do projeto
  **[decidir: publicar o validador para a comunidade rodar antes do envio —
  recomendado, corta metade das recusas técnicas]**.

### Via B — SFZ + áudio (para quem gravou/montou fora)

```
meu-kit/
  meu-kit.sfz         # + includes relativos, dentro da pasta
  samples/*.wav|flac|aiff|ogg
  visual/             # §4
  envio.json
  LICENSE.txt         # texto da licença declarada (§6)
```

- Vale o desenho do `IMPORTAR-SFZ.md`: mapeamento GM → slot/strip/choke
  (36 bumbo, 38 caixa, 40 rimshot, 42/46 chimbal, 49/57 crashes, 51/53 ride,
  50/48/45/43 tons/surdo, 55 splash, 52 china, 56 cowbell, 54 tambourine),
  nome do sample refinando articulação (rimshot, sidestick, bell, edge,
  choke, pedal/semi-open/open → `openness`/CC4), `lovel/hivel` → camadas,
  `seq_length/seq_position` → round-robin, mics reconhecíveis no nome
  (`overhead/oh`, `room/amb`, `bleed`, resto = close).
- Opcodes fora do representável (envelopes `ampeg_*`, filtro, LFO, loop,
  keyswitch `sw_*`, `on_locc`, `delay`, release triggers, `<curve>`) são
  **reportados no plano de conversão e ignorados** — se o caráter do kit
  depende deles, o kit não serve para distribuição neste motor.
- Região fora do mapa GM ou faixa larga sem `pitch_keycenter` não é chutada:
  o remetente declara o mapeamento pretendido em `envio.json`
  (`mapeamento_manual`), como o `--mapeamento` do protótipo.
- Formatos vizinhos **não** aceitos nesta via: `.ariax`/ARIA, DrumGizmo XML,
  Kontakt, DecentSampler, SoundFont. Quem tem o kit nesses formatos converte
  para SFZ/pack antes, por conta própria, e declara a conversão.

### Regras comuns às duas vias

- **Um `.zip` por envio**, sem senha, sem arquivos ocultos, sem links
  simbólicos, sem caminhos absolutos/`..`. Tamanho máximo **[decidir:
  sugestão 2 GB zipado / 4 GB descompactado; acima disso, link de download
  combinado caso a caso, nunca anexo gigante sem aviso]**.
- Áudio: WAV/FLAC/AIFF/OGG na entrada; destino sempre FLAC. Sample rate
  nativo preservado na conversão, SR único por pack **[decidir: padronizar
  48 kHz como nos kits de fábrica ou aceitar 44,1 kHz declarado]**; bit depth
  de origem preservado (16/24; float 32 só com headroom declarado).
- Nomes de arquivo: minúsculas ASCII com hífen, sem marca de terceiro no nome
  (`snare-hit-v001-031-t01-close.flac`, padrão dos packs atuais). Nome de
  marca/modelo real só no texto descritivo, como referência factual, nunca
  como nome do kit/peça nem sugerindo endosso (§6.4).
- Nada de arquivo executável ou script em nenhuma pasta (§10) — presença de
  um reprova o envio na triagem automática, sem revisão humana do conteúdo.

## 3. Conteúdo sonoro mínimo

Não é concurso de tamanho; é o mínimo para o kit ser tocável de verdade:

- **Kit de bateria:** pelo menos kick, snare (hit + rimshot ou sidestick),
  hihat (fechado, aberto e pedal), um tom, floor tom, crash e ride (bow +
  bell ou edge). Slots vazios são declarados em `empty_slots`, não fingidos.
- **Camadas de velocity:** cobertura 1–127 sem buraco em cada articulação;
  recomendação prática ≥ 4 camadas nas peças principais (kick/snare/hat),
  ≥ 2 nas demais. Buraco fechado por extensão da camada vizinha é recurso do
  importador local — em kit distribuído, buraco é defeito a corrigir na
  origem ou declarar como limitação conhecida.
- **Round-robin:** ≥ 2 takes por camada nas peças de repetição rápida
  (snare, hat, ride) é fortemente recomendado; take único é aceito se
  declarado, com a ressalva visível na página do kit.
- **Choke:** crash/ride/china/splash com articulação de choke quando a
  gravação tiver; grupo de choke vem do slot, não do arquivo.
- **Demonstração:** um áudio de demonstração (WAV/FLAC, 30–90 s, groove
  tocado só com o kit, sem processamento externo além do mixer do próprio
  OpenDrums quando aplicável) + opcionalmente o MIDI da demo. A demo é
  conferida contra os samples: demo que não soa como o kit é motivo de
  devolução.

## 4. Pacote visual

O kit da comunidade aparece na mesma cena dos kits de fábrica (kit 3D
fotorrealista atrás do kit, salas que mudam com o reverb). Como nem todo
remetente renderiza 3D, há **três níveis**, e o nível fica visível na página
do kit — nunca se finge um visual que o kit não tem:

| Nível | O remetente envia | Como aparece |
|---|---|---|
| **V1 — foto/preview** (mínimo obrigatório) | Fotos reais do kit/peças + preview | Sprite genérico neutro do slot com o acabamento declarado; foto na página do kit e no browser |
| **V2 — acabamento** | V1 + material de acabamento (cor/textura) | Peças do modelo padrão vestidas com o acabamento do remetente |
| **V3 — sprites próprios** | V1 + sprites recortados por peça | Peças próprias na cena, se passarem na revisão visual |

### 4.1 Obrigatório em todos os níveis

- **Preview do kit montado:** imagem 16:9, mínimo 1920×1080 (PNG ou JPG de
  alta qualidade), kit inteiro visível, sem texto/logo sobreposto, sem
  marca d'água. É a imagem do browser e da página do kit.
- **Foto por peça:** cada peça sampleada fotografada (fundo neutro de
  preferência), mostrando o acabamento real. Foto de celular bem iluminada
  serve; foto de catálogo de fabricante **não** serve (direito de imagem e
  porque não é a peça gravada).
- **Tamanhos reais por peça:** diâmetro × profundidade em polegadas
  (`diameter_in`/`depth_in` do `kit.json`), medidos na peça gravada — é o que
  escala a peça na cena. Tamanho desconhecido = declarado desconhecido e usa
  o padrão do slot; **não se inventa medida**. Pratos: diâmetro e tipo
  (crash/ride/hat/splash/china) + peso opcional.
- **Acabamento declarado:** nome do acabamento (`finish_id` sugerido),
  cor predominante (hex aproximado), material (madeira/metal/acrílico/
  couro etc.), ferragens (cromada/preta/dourada) e qualquer detalhe que
  identifique a peça (badge, furação, aro).
- **Direitos da imagem:** foto/render é do remetente ou licenciado para
  redistribuição, declarado junto com o áudio (§6). Pessoa identificável na
  foto exige autorização dela; placa, endereço e metadados EXIF de localização
  são removidos na triagem.

### 4.2 Nível V2 — acabamento aplicável

- Textura do casco: imagem retangular repetível (wrap) mínimo 1024×512,
  sem costura visível, ou cor sólida + descrição do veio/flake.
- Aros, canoas e ferragens: cor/acabamento declarados; textura só se for o
  diferencial da peça.
- O resultado é renderizado pela equipe no modelo padrão e **aprovado pelo
  remetente antes de publicar** (ele confere se parece a peça dele) — e por
  Gabriel, como qualquer decisão estética do projeto.

### 4.3 Nível V3 — sprites próprios

Seguindo `../SPRITES-HITTEST.md` (canvas 1280×720 @1×, master 2×):

- Um PNG RGBA **recortado** (bbox do alfa + margem) por peça, renderizado/
  fotografado em ângulo compatível com a cena (atrás do kit, olhando para o
  cenário), luz neutra comparável à Sala Grande — a grade de cor por sala é
  aplicada em código, então sprite já tingido de uma sala específica quebra
  nas outras sete.
- Nome: `visual/sprites/<slot>-<peca>@2x.png`; manifesto com offset/tamanho
  em fração do canvas, pivô, ordem `z` e zonas de clique (centro/borda/aro,
  cúpula/corpo/borda) — ou a equipe gera o manifesto a partir dos sprites,
  se o remetente não souber.
- Sem silkscreen/texto/logo nos sprites (padrão do projeto); rótulo é código.
- Sprite de origem fotográfica recortada é aceito se o recorte for limpo;
  franja de fundo, sombra embutida incompatível ou perspectiva errada =
  devolução para V1/V2, sem drama.
- **Fonte 3D (`.blend` etc.) é opcional e nunca executada**: arquivo 3D pode
  conter script; se enviado, fica em quarentena, é aberto sem rodar scripts
  e só serve como referência. O que entra no plugin é sempre o sprite
  renderizado e conferido, não o arquivo-fonte.

## 5. Metadados do envio (`envio.json`)

Arquivo único, legível por máquina e por humano, na raiz do zip. Campos
obrigatórios marcados com `*`:

```jsonc
{
  "schema": "opendrums-envio-comunidade/1",
  "tipo": "kit-bateria",              // kit-bateria | kit-percussao | peca | acabamento
  "via": "pack",                      // pack | sfz
  "kit": {
    "nome*": "Garagem do Zé",         // nome de exibição, sem marca de terceiro
    "id_sugerido*": "garagem-do-ze",  // minúsculas ASCII com hífen; id final é do projeto (§12)
    "descricao*": "Kit de garagem gravado com 4 mics...",
    "generos": ["rock", "indie"],
    "nivel_visual*": "V1",            // V1 | V2 | V3
    "pecas*": [                       // espelha kit.json quando via=pack
      { "slot": "snare", "label": "Caixa de madeira 14x5.5",
        "diameter_in": 14, "depth_in": 5.5, "finish": "natural fosco",
        "articulacoes": ["hit", "rimshot", "sidestick"] }
    ],
    "mapeamento_manual": {},          // via=sfz: tecla -> slot/articulacao
    "limitacoes_conhecidas": ["ride sem bell", "hat com 2 camadas"]
  },
  "autor*": {
    "nome_credito*": "Nome como deve aparecer nos créditos",
    "contato*": "e-mail para a revisão (não publicado)",
    "site": "opcional, publicado se o autor quiser",
    "pais": "opcional"
  },
  "gravacao*": {
    "como_foi_gravado": "sala, mics, interface, quem tocou",
    "processamento": "EQ/comp/normalização aplicados, ou 'nenhum'",
    "origem_dos_sons*": "gravacao-propria",  // gravacao-propria | sintese-propria |
                                             // terceiros-licenciado | misto (detalhar em componentes)
    "componentes_de_terceiros": []    // §6.3 — vazio se tudo é do autor
  },
  "licenca*": {
    "spdx*": "CC-BY-4.0",
    "atribuicao*": "Linha de crédito pronta (§6.2)",
    "url_fonte": "onde o kit também vive, se viver",
    "modificacoes": "o que o autor fez sobre a fonte, se houver"
  },
  "declaracao*": { "aceita": true, "data": "2026-12-28", "versao_texto": "1" },
  "versao_do_envio*": "1.0.0",
  "changelog": "o que mudou desde o envio anterior, se for reenvio"
}
```

Regras: contato nunca é publicado; nome de crédito é o que aparece no plugin
(pode ser pseudônimo); metadado que contradiz o conteúdo (peça listada que
não está no áudio, tamanho que não bate com a foto) é devolução na triagem.

## 6. Licença, atribuição e declaração de direitos

### 6.1 Licenças aceitas

- **Aceitas de saída:** CC0 1.0 e CC BY 4.0 — as mesmas famílias dos kits de
  fábrica (CC BY com atribuição no NOTICE; CC0 creditado voluntariamente).
- **Caso a caso, decisão de Gabriel:** CC BY-SA (obriga o derivado à mesma
  licença — impacto no pack reconstruído), licenças próprias permissivas
  claras, domínio público comprovado.
- **Não aceitas para distribuição:** CC BY-NC / BY-ND (o projeto pode um dia
  cobrar pelo plugin ou por packs; ND impede a conversão/adaptação que o
  motor exige), licença "uso pessoal", EULA de sample pack comercial, "free
  for producers" sem texto de licença, licença desconhecida ou ausente.
  Sem licença clara = não entra, mesmo que o som seja ótimo. (Para uso
  pessoal, o importador SFZ local continua existindo.)
- A licença cobre **áudio e imagem** do envio; se forem diferentes, declarar
  as duas. O texto integral da licença vai em `LICENSE.txt` dentro do pack
  distribuído, junto do `NOTICE.txt` com a atribuição.

### 6.2 Atribuição obrigatória

Linha pronta fornecida pelo autor, no formato do NOTICE do projeto
(autor, título, fonte, licença, modificações), ex.:

> "Garagem do Zé samples and photos by Nome do Autor, licensed under
> CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Converted to
> FLAC, trimmed, remapped (velocity layers / round-robins / articulations)
> and mixed from the original microphone channels for OpenDrums."

Ela aparece: no `NOTICE.txt` do pack, na tela About/Créditos, na página do
kit no browser (autor + licença + link) e na página do projeto. Se a fonte
exige crédito em créditos de álbum de quem compõe (como os kits DrumGizmo),
essa instrução é repassada ao usuário na página do kit — a atribuição do
plugin não substitui o crédito no álbum. Nenhum autor endossa o OpenDrums ou
a Yaguareté Audio, e vice-versa.

### 6.3 Proibição de samples de terceiros sem licença

- **Proibido** enviar sample, foto, sprite ou textura de terceiro sem licença
  que permita redistribuição nos termos do §6.1. Isso inclui: sample pack
  comercial ou gratuito de uso pessoal, kit ripado de outro plugin/biblioteca
  (Kontakt, Superior/EZdrummer, BFD, Addictive etc.), sample de música
  alheia, foto de catálogo/site de fabricante, sprite/render de terceiro.
- Componente de terceiro **licenciado** é permitido se declarado item a item
  em `componentes_de_terceiros`: o quê, autor, fonte (URL), licença, e cópia
  do texto da licença no zip. Componente não declarado descoberto na revisão
  = recusa do envio inteiro, não só do item.
- Som **sintetizado** pelo autor é bem-vindo (o projeto tem percussão
  híbrida VCSL CC0 + síntese), declarado como `sintese-propria` com a
  ferramenta/método em uma linha. Som gerado por IA: declarar ferramenta e
  termos dela **[decidir política: sugestão — aceitar só com declaração
  explícita e termos que permitam redistribuição; na dúvida, recusar]**.
- Gravação de instrumento de marca é permitida (o som da peça do autor é do
  autor), mas nome/logo da marca não vira nome do kit nem aparece nos
  sprites; referência factual na descrição ("caixa de maple 14×5.5") é o
  limite.

### 6.4 Declaração de direitos (texto do aceite, versão 1)

O remetente aceita, no ato do envio (checkbox + registro em `envio.json`):

> Declaro que sou o autor deste kit (áudio e imagens) ou que tenho licença
> escrita de todos os autores envolvidos para redistribuí-lo sob a licença
> declarada neste envio; que nenhum sample, foto ou textura de terceiro sem
> licença de redistribuição faz parte do pacote, exceto os componentes
> listados em `componentes_de_terceiros` com suas licenças; que o pacote não
> contém código executável; e que concedo ao projeto OpenDrums o direito de
> converter, adaptar tecnicamente (formato, mapeamento, mixagem de mics,
> calibração de ganho, renderização do acabamento), distribuir e divulgar o
> kit sob a licença declarada, com a atribuição indicada. Entendo que o
> envio não garante inclusão no projeto, que a decisão de inclusão é do
> mantenedor e que posso pedir a retirada conforme as regras publicadas.

Declaração falsa descoberta depois aciona a retirada imediata (§11.2) e o
autor não volta a enviar.

## 7. Checklist técnico e de qualidade

A triagem automática roda o que é mecânico; a revisão humana ouve e olha o
resto. O remetente pode (e deve) rodar a mesma lista antes de enviar.

### 7.1 Automático (reprova sem revisão humana se falhar)

- [ ] Zip íntegro, sem senha, sem executável/script/link simbólico/caminho
      absoluto, dentro do tamanho máximo, hash do zip conferido.
- [ ] `envio.json` válido, campos obrigatórios presentes, declaração aceita.
- [ ] Via pack: `validar_pack.py` OK (schema, slots, cobertura de velocity
      1–127, takes/stems íntegros, `manifest.sha256` confere).
- [ ] Via SFZ: plano de conversão gerado sem erro; regiões não mapeadas e
      opcodes ignorados listados para a revisão (não é reprovação automática,
      é insumo da revisão).
- [ ] Todo arquivo de áudio decodifica; SR/bit depth declarados batem;
      nenhum arquivo vazio, truncado ou duplicado byte a byte sem explicação
      (round-robin com o mesmo take repetido é detectável por hash).
- [ ] Nenhum sample com clipping digital (pico em 0 dBFS sustentado) —
      **[decidir teto: sugestão pico ≤ −0,3 dBFS por stem]**.
- [ ] Preview e fotos presentes, dimensões mínimas, formatos aceitos,
      EXIF de localização removido.
- [ ] `LICENSE.txt` presente e compatível com o SPDX declarado.

### 7.2 Humano — som (ouvir o kit inteiro, não só a demo)

- [ ] Ataque limpo: sem clique, sem silêncio inicial longo, sem corte no
      decay (cauda natural ou fade declarado).
- [ ] Camadas de velocity progressivas e coerentes (sem salto de timbre/
      volume entre camadas vizinhas; camada fraca não é a forte abaixada).
- [ ] Round-robins são takes diferentes de verdade e do mesmo nível.
- [ ] Stems do mesmo take alinhados em fase (close/overhead/room somando sem
      cancelamento estranho); polaridade de snare bottom conferida.
- [ ] Níveis relativos entre peças plausíveis; ganho de calibração
      (`gain_db`) calculado na integração, sem normalização destrutiva.
- [ ] Choke, pedal de hat e abertura (CC4) respondem como o esperado.
- [ ] Ruído de fundo, hum, bleed excessivo ou artefato de processamento
      dentro do aceitável para o caráter declarado do kit (kit "garage/
      shitty" pode ser sujo de propósito — declarado, não acidental).
- [ ] Demo confere com os samples; kit toca bem num groove MIDI de fábrica e
      num preset neutro do mixer.

### 7.3 Humano — visual e metadados

- [ ] Preview/fotos são da peça gravada, acabamento e tamanhos batem com o
      declarado; sprite (V3) recorte limpo, perspectiva e luz compatíveis
      com a cena, sem logo/texto.
- [ ] Nome/descrição sem marca de terceiro como título, sem promessa
      enganosa ("idêntico ao kit de fulano"), sem conteúdo ofensivo.
- [ ] Atribuição e licença conferidas na fonte quando houver
      `url_fonte`/componentes de terceiros.

### 7.4 Critério editorial (humano, subjetivo, assumido)

Mesmo passando em tudo, o kit pode não entrar: duplicar um kit de fábrica
sem acrescentar caráter, qualidade abaixo do conjunto, tamanho de download
desproporcional ao ganho, ou simplesmente fila/prioridade do projeto. Isso é
dito ao remetente como categoria de recusa (§9), sem fingir defeito técnico
que não existe.

## 8. Revisão humana antes de entrar

Nenhum kit entra por automação. Etapas, nesta ordem:

1. **Triagem automática** (§7.1) em quarentena (§10). Falhou → devolvido com
   a lista de erros; o remetente corrige e reenvia como nova versão do envio.
2. **Revisão de direitos:** licença, declaração, componentes de terceiros,
   procedência plausível (foto × áudio × descrição). Dúvida de direito =
   pausa e pergunta ao autor; sem resposta satisfatória, recusa.
3. **Revisão sonora e visual** (§7.2/7.3) por quem mantém o projeto (hoje:
   Gabriel e a equipe de agentes sob julgamento dele — agente pode medir,
   converter e relatar; **quem aprova inclusão e estética é Gabriel**).
4. **Integração:** conversão para o pack final (FLAC, mapeamento, calibração
   de ganho, acabamento/sprites, `LICENSE.txt`/`NOTICE.txt`/
   `manifest.sha256`), teste no plugin (browser, mixer, troca de peça,
   presets, multi-out) e screenshot real do kit na cena.
5. **Aprovação final de Gabriel** sobre o screenshot e a audição do pack
   integrado — mesmo portão dos kits de fábrica. Só então o kit é agendado
   para uma release; aprovado ≠ publicado na hora.

O remetente recebe o relatório de cada etapa que o reprovar/devolver, com
itens acionáveis. Correção pedida não é promessa de aceite depois de
corrigir — é nova rodada de revisão.

## 9. Estados do fluxo

| Estado | Significado | Quem age |
|---|---|---|
| `recebido` | Zip chegou, hash registrado, aguardando triagem | sistema |
| `triagem-automatica` | Rodando §7.1 em quarentena | sistema |
| `devolvido-tecnico` | Falhou na triagem; lista de erros enviada | remetente corrige e reenvia |
| `em-revisao-direitos` | Licença/procedência em conferência | projeto (pode perguntar ao autor) |
| `em-revisao` | Audição/visual (§7.2/7.3) | projeto |
| `correcoes-pedidas` | Passou no essencial, ajustes listados | remetente |
| `em-integracao` | Convertendo/calibrando/renderizando | projeto |
| `aprovado` | Gabriel aprovou; aguardando release | projeto |
| `publicado` | Na release X, com id/versão/hash (§12) | — |
| `recusado` | Não entra; categoria do motivo informada | fim (reenvio só com mudança substancial) |
| `retirado` | Saiu do catálogo (§11) | projeto |
| `expirado` | Sem resposta do autor a pergunta/correção por **[decidir: sugestão 60 dias]** | fim, pode reenviar do zero |

Categorias de recusa informadas ao remetente: `tecnico`, `direitos`,
`qualidade-sonora`, `qualidade-visual`, `editorial` (duplicado/fora do
escopo/fila), `seguranca`. Sem prazo prometido em nenhum estado; a página de
envio diz o tempo típico observado, como informação, não compromisso.

**Canal de envio [decidir]:** formulário + upload no site do projeto
(preferido: valida campos, registra declaração e hash) ou, no começo,
e-mail/issue com link para o zip. Nunca anexo em rede social/DM como canal
oficial (sem registro de declaração nem de hash). O desenho acima não depende
do canal.

## 10. Segurança

- **Nada executável:** extensões e conteúdo de executável/script/macro
  (`.exe .dll .so .dylib .bat .sh .ps1 .js .py .vst3 .component`, instalador,
  atalho) reprovam na triagem. Áudio/imagem/JSON/texto apenas; SFZ é texto
  lido, nunca executado.
- **Zip hostil:** proteção contra zip bomb (limite de descompactado e de
  razão de compressão), path traversal (`../`, caminho absoluto), link
  simbólico/hardlink, arquivo com nome reservado do Windows, e duplicidade
  de nomes que colidem em filesystem case-insensitive.
- **SFZ hostil:** `#include` e `sample=` só resolvem **dentro** da pasta do
  envio; caminho para fora é bloqueado e reportado (mesma regra da produção
  do importador). URL em SFZ/metadado nunca é buscada automaticamente.
- **Decodificação em quarentena:** áudio e imagem são decodificados em
  ambiente isolado, com limite de tempo/memória, antes de qualquer revisão
  humana abrir o material; metadados (EXIF, comentários em FLAC) são lidos
  como texto e limpos do pack final quando contêm dado pessoal.
- **Antivírus/hash:** todo zip passa por varredura e tem SHA-256 registrado
  no recebimento; o pack publicado tem `manifest.sha256` próprio (§12).
- **Privacidade:** contato do autor fica fora do pack e da página pública;
  dado pessoal em metadado de arquivo é removido antes de publicar.

## 11. Retirada e correção

### 11.1 A pedido do autor

O autor pode pedir a retirada a qualquer tempo, sem justificativa. Efeito:
o kit sai do catálogo e das releases futuras a partir da próxima release
viável **[decidir prazo-alvo: sugestão até 30 dias]**; cópias já baixadas por
usuários não são recolhidas (impossível e, sob CC, a licença das cópias já
distribuídas não é revogável) — isso é dito na página de envio, antes do
envio, para ninguém se surpreender. Presets de usuários que usam o kit
passam a abrir com aviso "kit ausente" e fallback para o Studio Kit, como já
desenhado para kit importado ausente (preset guarda id + hash).

### 11.2 Por direito de terceiro / declaração falsa

Denúncia fundamentada de violação (sample/foto de terceiro sem licença)
→ kit **suspenso do catálogo imediatamente** enquanto se apura, sem esperar
release; confirmada a violação, retirada definitiva, registro no NOTICE/
changelog e autor impedido de novos envios. Denúncia infundada → kit volta,
com registro do ocorrido.

### 11.3 Correção de defeito

Defeito sonoro/visual/metadado em kit publicado corrige-se com **nova versão
do pack** (§12), nunca substituindo arquivo em silêncio: changelog público,
hash novo, e a versão antiga sai do catálogo. Correção de atribuição
(nome/licença errados) é prioritária e entra também em errata no NOTICE da
release seguinte. Quem baixou a versão antiga é avisado pelo mecanismo de
update do plugin (Check for updates), sem download forçado.

## 12. Versionamento e hash

- **ID final é do projeto:** `comunidade-<autor>-<kit>` (ex.:
  `comunidade-ze-garagem-do-ze`), estável para sempre, mesmo se o nome de
  exibição mudar. Peça avulsa: `comunidade-<autor>-<peca>`. Isso evita
  colisão com kit de fábrica e entre autores homônimos.
- **Versão do pack:** semver próprio do kit (`1.0.0`, `1.0.1` correção,
  `1.1.0` peça/articulação nova, `2.0.0` regravação que muda o caráter).
  Versão publicada é **imutável**: qualquer byte diferente = versão nova.
- **`manifest.sha256`** dentro do pack lista cada arquivo; o hash do pack
  (SHA-256 do manifesto) identifica a versão exata. Preset guarda
  `id + versão + hash`; update do kit não quebra preset antigo — se a nova
  versão mudar mapeamento/ganho de forma audível, o plugin avisa antes de
  substituir.
- **Changelog por kit** na página do kit e no pack (`CHANGELOG.txt`):
  versão, data, o que mudou, quem aprovou.
- Reenvio durante a revisão incrementa `versao_do_envio` e traz `changelog`;
  envio sem changelog após devolução volta para `devolvido-tecnico`.

## 13. O que o autor recebe (e o que não recebe)

Recebe: crédito permanente (§6.2), página do kit com autor/licença/link
opcional, relatório de revisão quando devolvido/recusado, aviso de
publicação/retirada/correção do próprio kit. Não recebe (salvo acordo
escrito à parte, fora deste fluxo): pagamento, participação em receita,
exclusividade, garantia de permanência, suporte técnico ao kit dele por
parte do projeto, nem direito de exigir mudanças no motor. Se um dia houver
pack pago da comunidade, é outro desenho e outro contrato — não nasce deste
fluxo por implicação.

## 14. Decisões para Gabriel antes de abrir o canal

1. Canal: formulário+upload no site já, ou e-mail/issue com link no começo?
2. Tamanho máximo do zip (sugestão §2: 2 GB) e onde os envios ficam
   hospedados durante a revisão.
3. Publicar o `validar_pack.py` para pré-validação do remetente?
4. Licenças caso a caso: CC BY-SA entra? Política de som gerado por IA (§6.3)?
5. Nível visual mínimo para entrar: V1 basta, ou kit de bateria exige V2?
   Acabamento avulso (§1) entra na v1 do canal?
6. SR padrão do pack da comunidade: 48 kHz fixo ou aceitar 44,1 kHz?
7. Prazos-alvo (sem promessa pública): expiração por silêncio do autor
   (sugestão 60 dias) e retirada a pedido (sugestão até 30 dias).
8. Seção no browser: "Comunidade" separada dos kits de fábrica (recomendado)
   e selo visual de nível V1/V2/V3 + licença na página do kit.
