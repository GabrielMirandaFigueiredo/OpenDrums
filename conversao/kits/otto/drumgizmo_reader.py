#!/usr/bin/env python3
"""Leitor reutilizável de kits DrumGizmo (XML + WAV multicanal).

Usado por OTTO na conversão Metal (CrocellKit) e Garage (ShittyKit);
documentado para reuso no Extreme (Aasimonster2) — ver relatorios.

Formatos suportados (ambos lidos como texto/XML; nada baixado é executado):
- Kit XML: <drumkit name=...><channels><channel name=.../></channels>
  <instruments><instrument name=... file="Nome.xml"/></instruments></drumkit>
  (alguns kits antigos chamam o arquivo de outra forma; ver find_kit_xml)
- Instrumento NOVO (DGEdit/2.0, ex. CrocellKit, Aasimonster2):
  <instrument name=... version="2.0"><samples>
    <sample name=... power="0.0123">
      <audiofile channel="AmbLeft" file="samples/KDrumR/1.wav"/> ...
    </sample></samples></instrument>
  Sem grupos de velocity: a camada sai do agrupamento por `power`
  (ver cluster_by_power no conversor; decisão registrada no relatório).
- Instrumento ANTIGO (ex. ShittyKit): idem, mas com
  <velocities><velocity lower="0" upper="0.25">
    <sampleref name=... probability="1"/></velocity>...</velocities>
  grupos fixos de velocity (lower/upper em 0..1).

Estrutura devolvida por read_kit(root, kit_xml):
{
  "name": str, "channels": [nomes na ordem do kit XML],
  "instruments": {nome: {
      "file": caminho relativo do XML do instrumento,
      "samples": [{"name":..., "power": float|None,
                   "audiofiles": {canal: caminho_relativo}}],
      "velocity_groups": [{"lower":float,"upper":float,
                           "samplerefs":[nomes]}]  # [] no formato novo
  }}
}
Caminhos de audiofile são relativos à pasta do XML do instrumento
(convenção DrumGizmo); read_kit devolve também "instrument_dir".
A ordem dos canais DENTRO do WAV multicanal vem do atributo
filechannel (1-based) de cada <audiofile> no formato novo (no
CrocellKit é alfabética por nome de canal, NÃO a ordem do kit XML);
no formato antigo, sem filechannel, vale a ordem dos <audiofile>.
O kit XML também traz <channelmap main="true"> por instrumento:
canais principais (close próprio + overhead/room); os outros close
são bleed — é a definição de bleed control da própria fonte. Para o Extreme: excluir canais de trigger/DM5 no
mapeamento (não são microfones), como manda o inventário §8.
"""
import xml.etree.ElementTree as ET
from pathlib import Path


def _parse(path):
    return ET.parse(path).getroot()


def find_kit_xml(root):
    """Acha o XML do kit: o que tem <channels> e <instruments>."""
    root = Path(root)
    cands = []
    for p in sorted(root.rglob("*.xml")):
        try:
            r = _parse(p)
        except ET.ParseError:
            continue
        if r.tag == "drumkit" and r.find("channels") is not None \
                and r.find("instruments") is not None:
            cands.append(p)
    if not cands:
        raise FileNotFoundError(f"nenhum drumkit XML em {root}")
    # prefere o mais raso / com 'full' no nome (kits trazem variantes)
    cands.sort(key=lambda p: (len(p.parts), "full" not in p.name.lower(),
                              p.name))
    return cands, cands[0]


def read_instrument(path):
    r = _parse(path)
    samples = []
    for s in r.iter("sample"):
        afs = {}
        order = []
        for af in s.iter("audiofile"):
            ch = af.get("channel")
            # filechannel (1-based) = canal dentro do WAV multicanal;
            # ausente no formato antigo (ordem dos audiofile = ordem no WAV)
            fc = af.get("filechannel")
            afs[ch] = {"file": af.get("file"),
                       "filechannel": int(fc) if fc else None}
            order.append(ch)
        samples.append({
            "name": s.get("name"),
            "power": float(s.get("power")) if s.get("power") else None,
            "audiofiles": afs,
            "channel_order": order,
        })
    groups = []
    vels = r.find("velocities")
    if vels is not None:
        for v in vels.iter("velocity"):
            groups.append({
                "lower": float(v.get("lower", 0)),
                "upper": float(v.get("upper", 1)),
                "samplerefs": [sr.get("name") for sr in v.iter("sampleref")],
            })
    return {"name": r.get("name"), "version": r.get("version"),
            "samples": samples, "velocity_groups": groups}


def read_kit(root, kit_xml=None):
    root = Path(root)
    if kit_xml is None:
        _, kit_xml = find_kit_xml(root)
    kit_xml = Path(kit_xml)
    r = _parse(kit_xml)
    channels = [c.get("name") for c in r.find("channels").iter("channel")]
    instruments = {}
    for inst in r.find("instruments").iter("instrument"):
        rel = inst.get("file")
        ipath = (kit_xml.parent / rel)
        data = read_instrument(ipath)
        # channelmap main="true": canais principais do instrumento
        # (bleed control da fonte; os demais close são bleed)
        data["main_channels"] = [cm.get("in") for cm in inst.iter("channelmap")
                                 if cm.get("main") == "true"]
        data["channelmap"] = {cm.get("in"): cm.get("out")
                              for cm in inst.iter("channelmap")}
        data["file"] = str(ipath.relative_to(root)) if ipath.is_relative_to(root) else str(ipath)
        data["instrument_dir"] = str(ipath.parent)
        instruments[inst.get("name") or data["name"]] = data
    return {"name": r.get("name"), "kit_xml": str(kit_xml),
            "channels": channels, "instruments": instruments}
