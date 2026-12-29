# Eficiência da integração — onde o tempo vai e o que mudou

Gabriel, 28/12/2026 21:43 -03: integração demorada; melhorar eficácia e
velocidade **sem perder qualidade**. Auditoria e aplicação do Zico, sem
duplicar o trabalho em andamento (streaming/interface/presets/Bleed C
seguem com os donos; isto aqui é o trilho por onde eles andam).

## Onde o tempo estava indo (medido às 21:43 -03)

1. **Build brigando com a RAM.** VM: 4 CPUs, 7,8 GiB de RAM — 6,7 GiB
   usados e 468 MiB de swap ativos na auditoria. Os READMEs mandavam
   `cmake --build build -j4` (processor e interface): 4 unidades JUCE
   gigantes em paralelo + renders de preset + agentes = swap. Build
   lento não era falta de CPU, era contenção de memória.
2. **JUCE recompilado por alvo.** 196 objetos nos dois build dirs;
   `juce_core.cpp.o` compilado **7×**, `juce_gui_basics`/`juce_graphics`/
   `juce_events` **6×** cada (plugin, Standalone, 3 testes, interface).
   Sem ccache, sem ninja, sem PCH/unity nos CMakeLists. Cada frente que
   tocava um header comum pagava essa recompilação de novo.
3. **Preset re-renderizado sem mudança.** Demos saíam a cada ~15–65 s
   por preset, em série por lote; o Metal foi renderizado no lote2 e de
   novo no lote2b/2c. Medições de 10 kits já existiam e mesmo assim os
   lotes seguintes não checavam assinatura de entrada.
4. **Juiz por microetapa.** Tito/Severa conferindo cada passo de cada
   frente multiplica espera; o julgamento que importa é no marco
   (kit fecha, tela fecha, build do REAPER fecha).
5. **Polimento competindo com o caminho crítico.** Refinos que não
   bloqueiam o teste no REAPER (ex.: pratos já estacionados por decisão
   de Gabriel, beams da Sala Grande, brick da garagem) disputavam CPU
   com streaming/interface.

## O que foi aplicado (seguro, sem tocar no código das frentes)

- **`integracao/build_rapido.sh`** — um build por vez (slot `build` do
  pipeline), `-j2` dentro dele, só alvos do caminho crítico
  (`vst3` = só o que o REAPER carrega), sem reconfigurar se o cache do
  CMake existe, ccache como launcher automaticamente **se** estiver
  instalado num build dir novo. Não trocamos gerador/launcher do build
  atual: isso forçaria rebuild total — o oposto do objetivo.
- **`conversao/pipeline.py`** ganhou estágios da integração: `build` 1,
  `preset` 2 (render de preset em paralelo limitado), `screenshot` 1,
  `juiz` 2 — somam aos de conversão sem duplicar fila.
- **`integracao/cache_estado.py`** — assinatura das entradas de cada
  etapa cara (render de preset, validação, screenshot, medição de RAM);
  sem mudança + saída existente = pula e reaproveita medição/screenshot.
  Mudou entrada, refaz. O gate de qualidade roda igual sobre a saída.
- **READMEs** de processor/interface: `-j4` → `build_rapido.sh`.
- **Juízes em lote, só em marcos:** Tito/Heitor/Severa julgam quando uma
  frente fecha um marco (streaming medido, tela hospedada, presets de
  um kit, build VST3), não a cada microetapa. Reprovado volta só o
  ponto reprovado, como já era a regra.
- **Caminho crítico até o REAPER, nesta ordem:** streaming medido →
  interface hospedada carregando kits → VST3 compilado → teste de
  Gabriel no REAPER. Todo o resto é fila atrás disso.
- **Estacionado (não bloqueante, pós-teste/pós-lançamento):** pratos
  (decisão de Gabriel 16:35), beams/OIDN final da Sala Grande, brick da
  garagem, Igreja/Estádio/Estúdio Principal finos, Garage bege,
  thumbnails finais, polimento de página além do Bleed C aprovado.

## Ganho esperado (com base, sem promessa de relógio)

- Build sem swap: sair do regime de contenção é o maior ganho único;
  `-j2` + build único evita a briga que hoje infla cada recompilação.
  Estimativa honesta: recompilação incremental volta a ser minutos, não
  dezenas — validar no próximo build cronometrado pelo script (ele
  imprime os segundos).
- Preset/screenshot/validação sem mudança: custo ~zero (assinatura),
  contra 15–65 s por preset re-renderizado e lotes repetidos inteiros.
- Juiz em marco: corta as esperas seriais entre microetapas; o rigor é
  o mesmo, concentrado onde há algo fechado para julgar.
- ccache/ninja: ganho futuro em build limpo/CI; **não** aplicado ao
  build dir atual de propósito (trocar agora custaria um rebuild total
  dos 196 objetos). Quando houver build novo, o script já usa ccache se
  presente.

Qualidade intacta: nenhum gate, teste ou juiz foi removido — só
pararam de rodar sobre entrada que não mudou e de competir por RAM.
