# OpenDrums — plugin manual

<!-- OpenDrums (Yaguareté Audio) — manual em desenvolvimento; itens [PENDENTE]/[PENDING]/[PENDIENTE] só viram promessa na primeira release. Screenshots reais substituem os placeholders; mockup nunca é apresentado como plugin. -->

<p align="center"><b>Yaguareté Audio</b></p>

<p align="center"><b>Download: <a href="https://gabrielmirandafigueiredo.github.io/OpenDrums/">install page</a></b> [PENDING: live links at the first release]</p>

> **[PENDING: real screenshot — Kit screen, Studio Kit in the Great Hall]**
> `docs/images/kit-sala-grande.png`

**OpenDrums**, by **Yaguareté Audio**, is a virtual acoustic drum instrument
(VST3 + standalone [PENDING: confirm final formats, incl. AU on macOS]) built
from real recordings of open drum kits, with percussion, rooms that change
scenery and sound together, humanized grooves and a classic analog console
mixer. The camera sits behind and slightly above the drum throne, looking
over the kit at the room: you see the drums the way the drummer sees them. On
opening, the plugin shows the kit in the **Great Hall** (theatre stage, red
curtain, empty seats); switching rooms changes the whole scenery, the light
and the reverb at once.

There are **11 drum kits**, snare and hi-hat swap libraries, **36 percussion
instruments** plus two percussion libraries, **8 rooms** and two effect
reverbs in the mixer (plate and gated). Each kit has its own look over a
shared base — colour, finish and on-screen size follow the real recorded
drum — and swapping a piece changes what you see and what you hear.

There are no synthetic kits or electronic drum machines in OpenDrums:
everything here is acoustic drums and percussion (with part of the Brazilian
percussion synthesized by Yaguareté Audio where no open recording existed —
see [Percussion](#percussion) and [Sample credits and licences](#sample-credits-and-licences)).

## Contents

- [Installation (Windows, Linux and Mac)](#installation-windows-linux-and-mac)
- [Quick start: first sound in 1 minute](#quick-start-first-sound-in-1-minute)
- [The Kit screen and the side browser](#the-kit-screen-and-the-side-browser)
- [The 11 kits](#the-11-kits)
- [Swapping pieces: snares and hi-hat](#swapping-pieces-snares-and-hi-hat)
- [Percussion](#percussion)
- [Rooms and reverbs](#rooms-and-reverbs)
- [Humanized grooves](#humanized-grooves)
- [Mixer: the console](#mixer-the-console)
- [Presets](#presets)
- [MIDI, MIDI Learn and Settings](#midi-midi-learn-and-settings)
- [Updates (Check for Updates)](#updates-check-for-updates)
- [Sample credits and licences](#sample-credits-and-licences)
- [Support the project (Donate)](#support-the-project-donate)
- [Honest caveats](#honest-caveats)

## Installation (Windows, Linux and Mac)

[PENDING: installer links, version and sizes — they depend on sample
conversion and the first release. No size/disk-space figure is promised in
this draft.]

OpenDrums installs the plugin **and** the sample library. Allow disk space
for both: [PENDING: total installed size, per system].

### Windows

1. Download and run the installer **[PENDING: final name, e.g. `OpenDrums-Windows-Installer.exe`]**.
   It installs the plugin to `C:\Program Files\Common Files\VST3`, the
   standalone and the samples to [PENDING: final folder], with an uninstaller.
2. Portable alternative: [PENDING: confirm whether there will be a portable
   zip and how the samples travel with it].
3. In your DAW, rescan VST3 plugins and insert **OpenDrums** on an
   instrument/MIDI track. It appears as **"OpenDrums"** by **Yaguareté Audio**.
4. No DAW: open the standalone from the Start menu and pick your audio/MIDI
   interface in its audio options.

> The Windows installer is not digitally signed [PENDING: confirm at
> release], so SmartScreen may warn on first run.

### Linux (Debian/Ubuntu and portable)

1. **`.deb`**: download **[PENDING: final name, e.g. `OpenDrums-Linux.deb`]**
   and install with `sudo apt install ./OpenDrums-Linux.deb`. The VST3 goes
   to `/usr/lib/vst3` and the samples to [PENDING: final folder].
2. **Portable**: unpack **[PENDING: final name, e.g. `OpenDrums-Linux.tar.gz`]**
   and run `./install.sh` inside the folder — user-only install, no sudo:
   VST3 in `~/.vst3`, samples in [PENDING: final folder].
3. Rescan VST3 plugins in your DAW and insert **OpenDrums**.

### Mac (macOS)

1. Download **[PENDING: final name, e.g. `OpenDrums-macOS.pkg` / `.dmg`]** and
   follow the installer. It installs the VST3 to
   `/Library/Audio/Plug-Ins/VST3` [PENDING: confirm AU in
   `/Library/Audio/Plug-Ins/Components`], the standalone to `/Applications`
   and the samples to [PENDING: final folder]. [PENDING: confirm universal
   Apple Silicon + Intel binary.]
2. **Important:** the installer is **not signed or notarized** by Apple (the
   project has no Apple Developer account) [PENDING: confirm at release], so
   Gatekeeper may block the first launch. If it does: right-click the file →
   **Open**, or allow it in **System Settings → Privacy & Security → "Open
   Anyway"**.
3. Rescan plugins in your DAW and insert **OpenDrums**.

## Quick start: first sound in 1 minute

1. Insert OpenDrums on a track and play: it opens with a ready kit in the
   **Great Hall**. Click the drums on screen — each piece sounds (and moves);
   click strength becomes velocity [PENDING: confirm final click behaviour].
2. In the left side panel, switch **kits** and hear the same groove on a
   different drum set.
3. Top right, switch **rooms**: scenery, light and reverb change together.
   Dial the reverb amount with the **knob next to the room selector**, no
   mixer needed.
4. Open the **Grooves** tab, pick a groove and press play: it plays with
   humanization (drummer dynamics and microtiming, not a robot grid).
5. Open the **Mixer** tab and mix like on a console: fader, pan, EQ and
   compressor per channel, with reverb and parallel-compression returns on
   the right.

No sound? Check the track is armed for MIDI (or click the drums directly),
the master volume in the Mixer, and that no channel is left on MUTE/SOLO.

## The Kit screen and the side browser

> **[PENDING: real screenshot — side browser with kit and piece lists]**
> `docs/images/browser-lateral.png`

The interface has a thin dark top bar with **Kit**, **Grooves**, **Mixer**
and **Settings** tabs, the room selector at top right and the reverb-mix knob
beside it. On the Kit and Grooves screens, the left side panel (about 1/5 of
the width, dark glass with an amber accent) is the browser: kit list, piece
thumbnails for swapping and, below, **Volume** and **Tuning** for the
selected piece. The kit scene fills the rest of the window. The window is
resizable [PENDING: final scale range].

Swapping a piece is visible: the new piece enters in the same camera and
light, with its own colour, material and size — a different-coloured snare
looks different, and the library's 20" hi-hat looks genuinely big.

## The 11 kits

Each kit is a real drum set recorded with separate microphones (close,
overhead and room as mixer buses on the multi-mic kits), with the original
recordings' velocity layers and round-robins. The character below is that of
the source recording; factory presets show each kit in several contexts (see
[Presets](#presets)).

| Kit | Look | Character |
|---|---|---|
| **Studio Kit** | Red lacquer, chrome snare | Versatile studio pop/rock, multi-mic. The opening-scene kit |
| **Arena Kit** | Deep blue, larger setup, 3 rack toms | Arena rock, multi-mic |
| **Rusty Kit** | Worn rust-brown, 1980s | Rock/indie with character; sticks, brushes and mallets |
| **Unruly Kit** | Dirty worn olive green | Loud, dirty lo-fi/indie |
| **Jazz Kit** | Light natural wood, smaller kit | Jazz with sticks, multi-mic |
| **Brushes Kit** | Warm amber, small kit | Brushes: bossa, jazz, indie folk |
| **Metal Kit** | Matte black, double pedal, more cymbals | Metal, multi-mic |
| **Extreme Kit** | Graphite with dark red details | Extreme death metal |
| **Naked Kit** | Raw white / unfinished natural | Alternative studio, multi-mic |
| **Vintage Kit** | Aged 1970s gold | Lo-fi close-mic [PENDING: Vintage crash/ride — the source recording has no crash/ride of its own; the cymbals completing the kit will come from another open library and be credited piece by piece] |
| **Garage Kit** | Small worn garage kit | Raw, unprocessed — the real garage |

Beyond the 11 kits there is a **Worship mix preset** (not a new sample kit):
curated pieces from the kits above with mixer/EQ/reverb presets for
worship/Brazilian pop, pearl-white look as the preset's identity, no extra
download.

## Swapping pieces: snares and hi-hat

> **[PENDING: real screenshot — snare library in the browser]**
> `docs/images/biblioteca-caixas.png`

- **Snare library** — 17 snares of varied sizes to swap into any kit, each
  with its own colour, material and on-screen size.
- **Hi-hat library** — a hi-hat built from two 20" rides, with 12
  articulations, to swap into any kit's hi-hat. On screen it appears at its
  real 20" size: a big, heavy hi-hat, and it sounds like one.

The swapped piece lands on the matching mixer channel, keeping the EQ,
compressor and sends you had set [PENDING: confirm final swap behaviour].

## Percussion

> **[PENDING: real screenshot — percussion scene]**
> `docs/images/percussao.png`

Percussion has its own scene, in the same camera and light as the kit: **36
instruments**, not all visible at once — a fixed main scene, a stand/side
table with the small ones, and a library swapped in visibly.

- **Main scene:** cajón, quinto, conga, tumba, bongos (macho and hembra),
  high and low timbales, surdo, cowbell, agogô, pandeiro, tamborim and
  maracas — with their own articulations (open/muted/slap on the congas,
  bass/slap/finger tap on the cajón, head/shell/rim on the timbales, etc.).
- **Stand and side table:** claves, high and low woodblocks, cabasa, short
  and long güiros, shaker, half-moon tambourine, triangle, castanets.
- **Swap library:** darbuka, frame drum/bendir, ocean drum, djembe, cuíca
  (up/down), 12" samba snare, brake drum, mark tree, finger cymbals,
  vibraslap, flexatone, ratchet, slapstick and sleigh bells.

Two more approved libraries join the percussion:

- **Ghanaian bobobo drums and cajón** (percussion library).
- **Object percussion**: log, chair, hand clap, finger snap, camera shutter,
  glass, cup and mug — for the groove that wants the kitchen, not the studio.

The percussion is hybrid: most instruments are real open recordings (CC0);
where no open recording existed — timbales, surdo, pandeiro, tamborim, cuíca
and samba snare — the sound is Yaguareté Audio's own synthesis, with no
third-party samples. Sources, piece by piece, are under
[Sample credits and licences](#sample-credits-and-licences).

## Rooms and reverbs

> **[PENDING: real screenshots — the same kit in the 8 rooms]**
> `docs/images/salas/*.png`

Each room changes **scenery, light and sound together**, in the same camera
behind the kit. Each room's reverb is convolution with an impulse
generated/modelled by Yaguareté Audio (no third-party impulses), added to the
kit's own room and overhead microphones.

| Room | Scenery | Sound | Use |
|---|---|---|---|
| **Dry** | Small studio booth: acoustic panels and wooden diffusers, carpet, little window to the control room | No room reverb; close mics and overhead only | Programming, mixing from scratch, intimate sound |
| **Garage** | Brick, amber light, blue dusk window | Short and bright, fast hard-wall reflections | Rehearsal, raw rock; the Garage Kit at home |
| **Small Studio** | Treated light-wood room, acoustic panels, neutral light | Controlled, short dark tail | Pop, worship, clean recording |
| **Main Studio** | Warm wood, window to the control room | Wide and musical | The classic record sound |
| **Club** | Small stage, tables and coloured venue lights | Live, marked side reflections | Small live gigs, jazz and blues |
| **Great Hall** | Theatre stage, empty seats, red curtain, light haze | Big and warm | The plugin's signature room; the default on opening |
| **Church** | Stone nave, stained glass, side light | Long and diffuse, long lows | Worship, ballads, ambient percussion |
| **Stadium** | Open arena at night, stands and floodlights | Huge, with discrete stand echoes | Arena rock, Metal and Extreme |

Two effect reverbs live in the mixer, without changing the scenery:

- **Plate** — classic studio plate, dense and bright, for snare and for the
  whole groove.
- **Gated** — 1980s gated reverb, cut-off tail; the natural partner of the
  Vintage presets and the Rusty Kit.

There is no spring reverb in OpenDrums — it was tested and removed.

Per-room controls: amount (mix), size, pre-delay, high/low damping, and room
microphone level separate from the reverb [PENDING: confirm which controls
the final interface exposes]. On the kit screen, the **reverb-mix knob next
to the room selector** sets the amount without opening the mixer. In Dry,
that knob has no room reverb to dose: the room is dry on purpose.

## Humanized grooves

> **[PENDING: real screenshot — Grooves screen]**
> `docs/images/grooves.png`

The **Grooves** tab brings **18 grooves** (2 per style), each with the
sections a song asks for: **intro, verse, chorus and fill**. The grooves are
made to sound like a drummer, not a grid: humanization works per-piece
dynamics, per-style microtiming, correlated variation between pieces and the
kits' real velocity layers — the same groove does not come out identical
every pass [PENDING: confirm final humanization/Feel controls on the Grooves
screen].

Play the grooves inside the plugin to compose, and drag the MIDI into your
DAW [PENDING: confirm MIDI drag-and-drop/export in the final version], or play
the kit from your controller/electronic drums: the engine has cymbal choke
and continuous hi-hat via CC [PENDING: confirm final MIDI note map and
publish the table here].

## Mixer: the console

> **[PENDING: real screenshot — Mixer screen]**
> `docs/images/mixer.png`

The Mixer screen is the plugin's visual exception: no translucent glass — it
is a **classic large-format analog console**, studio-worn, with natural
decades of wear, wooden side cheeks and **masking tape with each channel's
name written by hand**. It follows the visual language of classic consoles;
it is not any console maker's product and uses no third-party logos.

- **1 channel per strip, 1 fader per strip**: 14 strips (kick, snare, toms,
  floor tom, hi-hat, crashes, ride, splash, china, cowbell, tambourine
  [PENDING: confirm final strip list/order, incl. how overhead and room
  appear]) with horizontal scrolling, and **3 fixed buses on the right**,
  always visible: **Parallel** (parallel compression), **Reverb** (return)
  and **Master**.
- **Per-channel dynamics**: compressor with threshold, ratio, makeup and
  release, ON and FAST (fast attack) buttons and a gain-reduction meter.
- **4-band EQ** with concentric knobs: the outer ring turns frequency (Hz),
  the centre turns gain (dB) and, on the mid bands, a smaller knob sets Q.
  High and low bands switch between shelf and bell.
- **Sends in their own section**, separate from pan: **Rev** (to the reverb)
  and **Comp** (to parallel compression), each with its own knob.
- **Pan**, phase invert, lit **SOLO** and **MUTE**, LED level and
  gain-reduction meters at the top of the strip and **long faders** with a
  printed scale.
- A piece the kit does not have: its strip stays in place, dimmed — channel
  positions are muscle memory and do not change from kit to kit.

[PENDING: Gabriel's decision — input TRIM at the top of the strip (18th knob)
or a 17-knob strip; final Mixer screen height; extra Master controls. This
manual promises none of them until decided.]

## Presets

[PENDING: final preset scheme awaiting approval — the proposal is 6 factory
presets per kit (66 across the 11 kits). The names below are examples from
the proposal, not a final list.]

Each kit ships with factory presets using the built-in compressor, EQ,
reverbs and room/overhead microphones — for example Natural, Punch, Great
Hall, Dry, Vintage and one genre preset per kit (Worship on Studio, Bossa on
Brushes, Blast on Extreme). Every factory preset is rendered and measured
clip-free before it ships.

A preset stores: chosen pieces (incl. swapped snare/hi-hat), volumes, tuning,
faders and pans, close/overhead/room microphone levels, EQ and compressor per
channel and on the buses, room/reverb and amount, and humanization. Your own
presets save over the top, as in Mr. M [PENDING: confirm folders,
export/import format and final preset-bar behaviour].

## MIDI, MIDI Learn and Settings

- **MIDI Learn**: right-click any control → *MIDI Learn* → move a knob/fader
  on your controller: that CC now drives the parameter. The **Settings**
  screen shows and edits every assigned CC (type the number, *Learn* or
  *Clear* per parameter). The map is saved in the DAW project, not in
  presets [PENDING: confirm reserved CCs and final details, following the
  Mr. M pattern].
- **Settings**: player's adjustments that do not enter presets [PENDING:
  final list — following the Mr. M pattern: velocity curve, master tuning,
  quality/CPU, output gain].
- **Automation**: mixer and kit-screen controls are DAW-automatable
  parameters [PENDING: confirm final list/names].
- **Electronic drums/controller**: cymbal choke and continuous hi-hat via CC
  [PENDING: final note map].

## Updates (Check for Updates)

The **Check for Updates** button checks — **only when you click**, with no
automatic background checking — whether a newer version exists. If there is
one, it shows the version and a summary of what's new and asks first: only
with your confirmation does it download your system's installer and open it.
When it finishes, close the DAW to complete and reopen the plugin. Offline,
it just tells you — nothing is downloaded or changed. [PENDING: confirm
OpenDrums' official repository/URL; no link is promised in this draft.]

## Sample credits and licences

OpenDrums uses drum and percussion recordings released by their authors under
Creative Commons licences. The samples were converted, trimmed, remapped and
mixed from the original microphone channels for this plugin. **None of the
authors below endorse OpenDrums or Yaguareté Audio.** The full text, with
source and modifications for each kit, is in the **NOTICE** file installed
with the plugin [PENDING: final path/name] and on the About/Credits screen.

**Thank you:** thanks to **SFZ Instruments** and the **SFZ community**
([sfzinstruments.github.io/drums](https://sfzinstruments.github.io/drums/)),
who maintain the catalogue and the repositories several of these kits came
from (Studio, Arena, Rusty, Unruly, Jazz, Brushes, Naked, Vintage,
Frankensnare, The Hat With The Phat and Gogodze Phu Vol I) in open SFZ
format. This thank-you is in addition to the per-kit/author credits below.
Summary:

**CC BY 4.0 — attribution required**
(https://creativecommons.org/licenses/by/4.0/)

- Studio Kit: **DRSKit** by the DrumGizmo team, kit lent by Jes Eiler
  (DRSDrums); SFZ port by kinwie.
- Arena Kit: **MuldjordKit** by Lars Muldjord / the DrumGizmo team; SFZ port
  by kinwie.
- Metal Kit: **CrocellKit** by the DrumGizmo team — kit of Andreas (Crocell),
  microphones by Jacob Olsen (JBOSound), sampled by Lars Muldjord.
  [PENDING: confirm spellings/roles in the final download.]
- Extreme Kit: **The Aasimonster** by the DrumGizmo team (kit of the band DIE
  / Execution Room). The trigger-module sample channel and the original
  package's trigger channels were omitted.
- Naked Kit: **Naked Drums** by Wilkinson Audio; SFZ version by kinwie.
- Garage Kit: **ShittyKit** by Herr Doktor Sardonicus [PENDING: confirm
  credit form]. [PENDING: the author's extra requests beyond CC BY —
  Gabriel's decision before any redistribution.]
- Object percussion: **Sommerhack 2016 Kit** by DrumGizmo.org.

> **Drum samples provided by DrumGizmo.org.** If you release music made with
> the DrumGizmo kits and there are album credits, please include that line in
> the credits.

**CC0 1.0 — voluntary credit** (the licence does not require attribution;
https://creativecommons.org/publicdomain/zero/1.0/)

- Rusty Kit: **Big Rusty Drums** — Karoryfer Samples
- Unruly Kit: **Unruly Drums** — Karoryfer Samples
- Jazz Kit: **Virtuosity Drums** — Versilian Studios LLC and Karoryfer
  Lecolds, performed by Austin McMahon
- Brushes Kit: **Swirly Drums** — Karoryfer Samples
- Vintage Kit: **Gogodze Phu Vol II** — Karoryfer Samples [PENDING: borrowed
  cymbals, to be decided and credited]
- Snare library: **Frankensnare** — Karoryfer Samples
- Hi-hat library: **The Hat With The Phat** — Karoryfer Samples
- Percussion: **Gogodze Phu Vol I** — Karoryfer Samples; **VCSL** —
  Versilian Studios LLC; **FreePats World Percussion** — Xavimart, Gonzalo
  and Roberto (claves/conga from VCSL)

Part of the Brazilian percussion is OpenDrums' own synthesis, with no
third-party samples. Creative Commons material is provided "as is", without
warranty from the licensors. [PENDING: OpenDrums' own licence — code,
presets, grooves, synthesis and art — Gabriel's decision.]

## Support the project (Donate)

If OpenDrums helped you make music, consider supporting development — every
contribution helps keep Yaguareté Audio plugins free. The **Donate** button in
the top bar opens the options: **Pix** (Brazil) and **Revolut** (outside
Brazil). [QR Pix e link Revolut na página de download, seção #apoio]

## Honest caveats

- **Draft**: this manual was written before the first release. Everything
  marked [PENDING] — links, version, sizes, formats, MIDI map, preset scheme,
  final controls — only becomes a promise once confirmed in the product. A
  real screenshot replaces each placeholder; a mockup is never presented as
  the plugin.
- **Size**: the sample library is large by nature (multi-mic kits with real
  layers). Final installer size and installed footprint will only be
  announced with the conversion numbers in hand.
- **Unsigned installers**: Windows (SmartScreen) and macOS (Gatekeeper, no
  notarization) may warn on first launch, as explained under installation
  [PENDING: confirm at release].
- **Name and maker**: the product is called **OpenDrums**, by **Yaguareté
  Audio**. The Mixer console follows the visual language of classic
  large-format analog consoles, with no logo or endorsement from any maker.
- **Licences**: no sample redistribution happens before the NOTICE licence
  confirmations are closed (incl. the Garage Kit author's extra requests and
  using only the current CC0 releases of libraries that once carried another
  licence).


## Downloads and kits (Bleed C)

The sample packs **do not live in this repository** (they are gigabytes):
they are per-kit selectable downloads, published as release assets. The
main installer ships the plugin + **Studio Kit without bleed** included
(≈331 MB); each extra kit has a `-sem-bleed` package (default) and, when
the source has microphone bleed, an opt-in `-com-bleed` package. Main
installer names: `OpenDrums-Windows-Installer.exe`, `OpenDrums-macOS.pkg`
and `OpenDrums-Linux.deb` (+ `.dmg`/portable tar). Download page:
https://gabrielmirandafigueiredo.github.io/OpenDrums/
[PENDING: live links at the first release.]

## Building from source

Requires CMake ≥ 3.22, a C++17 compiler and Python 3 (decodes the
versioned `.b64` assets — images, font, MIDI and the groove library —
into the build folder; Mr. M pattern). JUCE 8.0.9 is fetched at configure
time, or point `-DOPENDRUMS_JUCE_DIR=<folder>` at a local copy.

```sh
cmake -S processor -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target OpenDrums_VST3 OpenDrums_Standalone
# macOS: add the OpenDrums_AU target
```

Layout: `motor/` (JUCE-free C++ core), `processor/` (JUCE plugin),
`interface/` (editor), `mixer/`, `grooves/` (18 grooves + the 864-variant
library in `biblioteca.tar.gz.b64`), `presets/` (JSON), `conversao/`
(scripts that build the packs from the sources), `instaladores/` +
`.github/workflows/` (Windows Inno, Linux .deb+tar, macOS .pkg+.dmg,
release on `v*` tags) and `docs/` (download page). Without the packs the
plugin builds and opens but has no kit to play: packs come from the
release assets or a local conversion (`conversao/`).

## Licence

Third-party samples: see [NOTICE.md](NOTICE.md) (CC BY 4.0 with required
attribution and CC0 with voluntary credit; thanks to SFZ Instruments and
the SFZ community). Licence for OpenDrums' own code/presets/grooves/art:
**[licence to be defined by the author]** — there is no `LICENSE` file in
this repository yet.

---

*This manual in: [Português](README.md) · English (this file) ·
[Español](README.es.md) [PENDING: confirm final file names].*
