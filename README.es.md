# OpenDrums — manual del plugin

<!-- OpenDrums (Yaguareté Audio) — manual em desenvolvimento; itens [PENDENTE]/[PENDING]/[PENDIENTE] só viram promessa na primeira release. Screenshots reais substituem os placeholders; mockup nunca é apresentado como plugin. -->

<p align="center"><b>Yaguareté Audio</b></p>

<p align="center"><b>Descarga: <a href="https://gabrielmirandafigueiredo.github.io/OpenDrums/">página de instalación</a></b> [PENDIENTE: enlaces activos en la primera release]</p>

> **[PENDIENTE: captura real — pantalla Kit, Studio Kit en la Sala Grande]**
> `docs/images/kit-sala-grande.png`

**OpenDrums**, de **Yaguareté Audio**, es una batería acústica virtual
(VST3 + standalone [PENDIENTE: confirmar formatos finales, incl. AU en macOS])
hecha a partir de grabaciones reales de kits abiertos, con percusión, salas
que cambian escenario y sonido a la vez, grooves humanizados y una mesa de
mezcla de consola analógica clásica. La cámara está detrás y un poco encima
del banquillo, mirando por encima del kit hacia el escenario: ves la batería
como la ve el baterista. Al abrir, el plugin muestra el kit en la **Sala
Grande** (escenario de teatro, telón rojo, platea vacía); cambiar de sala
cambia todo el escenario, la luz y la reverb al mismo tiempo.

Son **11 kits de batería**, bibliotecas de intercambio de caja y de hi-hat,
**36 instrumentos de percusión** más dos bibliotecas de percusión, **8
salas** y dos reverbs de efecto en el mixer (plate y gated). Cada kit tiene
visual propio sobre una base compartida — color, acabado y tamaño en pantalla
acompañan la pieza real grabada — y cambiar una pieza cambia lo que ves y lo
que oyes.

No hay kits sintéticos ni drum machines electrónicas en OpenDrums: todo es
batería y percusión acústicas (con parte de la percusión brasileña
sintetizada por la propia Yaguareté Audio donde no había grabación abierta —
ver [Percusión](#percusión) y [Créditos y licencias](#créditos-y-licencias-de-los-samples)).

## Índice

- [Instalación (Windows, Linux y Mac)](#instalación-windows-linux-y-mac)
- [Inicio rápido: primer sonido en 1 minuto](#inicio-rápido-primer-sonido-en-1-minuto)
- [La pantalla Kit y el browser lateral](#la-pantalla-kit-y-el-browser-lateral)
- [Los 11 kits](#los-11-kits)
- [Intercambio de piezas: cajas y hi-hat](#intercambio-de-piezas-cajas-y-hi-hat)
- [Percusión](#percusión)
- [Salas y reverbs](#salas-y-reverbs)
- [Grooves humanizados](#grooves-humanizados)
- [Mixer: la consola](#mixer-la-consola)
- [Presets](#presets)
- [MIDI, MIDI Learn y Settings](#midi-midi-learn-y-settings)
- [Actualizaciones (Check for Updates)](#actualizaciones-check-for-updates)
- [Créditos y licencias de los samples](#créditos-y-licencias-de-los-samples)
- [Apoyar el proyecto (Donate)](#apoyar-el-proyecto-donate)
- [Advertencias honestas](#advertencias-honestas)

## Instalación (Windows, Linux y Mac)

[PENDIENTE: enlaces de instaladores, versión y tamaños — dependen de la
conversión de samples y de la primera release. Ninguna cifra de tamaño o
espacio en disco se promete en este borrador.]

OpenDrums instala el plugin **y** la biblioteca de samples. Reserva espacio
en disco para ambos: [PENDIENTE: espacio total instalado, por sistema].

### Windows

1. Descarga y ejecuta el instalador **[PENDIENTE: nombre final, ej. `OpenDrums-Windows-Installer.exe`]**.
   Instala el plugin en `C:\Program Files\Common Files\VST3`, el standalone y
   los samples en [PENDIENTE: carpeta final], con desinstalador.
2. Alternativa portátil: [PENDIENTE: confirmar si habrá zip portátil y cómo
   viajan los samples].
3. En tu DAW, reescanea los plugins VST3 e inserta **OpenDrums** en una pista
   de instrumento/MIDI. Aparece como **"OpenDrums"**, de **Yaguareté Audio**.
4. Sin DAW: abre el standalone desde el menú Inicio y elige tu interfaz de
   audio/MIDI en sus opciones de audio.

> El instalador de Windows no tiene firma digital [PENDIENTE: confirmar en la
> release], así que SmartScreen puede avisar en la primera ejecución.

### Linux (Debian/Ubuntu y portátil)

1. **`.deb`**: descarga **[PENDIENTE: nombre final, ej. `OpenDrums-Linux.deb`]**
   e instala con `sudo apt install ./OpenDrums-Linux.deb`. El VST3 va a
   `/usr/lib/vst3` y los samples a [PENDIENTE: carpeta final].
2. **Portátil**: descomprime **[PENDIENTE: nombre final, ej. `OpenDrums-Linux.tar.gz`]**
   y ejecuta `./install.sh` dentro de la carpeta — instala solo para tu
   usuario, sin sudo: VST3 en `~/.vst3` y samples en [PENDIENTE: carpeta final].
3. Reescanea los plugins VST3 en tu DAW e inserta **OpenDrums**.

### Mac (macOS)

1. Descarga **[PENDIENTE: nombre final, ej. `OpenDrums-macOS.pkg` / `.dmg`]** y
   sigue el instalador. Instala el VST3 en `/Library/Audio/Plug-Ins/VST3`
   [PENDIENTE: confirmar AU en `/Library/Audio/Plug-Ins/Components`], el
   standalone en `/Applications` y los samples en [PENDIENTE: carpeta final].
   [PENDIENTE: confirmar binario universal Apple Silicon + Intel.]
2. **Aviso importante:** el instalador **no está firmado ni notarizado** por
   Apple (el proyecto no tiene cuenta Apple Developer) [PENDIENTE: confirmar
   en la release], así que Gatekeeper puede bloquear la primera apertura. Si
   pasa: clic derecho en el archivo → **Abrir**, o libéralo en **Ajustes del
   Sistema → Privacidad y Seguridad → "Abrir de todos modos"**.
3. Reescanea los plugins en tu DAW e inserta **OpenDrums**.

## Inicio rápido: primer sonido en 1 minuto

1. Inserta OpenDrums en una pista y toca: al abrir ya viene con un kit listo
   en la **Sala Grande**. Haz clic en las piezas en pantalla — cada pieza
   suena (y se mueve); la fuerza del clic se vuelve velocidad [PENDIENTE:
   confirmar comportamiento final del clic].
2. En el panel lateral izquierdo, cambia de **kit** y escucha el mismo groove
   en otra batería.
3. Arriba a la derecha, cambia de **sala**: escenario, luz y reverb cambian
   juntos. Dosifica la cantidad de reverb con el **knob junto al selector de
   sala**, sin abrir el mixer.
4. Abre la pestaña **Grooves**, elige un groove y pulsa play: toca con
   humanización (dinámica y microtiming de baterista, no rejilla robótica).
5. Abre la pestaña **Mixer** y mezcla como en una consola: fader, pan, EQ y
   compresor por canal, con los retornos de reverb y de compresión paralela
   a la derecha.

¿Sin sonido? Revisa que la pista esté armada para MIDI (o haz clic directo en
las piezas), el volumen master en el Mixer y que ningún canal haya quedado en
MUTE/SOLO.

## La pantalla Kit y el browser lateral

> **[PENDIENTE: captura real — browser lateral con lista de kits y piezas]**
> `docs/images/browser-lateral.png`

La interfaz tiene una barra superior fina y oscura con las pestañas **Kit**,
**Grooves**, **Mixer** y **Settings**, el selector de sala arriba a la
derecha y el knob de mezcla de reverb a su lado. En las pantallas Kit y
Grooves, el panel lateral izquierdo (cerca de 1/5 del ancho, vidrio oscuro
con acento ámbar) es el browser: lista de kits, miniaturas de piezas para
intercambio y, abajo, **Volume** y **Tuning** (afinación) de la pieza
seleccionada. La escena del kit ocupa el resto de la ventana. La ventana es
redimensionable [PENDIENTE: rango final de escala].

Cambiar una pieza es visible: la pieza nueva entra en la misma cámara y luz,
con color, material y tamaño propios — una caja de otro color se ve de otro
color, y el hi-hat de 20" de la biblioteca se ve grande de verdad.

## Los 11 kits

Cada kit es una batería real grabada con micrófonos separados (close,
overhead y sala como buses del mixer, en los kits multi-mic), con las capas
de velocidad y round-robins de las grabaciones originales. El carácter de
abajo es el de la grabación de origen; los presets de fábrica muestran cada
kit en varios contextos (ver [Presets](#presets)).

| Kit | Visual | Carácter |
|---|---|---|
| **Studio Kit** | Rojo lacado, caja cromada | Estudio versátil pop/rock, multi-mic. El kit de la escena de apertura |
| **Arena Kit** | Azul profundo, configuración mayor, 3 toms | Rock de arena, multi-mic |
| **Rusty Kit** | Marrón óxido gastado, años 80 | Rock/indie con carácter; baquetas, escobillas y mazos |
| **Unruly Kit** | Verde oliva sucio y desgastado | Lo-fi/indie alto y sucio |
| **Jazz Kit** | Madera natural clara, kit menor | Jazz con baquetas, multi-mic |
| **Brushes Kit** | Ámbar cálido, kit pequeño | Escobillas: bossa, jazz, indie folk |
| **Metal Kit** | Negro mate, pedal doble, más platos | Metal, multi-mic |
| **Extreme Kit** | Grafito con detalles rojos oscuros | Death metal extremo |
| **Naked Kit** | Blanco crudo / natural sin acabado | Estudio alternativo, multi-mic |
| **Vintage Kit** | Dorado envejecido años 70 | Lo-fi close-mic [PENDIENTE: crash/ride del Vintage — la grabación de origen no tiene crash/ride propios; los platos que completan el kit serán de otra biblioteca abierta y se acreditarán pieza a pieza] |
| **Garage Kit** | Kit pequeño gastado de garaje | Crudo, sin procesamiento — el garaje de verdad |

Además de los 11 kits hay un **preset de mezcla Worship** (no es un kit de
samples nuevo): curaduría de piezas de los kits de arriba con presets de
mixer/EQ/reverb para worship/pop brasileño, visual blanco perlado como
identidad del preset, sin descarga extra.

## Intercambio de piezas: cajas y hi-hat

> **[PENDIENTE: captura real — biblioteca de cajas en el browser]**
> `docs/images/biblioteca-caixas.png`

- **Biblioteca de cajas** — 17 cajas de tamaños variados para intercambiar en
  cualquier kit, cada una con color, material y tamaño propios en pantalla.
- **Biblioteca de hi-hat** — un hi-hat armado con dos rides de 20", con 12
  articulaciones, para intercambiar en el hi-hat de cualquier kit. En
  pantalla aparece en su tamaño real de 20": es un hi-hat grande y pesado, y
  suena como tal.

La pieza intercambiada entra en el canal correspondiente del mixer, con el
mismo EQ, compresor y sends que ya tenías ajustados [PENDIENTE: confirmar
comportamiento final al intercambiar].

## Percusión

> **[PENDIENTE: captura real — escena de percusión]**
> `docs/images/percussao.png`

La percusión tiene escena propia, en la misma cámara y luz del kit: **36
instrumentos**, no todos visibles a la vez — escena principal fija,
estante/mesita con los pequeños y biblioteca por intercambio visible.

- **Escena principal:** cajón, quinto, conga, tumba, bongós (macho y hembra),
  timbales agudo y grave, surdo, cowbell, agogô, pandeiro, tamborim y
  maracas — con articulaciones propias (abierto/apagado/slap en las congas,
  grave/slap/tap en el cajón, parche/cáscara/aro en los timbales, etc.).
- **Estante y mesita:** claves, woodblocks agudo y grave, cabasa, güiros
  corto y largo, shaker, tambourine media luna, triángulo, castañuelas.
- **Biblioteca por intercambio:** darbuka, frame drum/bendir, ocean drum,
  djembe, cuíca (subida/bajada), caja de samba de 12", brake drum, mark tree,
  finger cymbals, vibraslap, flexatone, ratchet, slapstick y sleigh bells.

Dos bibliotecas más aprobadas entran en la percusión:

- **Tambores ganeses bobobo y cajón** (biblioteca de percusión).
- **Percusión de objetos**: tronco, silla, palma, chasquido, obturador de
  cámara, vidrio, taza y jarra — para el groove que pide el sonido de la
  cocina, no el del estudio.

La percusión es híbrida: la mayoría de los instrumentos son grabaciones
reales abiertas (CC0); donde no había grabación abierta — timbales, surdo,
pandeiro, tamborim, cuíca y caja de samba — el sonido es síntesis propia de
Yaguareté Audio, sin samples de terceros. Las fuentes, pieza a pieza, están
en [Créditos y licencias](#créditos-y-licencias-de-los-samples).

## Salas y reverbs

> **[PENDIENTE: capturas reales — el mismo kit en las 8 salas]**
> `docs/images/salas/*.png`

Cada sala cambia **escenario, luz y sonido juntos**, en la misma cámara
detrás del kit. La reverb de cada sala es convolución con impulso
generado/modelado por Yaguareté Audio (sin impulsos de terceros), sumada a
los micrófonos de sala y overhead del propio kit.

| Sala | Escenario | Sonido | Uso |
|---|---|---|---|
| **Seco** | Booth pequeño de estudio: paneles acústicos y difusores de madera, alfombra, ventanita a la técnica | Sin reverb de sala; solo micrófonos cercanos y overhead | Programar, mezclar desde cero, sonido íntimo |
| **Garaje** | Ladrillos, luz ámbar, ventana azul del atardecer | Corta y brillante, reflexiones rápidas de pared dura | Ensayo, rock crudo; el Garage Kit en casa |
| **Estudio Pequeño** | Sala tratada de madera clara, paneles acústicos, luz neutra | Controlada, cola corta y oscura | Pop, worship, grabación limpia |
| **Estudio Principal** | Madera cálida, ventana a la técnica | Amplia y musical | El sonido clásico de disco |
| **Club** | Escenario pequeño, mesas y luces de colores de sala de conciertos | Viva, reflexiones laterales marcadas | En vivo pequeño, jazz y blues |
| **Sala Grande** | Escenario de teatro, platea vacía, telón rojo, neblina leve | Grande y cálida | La sala insignia del plugin; es la que abre por defecto |
| **Iglesia** | Nave de piedra, vitrales, luz entrando de lado | Larga y difusa, graves largos | Worship, baladas, percusión ambiental |
| **Estadio** | Arena abierta de noche, gradas y reflectores | Enorme, con ecos discretos de grada | Rock de arena, Metal y Extreme |

Dos reverbs de efecto viven en el mixer, sin cambiar el escenario:

- **Plate** — placa clásica de estudio, densa y brillante, para la caja y
  para todo el groove.
- **Gated** — reverb con gate años 80, cola cortada; la socia natural de los
  presets Vintage y del Rusty Kit.

No hay reverb de muelles (spring) en OpenDrums — fue probada y retirada.

Controles por sala: cantidad (mix), tamaño, pre-delay, amortiguación de
agudos y graves, y nivel de micrófonos de sala separado de la reverb
[PENDIENTE: confirmar qué controles expone la interfaz final]. En la pantalla
del kit, el **knob de mezcla de reverb junto al selector de sala** dosifica la
cantidad sin abrir el mixer. En Seco, ese knob no tiene reverb de sala que
dosificar: la sala es seca a propósito.

## Grooves humanizados

> **[PENDIENTE: captura real — pantalla Grooves]**
> `docs/images/grooves.png`

La pestaña **Grooves** trae **18 grooves** (2 por estilo), cada uno con las
secciones que pide una canción: **intro, verso, estribillo y fill**. Los
grooves están hechos para sonar a baterista, no a rejilla: la humanización
trabaja dinámica por pieza, microtiming por estilo, variación correlacionada
entre piezas y las capas reales de velocidad de los kits — el mismo groove no
sale idéntico en cada vuelta [PENDIENTE: confirmar controles finales de
humanización/Feel en la pantalla Grooves].

Puedes tocar los grooves dentro del plugin para componer y arrastrar el MIDI
a tu DAW [PENDIENTE: confirmar arrastrar-y-soltar de MIDI/exportación en la
versión final], o tocar el kit con tu controlador/batería electrónica: el
motor tiene choke de platos y hi-hat continuo por CC [PENDIENTE: confirmar
mapa MIDI/notas final y publicar la tabla aquí].

## Mixer: la consola

> **[PENDIENTE: captura real — pantalla Mixer]**
> `docs/images/mixer.png`

La pantalla Mixer es la excepción visual del plugin: nada de vidrio
translúcido — es una **consola analógica clásica de gran formato**, gastada
de estudio, con desgaste natural de décadas, laterales de madera y **cinta de
papel con el nombre de cada canal escrito a mano**. Sigue el lenguaje visual
de las consolas clásicas; no es producto de ningún fabricante de consolas ni
usa logos de terceros.

- **1 canal por strip, 1 fader por strip**: 14 strips (bombo, caja, toms,
  tom de piso, hi-hat, crashes, ride, splash, china, cowbell, tambourine
  [PENDIENTE: confirmar lista/orden final de strips, incl. cómo aparecen
  overhead y sala]) con desplazamiento horizontal, y **3 buses fijos a la
  derecha**, siempre visibles: **Paralelo** (compresión paralela), **Reverb**
  (retorno) y **Master**.
- **Dynamics por canal**: compresor con threshold, ratio, makeup y release,
  botones ON y FAST (attack rápido) y medidor de reducción de ganancia.
- **EQ de 4 bandas** con knobs concéntricos: el anillo externo gira la
  frecuencia (Hz), el centro gira la ganancia (dB) y, en las bandas medias,
  un knob menor ajusta el Q. Las bandas altas y bajas alternan shelf/bell.
- **Sends en sección propia**, separados del pan: **Rev** (a la reverb) y
  **Comp** (a la compresión paralela), cada uno con su knob.
- **Pan**, inversión de fase, **SOLO** y **MUTE** iluminados, medidores LED de
  nivel y de reducción de ganancia arriba del strip y **faders largos** con
  escala impresa.
- Pieza que el kit no tiene: el strip se queda en su lugar, apagado — la
  posición de los canales es memoria muscular y no cambia de kit a kit.

[PENDIENTE: decisión de Gabriel — TRIM de entrada arriba del strip (18.º
knob) o strip de 17 knobs; altura final de la pantalla Mixer; controles
extra del Master. Este manual no promete ninguno hasta la decisión.]

## Presets

[PENDIENTE: esquema final de presets en espera de aprobación — la propuesta
es 6 presets de fábrica por kit (66 en los 11 kits). Los nombres de abajo son
ejemplos de la propuesta, no lista final.]

Cada kit nace con presets de fábrica usando compresor, EQ, reverbs y los
micrófonos de sala/overhead incorporados — por ejemplo Natural, Punch, Sala
Grande, Seco, Vintage y un preset de género por kit (Worship en Studio, Bossa
en Brushes, Blast en Extreme). Cada preset de fábrica se renderiza y se mide
sin clipping antes de entrar.

Un preset guarda: piezas elegidas (incl. caja/hi-hat intercambiados),
volúmenes, afinación, faders y pans, niveles de micrófono
close/overhead/sala, EQ y compresor por canal y en los buses, sala/reverb y
cantidad, y humanización. Tus presets se guardan encima, como en Mr. M
[PENDIENTE: confirmar carpetas, formato exportar/importar y comportamiento
final de la barra de presets].

## MIDI, MIDI Learn y Settings

- **MIDI Learn**: clic derecho en cualquier control → *MIDI Learn* → mueve un
  knob/fader de tu controlador: ese CC pasa a comandar el parámetro. La
  pantalla **Settings** muestra y edita todos los CC asignados (escribe el
  número, *Learn* o *Clear* por parámetro). El mapa se guarda en el proyecto
  de la DAW, no en los presets [PENDIENTE: confirmar CC reservados y detalles
  finales, en el patrón de Mr. M].
- **Settings**: ajustes del músico que no entran en los presets [PENDIENTE:
  lista final — en el patrón de Mr. M: curva de velocidad, afinación general,
  calidad/CPU, ganancia de salida].
- **Automatización**: los controles del mixer y de la pantalla del kit son
  parámetros automatizables de la DAW [PENDIENTE: confirmar lista/nombres
  finales].
- **Batería electrónica/controlador**: choke de platos y hi-hat continuo por
  CC [PENDIENTE: mapa de notas final].

## Actualizaciones (Check for Updates)

El botón **Check for Updates** verifica — **solo cuando haces clic**, sin
verificación automática en segundo plano — si hay una versión más nueva. Si
la hay, muestra la versión y un resumen de novedades y pregunta antes de
cualquier cosa: solo con tu confirmación descarga el instalador de tu sistema
y lo abre. Al final, cierra la DAW para concluir y reabre el plugin. Sin
conexión, solo avisa — nada se descarga ni se altera. [PENDIENTE: confirmar
repositorio/URL oficiales de OpenDrums; ningún enlace se promete en este
borrador.]

## Créditos y licencias de los samples

OpenDrums usa grabaciones de batería y percusión de autores que las liberaron
bajo licencias Creative Commons. Los samples fueron convertidos, recortados,
remapeados y mezclados desde los canales de micrófono originales para este
plugin. **Ningún autor de abajo respalda a OpenDrums ni a Yaguareté Audio.**
El texto completo, con fuente y modificaciones de cada kit, está en el
archivo **NOTICE** instalado con el plugin [PENDIENTE: ruta/nombre final] y
en la pantalla About/Créditos. Resumen:

**Agradecimiento:** gracias a **SFZ Instruments** y a la **comunidad SFZ**
([sfzinstruments.github.io/drums](https://sfzinstruments.github.io/drums/)),
que mantienen el catálogo y los repositorios de donde vinieron varios de
estos kits (Studio, Arena, Rusty, Unruly, Jazz, Brushes, Naked, Vintage,
Frankensnare, The Hat With The Phat y Gogodze Phu Vol I) en formato SFZ
abierto. Este agradecimiento se suma a los créditos por kit/autor siguientes.

**CC BY 4.0 — atribución obligatoria**
(https://creativecommons.org/licenses/by/4.0/)

- Studio Kit: **DRSKit**, del equipo DrumGizmo, kit prestado por Jes Eiler
  (DRSDrums); porte SFZ de kinwie.
- Arena Kit: **MuldjordKit**, de Lars Muldjord / equipo DrumGizmo; porte SFZ
  de kinwie.
- Metal Kit: **CrocellKit**, del equipo DrumGizmo — kit de Andreas (Crocell),
  micrófonos de Jacob Olsen (JBOSound), muestreo de Lars Muldjord.
  [PENDIENTE: confirmar grafías/roles en la descarga final.]
- Extreme Kit: **The Aasimonster**, del equipo DrumGizmo (kit de la banda DIE
  / Execution Room). El canal de sample del módulo de trigger y los canales
  de trigger del paquete original fueron omitidos.
- Naked Kit: **Naked Drums**, de Wilkinson Audio; versión SFZ de kinwie.
- Garage Kit: **ShittyKit**, de Herr Doktor Sardonicus [PENDIENTE: confirmar
  forma del crédito]. [PENDIENTE: pedidos extra del autor más allá de la
  CC BY — decisión de Gabriel antes de cualquier redistribución.]
- Percusión de objetos: **Sommerhack 2016 Kit**, de DrumGizmo.org.

> **Drum samples provided by DrumGizmo.org.** Si publicas música hecha con los
> kits DrumGizmo y hay créditos del álbum, incluye esa línea en los créditos.

**CC0 1.0 — crédito voluntario** (la licencia no exige atribución;
https://creativecommons.org/publicdomain/zero/1.0/)

- Rusty Kit: **Big Rusty Drums** — Karoryfer Samples
- Unruly Kit: **Unruly Drums** — Karoryfer Samples
- Jazz Kit: **Virtuosity Drums** — Versilian Studios LLC y Karoryfer Lecolds,
  tocado por Austin McMahon
- Brushes Kit: **Swirly Drums** — Karoryfer Samples
- Vintage Kit: **Gogodze Phu Vol II** — Karoryfer Samples [PENDIENTE: platos
  prestados, a decidir y acreditar]
- Biblioteca de cajas: **Frankensnare** — Karoryfer Samples
- Biblioteca de hi-hat: **The Hat With The Phat** — Karoryfer Samples
- Percusión: **Gogodze Phu Vol I** — Karoryfer Samples; **VCSL** — Versilian
  Studios LLC; **FreePats World Percussion** — Xavimart, Gonzalo y Roberto
  (claves/conga de VCSL)

Parte de la percusión brasileña es síntesis propia de OpenDrums, sin samples
de terceros. El material Creative Commons se ofrece "tal cual", sin garantía
de los licenciantes. [PENDIENTE: licencia del propio OpenDrums — código,
presets, grooves, síntesis y arte — decisión de Gabriel.]

## Apoyar el proyecto (Donate)

Si OpenDrums te ayudó a hacer música, considera apoyar el desarrollo — cada
contribución ayuda a mantener gratuitos los plugins de Yaguareté Audio. El
botón **Donate** en la barra superior abre las opciones: **Pix** (Brasil) y
**Revolut** (fuera de Brasil). [QR Pix e link Revolut na página de download, seção #apoio]

## Advertencias honestas

- **Borrador**: este manual se escribió antes de la primera release. Todo lo
  marcado [PENDIENTE] — enlaces, versión, tamaños, formatos, mapa MIDI,
  esquema de presets, controles finales — solo se vuelve promesa tras
  confirmarse en el producto. Una captura real reemplaza cada placeholder; un
  mockup nunca se presenta como el plugin.
- **Tamaño**: la biblioteca de samples es grande por naturaleza (kits
  multi-mic con capas reales). El tamaño final del instalador y el espacio
  instalado solo se anunciarán con las cifras de la conversión en mano.
- **Instaladores sin firma**: Windows (SmartScreen) y macOS (Gatekeeper, sin
  notarización) pueden avisar en la primera apertura, como se explica en la
  instalación [PENDIENTE: confirmar en la release].
- **Nombre y fabricante**: el producto se llama **OpenDrums**, de **Yaguareté
  Audio**. La consola del Mixer sigue el lenguaje visual de las consolas
  analógicas clásicas de gran formato, sin logo ni respaldo de ningún
  fabricante.
- **Licencias**: ninguna redistribución de samples ocurre antes de cerrar las
  confirmaciones de licencia del NOTICE (incl. los pedidos extra del autor
  del Garage Kit y el uso solo de las releases CC0 actuales de las
  bibliotecas que ya tuvieron otra licencia).


## Descargas y kits (Bleed C)

Los packs de samples **no viven en este repositorio** (son gigabytes):
son descargas seleccionables por kit, publicadas como assets de release.
El instalador principal trae el plugin + **Studio Kit sin bleed** incluido
(≈331 MB); cada kit extra tiene paquete `-sem-bleed` (predeterminado) y,
cuando la fuente tiene fuga entre micrófonos, paquete `-com-bleed`
opcional. Nombres de los instaladores principales:
`OpenDrums-Windows-Installer.exe`, `OpenDrums-macOS.pkg` y
`OpenDrums-Linux.deb` (+ `.dmg`/tar portable). Página de descarga:
https://gabrielmirandafigueiredo.github.io/OpenDrums/
[PENDIENTE: enlaces activos en la primera release.]

## Compilar desde el código fuente

Requiere CMake ≥ 3.22, compilador C++17 y Python 3 (decodifica los assets
`.b64` versionados — imágenes, fuente, MIDI y la biblioteca de grooves —
en la carpeta de build; patrón Mr. M). JUCE 8.0.9 se descarga al
configurar, o apunta `-DOPENDRUMS_JUCE_DIR=<carpeta>` a una copia local.

```sh
cmake -S processor -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target OpenDrums_VST3 OpenDrums_Standalone
# macOS: suma el objetivo OpenDrums_AU
```

Estructura: `motor/` (núcleo C++ sin JUCE), `processor/` (plugin JUCE),
`interface/` (editor), `mixer/`, `grooves/` (18 ritmos + biblioteca de 864
variantes en `biblioteca.tar.gz.b64`), `presets/` (JSON), `conversao/`
(scripts que generan los packs desde las fuentes), `instaladores/` +
`.github/workflows/` (Windows Inno, Linux .deb+tar, macOS .pkg+.dmg,
release por tag `v*`) y `docs/` (página de descarga). Sin los packs el
plugin compila y abre, pero no tiene kit para tocar: los packs vienen de
los assets de release o de la conversión local (`conversao/`).

## Licencia

Samples de terceros: ver [NOTICE.md](NOTICE.md) (CC BY 4.0 con atribución
obligatoria y CC0 con crédito voluntario; agradecimiento a SFZ Instruments
y a la comunidad SFZ). Licencia del código/presets/grooves/arte de
OpenDrums: **[licencia a definir por el autor]** — todavía no hay archivo
`LICENSE` en este repositorio.

---

*Este manual en: [Português](README.md) · [English](README.en.md) · Español
(este archivo) [PENDIENTE: confirmar nombres finales de archivos].*
