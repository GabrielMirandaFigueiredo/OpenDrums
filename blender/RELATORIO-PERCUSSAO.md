# OpenDrums — Percussão: cena completa + mapa de conversão
28/12/2026 (noite) · nada publicado, nenhum push. Fontes VCSL/FreePats NÃO baixadas nem processadas — só inventário/mapa, aguardando autorização de Gabriel.

## Cena (`cena_percussao.py` → `preview-percussao-sala-grande.png`)
Correções das ressalvas anteriores, com um ciclo de correção após conferência visual:
- **Surdo 18"** entrou (direita, casco fundo de madeira com veio, 8 canoas, pés, pele inferior; troca 20" é da biblioteca).
- **Estante de pequenos** entrou (direita, fundo, 2 prateleiras): woodblock agudo/grave, cabasa, güiro curto/longo, tambourine meia-lua, castanholas, claves, egg shaker + triângulo pendurado na barra lateral com batedor. Mesa lateral mantém tamborim, maracas e shaker.
- **Cowbell reposicionado, maior (×1,35) e em metal escovado claro**, à esquerda com a boca para a câmera, fora de trás do agogô/pandeiro; agogô subiu para trás/acima sem escondê-lo.
- **Cajón maior** (36,5×36,5×52 cm) no centro-frente, inteiro no quadro, na direção do conceito aprovado.
- **Veio de madeira** procedural (ruído esticado em Z + linhas de onda distorcidas + bump) em congas, bongôs, cajón, surdo, pandeiro, woodblocks/güiros/claves — fim da madeira lisa.
- **Luz da Sala Grande v2** (`cena_sala_grande_v2.py`): key quente, rim azul reforçado, halo azul de fundo, azul nas laterais da cortina, ribalta, veludo/poltronas escurecidos, névoa 0,0075, exposição −0,30; luz de cortina/plateia reduzida no ciclo de correção — fim do fundo rosa estourado da v1.

Conferência Tito (contra `../LISTA-PERCUSSAO.md` + conceito aprovado): cena principal completa e visível — cajón, quinto, conga, tumba, bongô macho/hembra, timbale agudo/grave, surdo, cowbell, agogô, pandeiro, tamborim e maracas na mesa; estante com os pequenos da lista; biblioteca por troca (darbuka, frame drum, ocean drum, djembe, cuíca, caixa de samba, brake drum, mark tree, finger cymbals, vibraslap, flexatone, ratchet, slapstick, sleigh bells) fora da cena por desenho, entra por troca de peça.
Ressalvas honestas: o mockup do conceito é referência de direção, não igualdade prometida; peças pequenas da estante são silhuetas reconhecíveis em tamanho de tela, não réplicas; julgamento estético final é de Gabriel sobre o preview.

## Nota de render (honesta)
Preview novo em Cycles rápido (960×540, 20 samples + denoise, sombras só nas luzes principais) **sem a névoa volumétrica**, porque a CPU compartilhada estava saturada pelas outras frentes (com névoa, >10 min/sample no pior momento; Eevee headless travou). A névoa da v2 continua na cena para o render final; sem ela o fundo fica um pouco mais limpo/seco que o da Sala Grande v2 com feixes.
Comando do preview: `blender -b --python cena_percussao.py -- --engine cycles-rapido --sem-nevoa --samples 20 --res 960x540`. Render completo: sem `--sem-nevoa`, mais samples.

## Biblioteca VCSL/FreePats — inventário e mapa prontos p/ conversão
- Mapa peça a peça (38 peças: as 36 da lista com ratchet/slapstick/sleigh bells separados e o agrupamento registrado): `../percussao-mapa-conversao.json` — fonte primária/alternativa, articulações alvo, nota de mapeamento e status por peça.
- Licenças (inventário §13–14): VCSL CC0 1.0, FreePats World Percussion CC0 1.0 (claves/conga são VCSL — não duplicar), Swirly/Gogodze Vol I CC0; reconfirmar LICENSE no download e guardar junto ao pack.
- Regras de conversão registradas no JSON: baixar só os instrumentos da lista; par estéreo da fonte = Close estéreo, sala pelo reverb; velocity/RR reais só se contam na conversão; articulação ausente vira lacuna registrada + proposta, nunca invenção silenciosa; nomes de pasta/arquivo da fonte a confirmar no download (não presumidos).
- Lacunas/divergências nomeadas: congas Hit/Tap (mapear por ouvido, não assumir slap); cowbell boca/corpo, cabasa, güiro em 2 durações, triângulo abafado, frame drum — confirmar no pacote; **djembe**: Swirly é com brushes (hit único), bass/tone/slap de mão não garantidos — Gabriel decide caráter brush × síntese.
- Síntese própria v2 aprovada cobre timbales, surdo, pandeiro, tamborim, cuíca e caixa de samba.

## Aguardando Gabriel
1. Autorização para baixar/processar VCSL + FreePats (só os instrumentos da lista) e iniciar a conversão pelo mapa.
2. Julgamento do preview novo (cena completa) e da divergência do djembe.

Veredito do ciclo de correção (Heitor/Severa sobre o preview final): aprovado para julgamento de Gabriel, com ressalvas — cowbell agora visível à esquerda, mas de perfil (boca pouco legível); cajón maior e legível, base encostando na borda inferior do quadro; triângulo parcialmente atrás da estante/timbales. Próximo giro fino só com o olho de Gabriel, para não gastar outro ciclo às cegas.
