# OpenDrums — inventário de samples (Frente 1)
28/12/2026 · Inventário dos 11 kits de bateria aprovados + bibliotecas de caixa (Frankensnare) e chimbal (The Hat With The Phat) + percussão híbrida (VCSL, FreePats, Gogodze Phu Vol I, Sommerhack 2016 e síntese própria nas lacunas), conforme `LISTA-KITS-BATERIA.md`, `LISTA-PERCUSSAO.md` e `PERCUSSAO-HIBRIDA.md` (listas aprovadas por Gabriel em 28/12/2026). Nada publicado, nenhum push, nenhum julgamento estético feito aqui — escolhas de ouvido estão marcadas **PROPOSTA para Gabriel julgar**.

## Método e honestidade (fato × inferência)
- **Fato de fonte oficial**: página do autor (Karoryfer, DrumGizmo wiki, Versilian Studios, FreePats), README/LICENSE do repositório oficial já usado nas demos, ou os `MANIFEST.md` das demos de 28/12/2026 (`demos/kits/`, `demos/candidatos/`, `demos/salas/`), que registraram licença conferida na fonte e peças efetivamente ouvidas/aprovadas.
- **Inferência / terceiro**: marcado como tal. Contagens de velocity/round-robin que a fonte oficial não publica **não foram inventadas**: ficam "não informado na fonte — contar no SFZ/XML na conversão" (leitura de texto do mapeamento, sem executar código baixado).
- Tamanhos de peça: só os que a fonte informa; o resto é **"não informado na fonte"** — o tamanho na tela nesses casos usa a configuração visual proposta nas listas, a confirmar na conversão, nunca apresentado como medida real.
- Nenhum sample ou código do clone antigo (`~/workspace/github-audit-2026-12-22/OpenDrums`) foi usado ou lido para este inventário. Fontes são só as oficiais já usadas nas demos.
- Licenças reconfirmadas em 28/12/2026 nas páginas oficiais (ver §13 para divergências encontradas). **Reconfirmar de novo no download final** e guardar cópia do LICENSE/README de cada pacote junto ao NOTICE.
- Tamanhos de pacote: quando há duas cifras (download FLAC/SFZ × extraído WAV, zip DrumGizmo × conversão SFZ), as duas são dadas e rotuladas. Cifras de terceiros estão marcadas.

## Formato-alvo do motor novo (plano de conversão comum)
Cada peça vira uma entrada `peça → articulações → camadas de velocity → round-robins → microfones`, com os microfones agrupados nos buses do mixer: **Close** (por peça), **Overhead** (par estéreo), **Room/Ambiência** (par estéreo ou mono) e, quando a fonte tem, **extras nomeados** (snare bottom, kick front/sub, mid, vintage/lo-fi, front/side do Gogodze). Regras:
1. Preservar todos os microfones originais como canais separados por peça (multi-mic por peça); bleed original mantido onde a fonte o gravou (DrumGizmo/Naked/Virtuosity), com controle de bleed por peça quando o formato de origem o suporta.
2. Velocity: manter as camadas gravadas; onde a fonte usa velocity contínua/"wave" (Virtuosity) ou grupos fixos (ShittyKit), mapear para faixas sem reamostrar o áudio. Crossfade de velocity é decisão de motor, não de conversão.
3. Round-robin: manter a ordem/alternância da fonte; onde só há 1 RR (Naked), registrar — humanização por ganho/timbre leve é proposta de motor, não sample novo.
4. Áudio: converter para FLAC 48 kHz (preservando bit depth de origem; Sommerhack é float 32-bit — converter com headroom e registrar), trim só de silêncio inicial com ponto de ataque preservado, sem EQ/compressão/normalização por peça na conversão (níveis relativos originais são parte do kit; balanceamento vai nos presets).
5. Choke/mute groups (chimbal aberto×fechado, crash choke, stir/flutter) reproduzidos como grupos de corte no motor.
6. Cada arquivo convertido carrega metadado de origem (kit, peça, articulação, mic, licença) para gerar o NOTICE automaticamente e auditar atribuição peça a peça — essencial nos kits montados com peça emprestada (Vintage, §10) e no Worship (preset de curadoria, sem sample novo).
7. Contagem final de camadas/RR por articulação sai da leitura dos SFZ/XML na conversão e volta para este inventário como tabela medida — até lá, vale o que está marcado "não informado".

---

## 1. Studio Kit — DRSKit (DrumGizmo)
- **Fonte oficial**: repositório SFZ `github.com/sfzinstruments/DrumGizmo.DRSKit` (usado nas demos); página do kit na wiki do DrumGizmo (`kits:drskit`). Kit artesanal de Jes Eiler (DRSDrums), emprestado à equipe DrumGizmo; mic setup de Deva & Lars Muldjord.
- **Peças (fato, wiki)**: 1 bumbo, 1 tom suspenso, 2 surdos, 1 caixa, chimbal Paiste Formula 602 Medium, 2 crashes (esq. Paiste Giant Beat; dir. Paiste Formula 602), 1 ride (Paiste Formula 602 thin crash usado como ride).
- **Articulações (fato parcial)**: a demo aprovada usou `Kdrum_without_contact`, caixa, chimbal fechado/aberto, Tom1, Tom3, `Crash_left_shank`, `Ride_tip` (manifest). O kit completo tem variantes com/sem contato do bumbo, caixa em mais de uma articulação + rim click, chimbal em 5 sons (fechado, pedal, aberto, fechado ponta, meio-aberto), crashes e ride com ponta/cúpula/shank — **esta lista detalhada vem de terceiro (subset comercial) e deve ser confirmada no SFZ na conversão**.
- **Velocity / round-robin**: não informado na fonte oficial; formato DrumGizmo é multi-hit ordenado por velocity com alternância. Terceiro relata 4–8 camadas e até 4 RR por peça (inferência — medir na conversão).
- **Microfones (fato, wiki) — 13 canais**: close caixa topo/fundo (SM57), Tom1/2/3 (SM57), bumbo trás AKG D112 + frente SM57, ride e chimbal Beyerdynamic MCE 86 II, overheads Røde NT5 (esq. crash/chimbal, dir. crash/ride), ambiência t.bone RB500 L/R. → Close/Overhead/Room completos, com kick front e snare bottom como extras.
- **Tamanhos reais**: **não informado na fonte** (nenhuma medida de casco/prato na wiki). Visual proposto na lista (vermelho laqueado, caixa cromada) não é medida.
- **Licença/atribuição**: CC-BY 4.0 (LICENSE do repo, conferido na demo; wiki: arquivos-fonte sob CC-BY 4.0 e atribuição exigida em qualquer contexto com outros créditos). Linha proposta para o NOTICE: *"Studio Kit samples: DRSKit by the DrumGizmo team (Lars Muldjord, Bent Bisballe Nyeng), kit lent by Jes Eiler of DRSDrums, licensed CC BY 4.0; SFZ port by kinwie. Converted/trimmed for OpenDrums."* (nomes do SFZ port conforme manifest; confirmar grafia no LICENSE final).
- **Tamanho do pacote**: zip DrumGizmo ≈2.673,5 MiB (terceiro, HEAD do arquivo); conversão SFZ ≈754 MB (terceiro). Demo usou download seletivo ~13 MB.
- **Conversão**: mapear os 13 canais para Close (por peça) + Overhead L/R + Room L/R; kick back/front e snare top/bottom como sub-canais do Close com fader próprio; preservar bleed; contar camadas/RR do SFZ e registrar.

## 2. Arena Kit — MuldjordKit (DrumGizmo)
- **Fonte oficial**: `github.com/sfzinstruments/DrumGizmo.MuldjordKit`; wiki `kits:muldjordkit`. Tama Superstar de Lars Muldjord, gravado em 2010.
- **Peças (fato, wiki)**: 2 bumbos, 3 tons suspensos, 1 surdo, 1 caixa, 1 chimbal, 2 crashes, 2 rides, 1 china.
- **Articulações (fato parcial)**: demo usou `KdrumR`, caixa, chimbal fechado/aberto, Tom1, Tom4 (surdo), `CrashL`, `RideR`. Caixa tem 2 articulações (normal/rest) e rides têm cúpula, segundo terceiro — confirmar no SFZ. Bugs conhecidos declarados na wiki: sample `3-RideL` com golpe duplo e `1-HihatOpen` vazio, ambos em camadas baixas — **excluir/substituir na conversão e registrar**.
- **Velocity / RR**: não informado na fonte oficial (multi-hit DrumGizmo). Medir na conversão.
- **Microfones (fato, wiki) — 16 canais**: close caixa topo/fundo SM57, tons AKG C516 ML, bumbos AKG D112 dentro do casco (+ trigger DDrum), rides e chimbal SM57, overheads Røde NT5, ambiência t.bone RB500 L/R, canal de trigger. Fase: inverter o snare bottom (aviso da wiki) — aplicar na conversão e registrar como modificação. Canal de trigger **não entra** como áudio (é sinal de trigger, não microfone).
- **Tamanhos reais**: **não informado na fonte**.
- **Licença/atribuição**: CC-BY 4.0. Exigência específica da wiki (desde jan/2021): em composições, crédito nos créditos do álbum como **"Drum samples provided by DrumGizmo.org"**; onde não houver créditos de álbum, pode omitir. Para o plugin, linha proposta: *"Arena Kit samples: MuldjordKit by Lars Muldjord / the DrumGizmo team, licensed CC BY 4.0; SFZ port by kinwie. Drum samples provided by DrumGizmo.org."*
- **Tamanho**: zip ≈2.419,1 MiB (terceiro); SFZ ≈347,3 MB (terceiro). Demo: ~12 MB seletivo.
- **Conversão**: 2 bumbos como peças alternáveis L/R (pedal duplo real); rides L/R idem; Close/Overhead/Room; descartar trigger; corrigir fase do snare bottom; excluir os 2 samples com bug.

## 3. Rusty Kit — Big Rusty Drums (Karoryfer)
- **Fonte oficial**: página Karoryfer "Free: Big Rusty Drums" + repo `github.com/sfzinstruments/karoryfer.big-rusty-drums`. Cascos de Zygmunt Szpaderski (oficina de um homem só, Polônia) + surdo RMIF estoniano.
- **Peças e tamanhos (fato, página oficial)**: bumbo 24"×18"; caixa de madeira 14"×8"; tons 22"×16" (bumbo RMIF deitado), 18"×16", 15"×15", 14"×14"; chimbal Sabian HHX Evolution 14"; ride Sabian Big & Ugly King 22"; crash Sabian AAX V-Crash 17"; china Sabian HHX Evolution 18"; sizzle ride 19" e sizzle crash 17" (origem desconhecida); stack de 3 pratos (ride Trowa 21" + crash Trowa 16" + metade de chimbal Polmuz 14").
- **Articulações (fato, página oficial)**: baquetas, vassourinhas e maços. Bumbo abafado/aberto + ruídos de pedal e clicks de aro/casco; caixa centro/borda/rimshot/sidestick/rim e shell click, com tom de concerto RMIF 13" por cima, com tamborine por cima, brushes centro/dig/stir/flutter/release, maço centro; tons centro/clicks, brushes (18" com dig/stir/flutter), maço; chimbal ponta em 6 aberturas, shank em 4, brushes em 6, foot chik/splash/ruídos; pratos bow/bell/edge conforme peça + choke.
- **Velocity / RR**: não informado na página oficial. Terceiro (versão MPC) relata até 8 camadas e até 4 RR por articulação (inferência — medir no SFZ).
- **Microfones**: close + overhead (manifest da demo; sem room separado). → Close/Overhead; Room do plugin vem só do reverb de sala.
- **Licença/atribuição**: CC0 1.0 (LICENSE do repo). Sem atribuição obrigatória; crédito de cortesia proposto: *"Rusty Kit samples: Big Rusty Drums by Karoryfer Samples (CC0)."*
- **Tamanho**: >4.400 samples, 2,3 GB (página oficial, extraído); pacote FLAC do repo ≈590,9 MB (terceiro). Demo: ~7 MB seletivo.
- **Conversão**: maior kit em articulações — expor baqueta/vassourinha/maço como conjuntos de articulação por peça (não como kits separados); stir/flutter como articulações com duração ajustável (loops da fonte); stack e sizzles como pratos extras trocáveis; tamanhos reais acima vão para a tela.

## 4. Unruly Kit — Unruly Drums (Karoryfer)
- **Fonte oficial**: página Karoryfer "Free: Unruly Drums" + repo `github.com/sfzinstruments/karoryfer.unruly-drums`. Conceito: todo tambor é caixa.
- **Peças e tamanhos (fato)**: bumbo de marcha 20" com duas esteiras de microcaixa; caixas 22" (construída para a amostragem), 14" e 13" (convertida de tom); chimbal 14"; crash 16"; ride 20"; woodblock (grave/agudo); ruídos incidentais (sentar, girar no banco). **Não há tons** — na demo aprovada, tom/surdo foram as articulações "tom" (esteira desligada) das caixas de 14" e 22", como o próprio kit mapeia (manifest).
- **Articulações (fato)**: baquetas e vassourinhas; cada tambor com esteira ligada, esteira própria desligada (outras ligadas) e todas desligadas; caixa sidestick/centro/borda/rimshot (14"/13")/rim click ponta e shank, brushes centro/dig/stir/flutter (+rimshot de brush nas 14"/13"); chimbal ponta/shank/brush em 6 aberturas + chik/splash/ruídos; crash edge/bow, ride bow/bell/edge, choke.
- **Velocity / RR**: não informado na página oficial; terceiro relata 4–7 camadas e até 4 RR (inferência — medir).
- **Microfones**: close + overhead (manifest). Sem room separado.
- **Licença/atribuição**: CC0 1.0 (LICENSE do repo). Cortesia: *"Unruly Kit samples: Unruly Drums by Karoryfer Samples (CC0)."*
- **Tamanho**: >5.600 samples, 2 GB (página oficial); pacote do repo ≈645 MB (terceiro). Demo: ~7 MB seletivo.
- **Conversão**: mapear caixa 13"→tom agudo, 14"→caixa principal (e tom médio na articulação tom), 22"→surdo, preservando também a identidade "caixa" de cada uma na biblioteca de peças; estados de esteira como articulações; woodblock vai também para a biblioteca de percussão (não duplica sample).

## 5. Jazz Kit — Virtuosity Drums (Versilian Studios + Karoryfer)
- **Fonte oficial**: página Versilian Studios + repo `github.com/sfzinstruments/virtuosity_drums`. Kit da casa da Virtuosity Musical Instruments (Boston), tocado por Austin McMahon, só baquetas.
- **Peças (fato parcial)**: bumbo, caixa, chimbal, tom agudo, surdo, crash, ride (demo) + articulações estendidas e percussão latina/traps do VSCO 2 no programa Full (caixa parcialmente/totalmente abafada, semi-abertos de chimbal, buzz, roll, flam; percussão GM). Lista completa de articulações só no manual/keymap do pacote — **extrair do keymap na conversão**.
- **Velocity / RR (fato, página oficial)**: bumbo/caixa/tons gravados em "wave" contínua — até **36 camadas dinâmicas, sem round-robin**; pratos com menos camadas discretas e **4 round-robins**. 1.000 performances, 4.900 arquivos.
- **Microfones (fato) — 6 posições mixáveis**: Kick (Hummingbird), Snare (Shure 545SD), Overhead (Blue Hummingbirds), Mid (ribbon estéreo Samar VL-373A), Room (par sE RN17 NOS), Vintage/lo-fi (Shure Hercules anos 50). Percussão nem sempre tem todas as posições (manual). → Close (kick/snare), Overhead, Room, extras Mid e Vintage com fader próprio.
- **Tamanhos reais**: **não informado na fonte** (página não dá medidas do kit da casa).
- **Licença/atribuição**: CC0 1.0 (LICENSE do repo; página KVR/Versilian). Cortesia: *"Jazz Kit samples: Virtuosity Drums by Versilian Studios LLC and Karoryfer Lecolds, performed by Austin McMahon (CC0)."*
- **Tamanho**: 1,1 GB em disco (+1,1 GB instalador), página oficial; repo ≈1.170,3 MB (terceiro). Demo: ~28 MB seletivo.
- **Conversão**: preservar as até 36 camadas sem reduzir (é o diferencial do kit); bleed/width da fonte viram controles de motor; percussão embutida **não** substitui a lista de percussão aprovada — pode alimentar peças avulsas só se Gabriel aprovar (fora do escopo atual, registrar como opção).

## 6. Brushes Kit — Swirly Drums (Karoryfer)
- **Fonte oficial**: página Karoryfer "Free: Swirly Drums" + repo `github.com/sfzinstruments/karoryfer.swirly-drums`. Tudo com vassourinhas, nada com baquetas; peças de bateristas punk/metal tocadas suave.
- **Peças e tamanhos (fato)**: bumbo de marcha 20" (hit + ruído de pedal); cajón como bumbo (pedal); caixa (tamanho **não informado na fonte**); chimbal 6 aberturas + foot chik/splash/ruído de retorno (tamanho não informado); crash, ride, splash, china, crash quebrado, splash rachado (tamanhos não informados); tons 16", 13", 12", 10", 8"; percussão com brushes: cowbell, djembe, bongôs grave/agudo, darbouka.
- **Articulações (fato)**: caixa centro/borda/dig/stir longo e curto/flutter longo e curto/release do dig; demais peças "hits" (detalhe por peça no SFZ). Versões dry e wet/wetter (ambiência) — demo aprovada usou dry.
- **Velocity / RR**: não informado na página oficial; terceiro relata até 8 camadas e até 4 RR (inferência — medir). >4.700 samples (oficial).
- **Microfones**: close + ambiência (versões dry/wet; manifest: snare top+bottom, bumbo beater+reso). → Close/Overhead-equivalente a partir do dry; wet como Room opcional por peça, sem somar os dois por padrão (evitar duplicar ambiência com o reverb de sala).
- **Licença/atribuição**: CC0 1.0 (arquivo license do repo). Cortesia: *"Brushes Kit samples: Swirly Drums by Karoryfer Samples (CC0)."*
- **Tamanho**: pacote do repo ≈828,4 MB (terceiro). Demo: ~7 MB seletivo.
- **Conversão**: stir/flutter com duração ajustável; djembe/bongôs/darbouka/cowbell/cajón alimentam a percussão (§12) sem duplicar arquivos; pratos quebrados/rachados como pratos de efeito trocáveis.

## 7. Metal Kit — CrocellKit (DrumGizmo)
- **Fonte oficial**: wiki `kits:crocellkit`, zip `CrocellKit1_1.zip` (demo leu por HTTP range, sem baixar os 5,6 GB). Kit da banda dinamarquesa Crocell, gravado no JBOSound (Jacob Olsen) durante o álbum Relics (2018).
- **Peças (fato, wiki)**: 1 bumbo (pedal duplo), 2 tons suspensos, 2 surdos, 1 caixa, 1 chimbal, 3 crashes, 1 ride, 2 chinas, 2 splashes.
- **Articulações (fato parcial)**: demo usou `KDrumR`, caixa, chimbal fechado/aberto, Tom1, FTom2, `CrashL`, `RideR` (close+overhead+ambiência; vazamento/trigger fora). Lista completa de articulações não publicada na wiki — extrair do XML na conversão.
- **Velocity / RR**: não informado na fonte (multi-hit DrumGizmo). Medir.
- **Microfones (fato, wiki) — 15 canais**: caixa topo Beta 56A/fundo Oktava MK-012, tons Audix D2, surdos Audix D4, bumbo dentro Beta 91A + atrás Sennheiser E602-II, chimbal e ride Oktava, overheads Oktava L/R + **OH center**, ambiência Studio Projects C1 L/R. → Close/Overhead (com centro como extra)/Room.
- **Tamanhos reais**: **não informado na fonte**.
- **Licença/atribuição**: CC-BY 4.0 (wiki; a seção License da página não renderizou no crawl de 28/12, mas o manifest da demo registrou a licença conferida na wiki — **reconfirmar visualmente no download**). Linha proposta: *"Metal Kit samples: CrocellKit by the DrumGizmo team — kit of Andreas (Crocell), microphone setup by Jacob Olsen (JBOSound), sampled and prepared by Lars Muldjord, licensed CC BY 4.0. Drum samples provided by DrumGizmo.org."*
- **Tamanho**: 5,5 GB (wiki; zip ≈5.384,9 MiB por terceiro) — maior pacote do inventário. Demo: ~285 MB por range.
- **Conversão**: é o kit que mais pesa no instalador — avaliar na conversão quantas camadas/RR reais há por peça antes de decidir redução (redução é decisão de Gabriel com números, não automática); splashes/chinas como pratos extras; OH center preservado.

## 8. Extreme Kit — Aasimonster2 (DrumGizmo)
- **Fonte oficial**: wiki `kits:the_aasimonster`, zip `aasimonster2_1.zip`. Kit de death metal da banda dinamarquesa DIE (álbum Rise of the Rotten), convertido ao formato 2.0 por Chaot4. **Ressalva**: a página da wiki falhou ao abrir em 28/12/2026 (erro de rede do fetch; não repetido) — dados abaixo vêm do manifest da demo + espelhos da wiki em terceiros, e a página oficial deve ser reconferida no download.
- **Peças (fato via espelho da wiki)**: 2 bumbos, 3 tons suspensos, 1 surdo, 2 crashes 16", china 18", 2 chinas pequenas Stagg 8" e 10", 1 Zilbel, 1 ride. A lista espelhada **omite caixa e chimbal**, que existem (há mics dedicados e a demo usou `snare_on_center`, `hihat_closed2/open`, `tom_1`, `tom_4`, `crash1`, `ride`, `kick_r`) — lista oficial incompleta, registrar.
- **Articulações**: caixa centro (esteira ligada) e variantes on/off inferidas do nome; resto não publicado — extrair do XML.
- **Velocity / RR**: não informado na fonte. Medir. Nota da página (via terceiro): ambiência/bumbo com possíveis golpes duplos de timing — auditar na conversão.
- **Microfones — 14 mics + triggers (16 canais)**: overheads Røde NT5, caixa topo/fundo SM57 + trigger DDrum, módulo Alesis DM5 (sample "Speed Metal" disparado por trigger), bumbos AKG D112, chimbal e ride condensadores cardioides, tons AKG C518M, ambiência L/R. **DM5 e trigger não são microfones**: DM5 é sample de terceiro disparado — **excluir da conversão** (licença dele não é a do kit); trigger idem.
- **Tamanhos reais**: crashes 16", china 18", chinas 8"/10" (fato); cascos, caixa, chimbal, ride e Zilbel **não informado na fonte**.
- **Licença/atribuição**: CC-BY 4.0 (wiki, via manifest/terceiro — reconfirmar). Linha proposta: *"Extreme Kit samples: The Aasimonster by the DrumGizmo team (kit of DIE / Execution Room), licensed CC BY 4.0. Drum samples provided by DrumGizmo.org."*
- **Tamanho**: zip ≈2.304,4 MiB (terceiro; manifest fala 2,4 GB). Demo: ~114 MB por range.
- **Conversão**: excluir canais DM5/trigger; 2 bumbos alternáveis; chinas pequenas e Zilbel como pratos de efeito; auditar golpes duplos.

## 9. Naked Kit — Naked Drums (Wilkinson Audio)
- **Fonte oficial**: repo `github.com/sfzinstruments/WilkinsonAudio.NakedDrums` (SFZ/FLAC por kinwie). Cascos Yamaha Recording Custom Cherry + caixas Ayotte e Pearl, pratos Sabian HH/AA/AAX e Zildjian A, prés Neve/API, conversores Apogee.
- **Peças e tamanhos (fato, README)**: bumbo 22"; tons 10", 12", 13", 14", 16"; caixa Ayotte 14"×5" silver sparkle; caixa Pearl 13"×6,5" Joey Jordison; 2 splashes, 2 crashes (bow e bell), 2 chinas, ride (bow e bell), chimbal. Tamanhos dos pratos **não informado na fonte**.
- **Articulações (fato parcial)**: demo usou bumbo centro, caixa Ayotte centro, chimbal fechado/aberto, Tom1, Tom5, Crash1 edge, ride bow. Ghost notes e meio-aberto existem (terceiro) — confirmar no SFZ.
- **Velocity / RR (fato, README)**: **10 round-robins, até 5 camadas de velocity** — mas a demo registrou RR único nas peças usadas (manifest: "round-robin único, chimbal da levada repete o mesmo sample"). **Divergência a resolver na conversão**: ou o SFZ seletivo da demo tinha 1 RR, ou o "10 RR" conta outra coisa. Não prometer 10 RR na tela/manual até medir.
- **Microfones (fato) — 16 slots**: Kick In, Kick Sub, Snare Tops (2 mics), Snare Bottom, Tom1–5, Hats, Ride, Overheads, Close Room, Far Rooms, Mid-Side, China Wide OH. Camadas: Direct, OH, Close Room, Far Rooms, Mid-Side, Wide OH. Crash sem mic direto (só OH+Close Room, manifest). → Close/Overhead/Room + extras Sub, Far, Mid-Side (decodificar M/S na conversão ou expor como par com controle de largura — registrar a escolha), China Wide OH.
- **Licença/atribuição**: CC-BY 4.0 (LICENSE e README; atribuição a Wilkinson Audio, SFZ por kinwie — manifest). Linha proposta: *"Naked Kit samples: Naked Drums by Wilkinson Audio, licensed CC BY 4.0; SFZ version by kinwie."*
- **Tamanho**: repo ≈1,25 GB (terceiro); pacote original WAV 1,85 GB download / 2,7 GB extraído, 3.840 samples (terceiro). Demo: 52 FLACs, 14,7 MB.
- **Conversão**: preservar as 6 camadas de mic como buses nomeados (é o kit mais rico em sala); resolver a divergência de RR; duas caixas entram também na biblioteca de caixas trocáveis.

## 10. Vintage Kit — Gogodze Phu Vol II (Karoryfer) + pratos emprestados
- **Fonte oficial**: página Karoryfer + repo `github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii`. Inspirado no som lo-fi/morto de Kim Jung Mi, "Now" (1973); fidelidade variável por fase/mix/afinação dos 7 microfones.
- **Peças (fato)**: bumbo, caixa (sidestick, centro, borda), 3 tons bem abafados, chimbal 5 aberturas + foot chik. **Sem crash e sem ride na fonte** (confirmado página + manifest). Tamanhos de casco **não informado na fonte**.
- **Velocity / RR**: não informado na página oficial; terceiro relata 3 camadas × 2 RR nas articulações usadas (inferência — medir). 1.701 samples (oficial).
- **Microfones (fato)**: **os mesmos 7 mics em todas as peças**; mix "47" (Glyn Johns, Glyn Johns + mic frontal, até 7 mics) e mix "13" (Shure SM-55 frontal + overhead + mic lateral para a parede). Demo usou o mix padrão do Kit.sfz: kick, snare, overhead R, side L, front. → mapear como Close (kick/snare), Overhead, Room-equivalentes Front/Side nomeados; controle de fidelidade/fase da fonte vira parâmetro de preset (offset de fase entre mics), não sample novo.
- **Licença/atribuição**: CC0 1.0 (LICENSE do repo; antes era CC-BY — usar release atual CC0 e guardar o LICENSE). Cortesia: *"Vintage Kit samples: Gogodze Phu Vol II by Karoryfer Samples (CC0)."*
- **Tamanho**: download ≈133 MB, >400 MB extraído (oficial/terceiro). Demo: 80 WAVs, ~30,3 MB.
- **Crash/ride emprestados — PROPOSTA para Gabriel julgar** (só de kit/biblioteca já aprovados, CC0 para não misturar atribuição):
  - **Proposta principal: crash 16" e ride 20" do Unruly Kit** (baqueta, edge/bow no crash; bow/bell/edge no ride; close+overhead). Motivo: tamanhos menores e caráter sujo combinam com o kit morto anos 70; CC0 igual à fonte; já aprovado por Gabriel no Unruly.
  - Alternativa: sizzle crash 17" + sizzle ride 19" do Rusty Kit (mais vintage/anos 70, mas sizzle pode brigar com o som seco; também CC0).
  - Alternativa 2: crash/ride de vassourinha do Brushes Kit (Swirly) para um Vintage mais bossa — muda o caráter, só se Gabriel quiser.
  - Em qualquer escolha: prato emprestado entra com metadado de origem própria, mix lo-fi de preset (corte de agudos/fase) para casar com os 7 mics, e tamanho real do prato na tela (16"/20" na proposta principal). **Nada decidido sem o ouvido de Gabriel** — demo comparativa das 3 opções é o próximo passo sugerido.

## 11. Garage Kit — ShittyKit (DrumGizmo / Sardonicus)
- **Fonte oficial**: wiki `kits:shittykit`, zip `ShittyKit1_2.zip`. Stagg Gia de quinta mão, sem processamento, só ajuste de tempo entre close e overhead.
- **Peças e tamanhos (fato, wiki)**: bumbo 18", caixa 14"×5", tom 12", surdo 14", kit de pratos "cast-iron" Pont-à-Mousson/Saint-Gobain (crash, ride, chimbal — tamanhos **não informado na fonte**).
- **Articulações (fato parcial)**: demo usou kick, `snare-Dyn-LH`, chimbal fechado alternando HH-CR/HH-CL, aberto HH-OR, Tom-RH, Floor-RH, Crash1 (CR16), ride bow. Formato antigo DrumGizmo com **grupos de velocity fixos** (wiki) — camadas existem, contagem não publicada; medir no XML. Nomes LH/RH sugerem mãos alternadas (inferência do nome — confirmar).
- **Microfones (fato) — 8 canais em WAV multicanal**: close bumbo Beta52A, caixa I5, tons D2×2, overheads MK105 par casado, sala par M/S EM800 + RB500 modificado **não processado**. Demo: pratos só OH+sala, com ganho de balanceamento +16/+17 dB (OH/sala gravados bem mais baixos que os closes) e M/S usado como L/R sem decodificar. → Close/Overhead/Room; **decodificar o M/S na conversão** (ou expor Mid/Side) e registrar; ganho de balanceamento vai no preset, não no arquivo.
- **Licença/atribuição**: CC-BY 4.0 (wiki + `licence.html` no zip; atribuição a **Herr Doktor Sardonicus** — manifest). Linha proposta: *"Garage Kit samples: ShittyKit by Herr Doktor Sardonicus, licensed CC BY 4.0."*
- **⚠️ Pedidos extras do autor (registrar antes de redistribuir)**: o `readmefirst.txt` do zip traz pedidos além do CC-BY, registrados no manifest da demo: **manter os arquivos originais, descrever as modificações e incluir os WAV/XML originais em derivados**. Leitura honesta: CC-BY 4.0 não impõe incluir originais em derivados; são pedidos do autor, não termos da licença — mas foram registrados aqui como compromisso de projeto: (a) descrever modificações no NOTICE (já é exigência do CC-BY), (b) decidir com Gabriel/Severa se o instalador inclui uma pasta com os WAV/XML originais do ShittyKit ou um link para a fonte, atendendo ao pedido sem inflar o pacote, (c) nunca apresentar os pedidos como se fossem a licença. **Nada redistribuir antes dessa decisão.**
- **Tamanho**: zip ≈352,5 MiB (terceiro). Demo: 18 WAVs por range, 44,9 MB.
- **Conversão**: desmembrar WAVs de 8 canais em mics separados; bleed fora por padrão (como na demo); grupos fixos de velocity mapeados sem reamostrar.

## 12. Bibliotecas de troca de peça
### 12.1 Frankensnare (Karoryfer) — caixas
- **Fonte oficial**: página Karoryfer + repo `github.com/sfzinstruments/karoryfer.frankensnare`. >3.500 samples, instrumento SFZ feito para layering.
- **Peças e tamanhos (fato, página oficial)** — 17 itens listados: ash 10"×6" (brushes e sticks), steel 12"×5", maple 14"×5" (brushes e sticks), maple 14"×6,5" (normal e muted), aluminum 14"×8" (centro e rimshot), birch 14"×8", tom birch preparado 18"×16", poplar 20"×6" (brushes, sticks, prepared), sympathy snare com bumbo 20"×20", sympathy snare com bumbo 22"×16", birch 13"×9" (centro, rimshot, com tamborine por cima), mystery wood 14"×5", sapele 16"×7", alder 20"×12", mahogany 22"×5" (brushes, sticks, prepared), bumbo birch preparado 22"×14", ziggurat de 3 tambores (golpes em 2 níveis). Mais claps variados, guitar chiks e tamborine. **Nota de completude (Tito)**: a lista aprovada fala "17 caixas"; a fonte lista 17 itens incluindo tom/bumbo preparados e sympathy snares — na tela, apresentar como 17 peças de caixa/efeito com nome e tamanho reais, sem prometer 17 caixas convencionais.
- **Articulações/velocity/RR**: detalhe por caixa no SFZ (centro/rimshot/sidestick/stir em algumas); contagens não publicadas na página — medir. Terceiro relata top/bottom/overhead em centro de 8 caixas (inferência).
- **Microfones**: top, bottom e overhead (inferência de terceiro — confirmar no SFZ). → Close (top+bottom) + Overhead; sem room próprio, casa com qualquer kit pelo Overhead + reverb de sala.
- **Licença**: CC0 1.0 (release atual do repo; página de amostras gratuitas da Karoryfer: todas CC0). Cortesia: *"Snare library samples: Frankensnare by Karoryfer Samples (CC0)."*
- **Tamanho**: não informado na página oficial (só >3.500 samples) — medir no download.
- **Conversão**: cada caixa é peça trocável em qualquer kit com cor/material/tamanho próprios na tela; sympathy snares e preparados como peças de efeito; claps/tamborine também servem à percussão sem duplicar.

### 12.2 The Hat With The Phat (Karoryfer) — chimbal
- **Fonte oficial**: página Karoryfer + repo `github.com/sfzinstruments/Karoryfer.TheHatWithThePhat`. Chimbal gigante de dois rides de 20" (decisão de Gabriel: entra como peça, não kit; tela no tamanho real de 20").
- **Articulações (fato)**: 6 aberturas (fully open, sizzling, loosely closed, closed, tightly closed, squashed) × bow/edge/bell; pedal chik; pedal splash; clutch drop; ruídos de pedal return e clutch raise. Demo aprovada ouviu 12 articulações isoladas + levada.
- **Velocity / RR (fato)**: bow/edge/bell com 4–5 camadas; chik 4; splash/clutch drop 2; **4 round-robins em tudo**. 356 samples + conjunto duplicado com pitch-shift ("down", oitava abaixo — demo não usou; expor como variação ou descartar na conversão, decisão de tamanho).
- **Microfones**: não detalhado na página oficial (samples estéreo 24-bit/44,1 kHz). → tratar como Close estéreo + Overhead derivado do mesmo par; sem room próprio. Confirmar estrutura no SFZ.
- **Licença — divergência registrada (Severa)**: a página do produto ainda diz "Open source, released under GPL 3 license", mas a página de amostras gratuitas da Karoryfer afirma que **todas** as bibliotecas gratuitas são CC0 (downloads antigos podiam trazer licença menos permissiva) e o LICENSE do repo conferido na demo é **CC0 1.0**. Regra do projeto: usar só a release atual do repo com LICENSE CC0, guardar cópia, e não baixar pacotes antigos GPL. Cortesia: *"Hi-hat library samples: The Hat With The Phat by Karoryfer Samples (CC0)."*
- **Tamanho**: download >600 MB (oficial; repo ≈635,2 MB por terceiro) — grande para uma peça só, por causa das caudas longas dos abertos (13–22 s na demo) e do conjunto pitch-shifted. Demo: 28 WAVs, ~39 MB.
- **Conversão**: choke hierárquico da fonte reproduzido (fechado corta aberto, não o contrário); avaliar cortar cauda inaudível e descartar o conjunto "down" para caber no instalador — números para Gabriel decidir.

## 13. Percussão (36 instrumentos + Gogodze Vol I + Sommerhack)
Base aprovada: real aberto (VCSL/FreePats/Swirly, CC0) + síntese própria nas lacunas brasileiras. Tamanhos da `LISTA-PERCUSSAO.md` são **configuração visual proposta/aproximada**, não medida da fonte, salvo onde indicado. Microfone típico VCSL/FreePats: par estéreo único (sem close/overhead/room separados) → entra como Close estéreo; sala vem do reverb. Velocity/RR VCSL: em geral 1 RR e 2–3 camadas, com exceções na percussão (README oficial) — contagem por instrumento só na conversão.

### 13.1 Fontes
- **VCSL (Versilian Community Sample Library)** — repo `github.com/sgossner/VCSL`, **CC0 1.0** (README: sem royalties, sem crédito, sem termos especiais). Cobre, entre outros: cajón, congas (quinto/conga/tumba), bongôs, darbuka, frame drum, ocean drum, agogô, cabasa, claves, cowbells, güiro, shakers, tambourines, woodblock, bell tree/mark tree, brake drum, finger cymbals, flexatone, ratchet, slapstick, sleigh bells, vibraslap, claps, triângulo. Pacote inteiro é grande (terceiro: 4.282 arquivos, ~5.875 MiB) — **baixar só os instrumentos da lista** (cada um ~20–75 MB em WAV cru, README). Cortesia: *"Percussion samples: VCSL by Versilian Studios LLC (CC0)."*
- **FreePats World Percussion** — página oficial FreePats + repo `github.com/freepats/world-percussion`, **CC0 1.0**. 10 instrumentos: cajón flamenco, bongôs, egg shaker, tambourine, hand clap, claves, castanholas, conga, maracas, darbuka. Gravado por Xavimart, Gonzalo e Roberto com dois Zoom H1 (claves/conga vêm da VCSL). SFZ FLAC 6,6 MiB (8,3 MiB extraído), round-robin e camadas randomizadas (página oficial). Cortesia: *"Percussion samples: FreePats World Percussion by Xavimart, Gonzalo and Roberto (CC0); claves/conga from VCSL."*
- **Gogodze Phu Vol I (Karoryfer)** — página oficial + repo `github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i`, **CC0 1.0** (LICENSE do repo). 5 bobobo ganenses (bass, tenor L/S, treble L/S — tamanhos em polegadas **não informado na fonte**) + cajón gravado na Polônia. 544 WAVs, 90 MB em disco (oficial); download do repo ≈29,8 MB (terceiro). Bobobo: bass 1 articulação, tenor/treble 2 cada, **4 RR × 4 camadas**; cajón: 5 posições normais, 2 laterais, 2 sem esteira, finger rolls, até **5 RR × 4 camadas** (KVR/terceiro — confirmar no SFZ). Cajón com 2 mics (dyn + cnd, manifest). Ressalva da demo: laterais/finger roll muito baixos no original (ganho de preset resolve; readme não nomeia sl1–sl5, não afirmar centro/borda).
- **Sommerhack 2016 (DrumGizmo)** — wiki `kits:sommerhack-kit`, zip ~11,5 MiB, **CC-BY 4.0** com atribuição nos créditos do álbum/produto (manifest/página oficial). Objetos: tronco, cadeira, palma, estalo de dedos, obturador de câmera, vidro com colher, xícara (cup) e caneca de metal (mug) — wiki lista 7, zip traz 8 (manifest). Estéreo 2 canais, sem close/overhead/room. Ressalvas da demo: samples fracos da caneca (1–19) truncados ~3 ms e velocities com clipping em float — **excluir na conversão**; MD5 do zip confere com o publicado. Linha proposta: *"Object percussion samples: Sommerhack 2016 Kit by DrumGizmo.org, licensed CC BY 4.0."*
- **Swirly Drums** (já no §6): djembe, bongôs, darbouka, cowbell, cajón com brushes — CC0, sem duplicar arquivo.
- **Síntese própria** (sem sample, licença nossa): timbales agudo/grave, surdo, pandeiro, tamborim, cuíca, caixa de samba — modelagem modal/FM/grãos/fricção conforme `PERCUSSAO-HIBRIDA.md`; demo de primeira passada já existe para o ouvido de Gabriel.

### 13.2 Os 36 instrumentos × fonte (conferência Tito contra a lista aprovada)
| # | Instrumento | Fonte | Articulações da lista | Observação honesta |
|---|---|---|---|---|
| 1 | Cajón | VCSL/FreePats (+Gogodze I como peça extra) | grave, slap, tap | FreePats tem 3 posições; Gogodze tem mais (laterais, sem esteira, roll) |
| 2–4 | Quinto/Conga/Tumba | VCSL | aberto, abafado, slap (tumba sem slap) | VCSL rotula Hit/Tap em parte (terceiro) — mapear por ouvido na conversão, não assumir slap |
| 5–6 | Bongô macho/hembra | VCSL (+FreePats/Swirly) | aberto, abafado | — |
| 7–8 | Timbale agudo/grave | Síntese | pele, cáscara, aro | Sem fonte CC verificada |
| 9 | Surdo | Síntese | aberto, abafado, aro | Idem |
| 10 | Cowbell | VCSL (+Swirly brush) | boca, corpo | Confirmar 2 articulações no pacote |
| 11 | Agogô | VCSL | sino agudo, grave | — |
| 12 | Pandeiro | Síntese | grave, platinelas, slap | Sem fonte CC verificada |
| 13 | Tamborim | Síntese | aberto, abafado | Idem |
| 14 | Maracas | FreePats | golpe, chacoalho (fw/bw) | — |
| 15 | Claves | VCSL/FreePats | golpe | FreePats claves = VCSL (mesma gravação) |
| 16–17 | Woodblock agudo/grave | VCSL (+Unruly) | golpe | — |
| 18 | Cabasa | VCSL | shake/roll | Confirmar articulações |
| 19–20 | Güiro curto/longo | VCSL | raspado curto/longo | Confirmar se há 2 durações |
| 21 | Shaker | VCSL (+egg shaker FreePats) | golpe | — |
| 22 | Tambourine meia-lua | VCSL/FreePats | golpe/shake | — |
| 23 | Triângulo | VCSL | aberto, abafado | Confirmar abafado |
| 24 | Castanholas | FreePats | golpe | — |
| 25 | Darbuka | VCSL/FreePats (+Swirly) | doum, tek, ka | FreePats: doom/tak/pa |
| 26 | Frame drum/bendir | VCSL | grave, agudo | Confirmar articulações |
| 27 | Ocean drum | VCSL | onda | Duração/loop a definir |
| 28 | Djembe | Swirly (brush) | bass/tone/slap na lista | **Divergência**: Swirly é djembe com brushes, "hit" único na página — bass/tone/slap de mão não estão garantidos; ou aceita-se o caráter brush, ou djembe vira síntese/modelagem. Para Gabriel julgar. |
| 29 | Cuíca | Síntese | subida, descida | — |
| 30 | Caixa de samba 12" | Síntese/modelagem | centro, aro | — |
| 31 | Brake drum | VCSL | golpe | — |
| 32 | Mark tree | VCSL | glissando | — |
| 33 | Finger cymbals | VCSL | golpe | — |
| 34 | Vibraslap | VCSL | golpe | — |
| 35 | Flexatone | VCSL | golpe com pitch | — |
| 36 | Ratchet + slapstick + sleigh bells | VCSL | golpe | Contagem da lista agrupa os três no fim; são 3 peças — total real 36–38 conforme agrupamento. Registrar, não esconder. |
Mais, fora dos 36: bobobo ×5 + cajón Gogodze (Vol I) e os 8 objetos Sommerhack, aprovados como biblioteca.

## 14. Licenças — resumo para a Severa
| Fonte | Licença | Atribuição obrigatória? | Ponto de atenção |
|---|---|---|---|
| DRSKit, MuldjordKit, CrocellKit, Aasimonster2 | CC-BY 4.0 | Sim (+ "Drum samples provided by DrumGizmo.org" em créditos de álbum) | Seção License de DRS/Crocell não renderizou no crawl; manifest conferiu na fonte — reconfirmar no download. Aasimonster: página falhou ao abrir em 28/12, reconferir. Excluir DM5/trigger do Extreme. |
| Naked Drums | CC-BY 4.0 | Sim, Wilkinson Audio (+ SFZ kinwie) | — |
| ShittyKit | CC-BY 4.0 | Sim, Herr Doktor Sardonicus | Pedidos extras do autor no readmefirst (§11) — decisão antes de redistribuir. |
| Sommerhack 2016 | CC-BY 4.0 | Sim, créditos do álbum/produto | Excluir samples truncados/clipados. |
| Big Rusty, Unruly, Swirly, Frankensnare, Hat With The Phat, Gogodze I e II | CC0 1.0 (releases atuais) | Não (cortesia) | Hat: página antiga diz GPL3 — usar só release CC0 do repo. Gogodze II já foi CC-BY — usar release CC0. Guardar LICENSE de cada download. |
| Virtuosity Drums, VCSL, FreePats World Percussion | CC0 1.0 | Não (cortesia) | FreePats claves/conga são VCSL — crédito duplo de cortesia. |
| Síntese própria | Nossa | — | — |
Evitar (já decidido nas listas): AVL Drumkits e Salamander Drumkit (CC-BY-SA), SM Drums (licença não confirmada). Nenhum sample sintético de teste (Demo Rock/Tight) e nenhum 808/909 — retirados por Gabriel.

## 15. Tamanho total estimado (ordem de grandeza, inferência)
Somando pacotes-fonte nas versões que usaríamos (SFZ/FLAC quando existem): DRS ~0,75 GB + Muldjord ~0,35 + Big Rusty ~0,59 + Unruly ~0,65 + Virtuosity ~1,17 + Swirly ~0,83 + Crocell ~5,4 (zip WAV) + Aasimonster ~2,3 (zip WAV) + Naked ~1,25 + Gogodze II ~0,13 + Shitty ~0,35 + Frankensnare (desconhecido) + Hat ~0,64 + percussão seletiva ~0,2–0,5. **Total de fonte ≈ 15 GB**, dominado por Crocell/Aasimonster em WAV multicanal. Convertido para FLAC por mic e sem triggers/DM5/duplicados, cai bastante, mas o instalador final continua sendo decisão de projeto (download por kit × pacote único) — números reais só após a conversão-piloto de um kit de cada formato. Não prometer tamanho de instalador a Gabriel antes disso.

## 16. Itens para Gabriel julgar (nada decidido aqui)
1. **Crash/ride do Vintage**: proposta principal Unruly 16"/20"; alternativas sizzle do Rusty ou brushes do Swirly (§10). Sugestão: demo comparativa curta das três.
2. **Djembe**: aceitar o djembe de brushes do Swirly ou modelar bass/tone/slap (§13.2 nº 28).
3. **ShittyKit**: como atender aos pedidos extras do autor (pasta de originais no instalador × link para a fonte) antes de redistribuir (§11).
4. **Hat With The Phat**: manter o conjunto pitch-shifted "down" e as caudas longas, ou versão enxuta (§12.2).
5. **Crocell/Aasimonster**: redução de camadas/RR se o instalador pesar — só com números da conversão-piloto (§7, §15).
6. **Percussão embutida do Virtuosity** (Full Kit): usar como peças avulsas ou ignorar (§5).

## Fontes consultadas em 28/12/2026
Listas e manifests do projeto (`LISTA-KITS-BATERIA.md`, `LISTA-PERCUSSAO.md`, `PERCUSSAO-HIBRIDA.md`, `demos/kits/MANIFEST.md`, `demos/candidatos/MANIFEST.md`, `demos/salas/MANIFEST.md`); páginas oficiais Karoryfer (Big Rusty, Unruly, Swirly, Frankensnare, Hat With The Phat, Gogodze Vol I/II, amostras gratuitas/CC0); wiki DrumGizmo (drskit, muldjordkit, crocellkit, shittykit; the_aasimonster falhou no fetch); Versilian Studios (Virtuosity Drums); FreePats (World Percussion); repositórios oficiais citados por kit. Dados de terceiros (tamanhos de zip, contagens de camadas) estão marcados como inferência onde usados.
