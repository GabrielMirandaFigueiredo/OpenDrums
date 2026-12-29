#!/usr/bin/env python3
"""Escrita de pack OpenDrums (formato studio-kit) p/ kits da VERA.
Estrutura de entrada (montada à mão por kit, sem mapeamento automático):
pieces: [{id,family,label,diameter_in,depth_in,finish_id,close_mics_source,
  slot:{id,family,strip,choke_group}|None, extra:{...metadados},
  articulations:[{id,source_ref,openness?,extra?,
    layers:[{vel_min,vel_max,takes:[{source_ref,stems:[
      {role,name,mic_layer,bus,optional,sources:[Path,...]}]}]}]}]}]
Regras: sem normalização/EQ/resample/trim; SR/bps nativos; mono FLAC da
fonte copiado bit a bit; WAV->FLAC lossless; 2 mono->estéreo lossless
verificado; stem mais curto que o take é completado com silêncio no fim
(padding registrado, nunca truncado) p/ alinhamento do motor.
Medição por stem: pico/RMS/DC/silêncios decodificando via ffmpeg (canais
nativos; pico = maior canal). Cache de medições em conversao/kits/vera/.
"""
import hashlib, json, math, shutil, subprocess, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

CACHE = Path(__file__).with_name(".medicoes-vera.json")

def flac_streaminfo(path):
    with open(path,"rb") as f: head=f.read(42)
    if head[:4]!=b"fLaC": raise ValueError(f"não é FLAC: {path}")
    si=head[8:42]
    sr=(si[10]<<12)|(si[11]<<4)|(si[12]>>4)
    ch=((si[12]>>1)&0x7)+1
    bps=(((si[12]&0x1)<<4)|(si[13]>>4))+1
    frames=int.from_bytes(si[14:18],"big")&((1<<36)-1)
    return {"sample_rate":sr,"channels":ch,"bit_depth":bps,"frames":frames}

def probe(path):
    if str(path).lower().endswith(".flac"):
        return flac_streaminfo(path)
    out=subprocess.run(["ffprobe","-v","error","-select_streams","a:0",
        "-show_entries","stream=sample_rate,channels,bits_per_sample,bits_per_raw_sample,duration_ts",
        "-of","json",str(path)],capture_output=True,text=True,check=True).stdout
    s=json.loads(out)["streams"][0]
    return {"sample_rate":int(s["sample_rate"]),"channels":int(s["channels"]),
            "bit_depth":int(s.get("bits_per_raw_sample") or s.get("bits_per_sample") or 0),
            "frames":int(s["duration_ts"])}

def measure(path):
    info=probe(path)
    raw=subprocess.run(["ffmpeg","-v","error","-i",str(path),"-f","f32le","-"],
                       capture_output=True,check=True).stdout
    a=np.frombuffer(raw,dtype="<f4").astype(np.float64)
    ch=info["channels"]
    frames=len(a)//ch
    a=a[:frames*ch].reshape(frames,ch)
    if frames==0:
        return {**info,"frames":0,"peak_dbfs":None,"rms_dbfs":None,"dc":0.0,
                "lead_silence_ms":None,"tail_silence_ms":None,"empty":True}
    peak=float(np.max(np.abs(a)))
    rms=float(np.sqrt(np.mean(a*a)))
    env=np.max(np.abs(a),axis=1)
    above=np.flatnonzero(env>10**(-60/20))
    first=int(above[0]) if len(above) else frames
    last=int(above[-1]) if len(above) else -1
    sr=info["sample_rate"]
    return {**info,"frames":int(frames),
        "peak_dbfs":round(20*math.log10(peak),2) if peak>0 else None,
        "rms_dbfs":round(10*math.log10(rms*rms),2) if rms>0 else None,
        "dc":round(float(np.mean(a)),6),
        "lead_silence_ms":round(1000*first/sr,2),
        "tail_silence_ms":round(1000*(frames-1-last)/sr,2) if last>=0 else round(1000*frames/sr,2),
        "empty":peak==0.0}

def _measure_job(p): return p, measure(p)

def measure_all(paths, jobs=2):
    cache=json.loads(CACHE.read_text()) if CACHE.exists() else {}
    def key(p):
        st=Path(p).stat(); return f"{p}|{st.st_size}|{int(st.st_mtime)}"
    todo=[p for p in paths if key(p) not in cache]
    print(f"medindo {len(todo)} de {len(paths)} arquivos-fonte ({len(paths)-len(todo)} do cache), jobs={jobs}",flush=True)
    if todo:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            for p,m in ex.map(_measure_job,todo,chunksize=16):
                cache[key(p)]=m
        CACHE.write_text(json.dumps(cache))
    return {p:cache[key(p)] for p in paths}

def pcm_md5(path, channels=None):
    cmd=["ffmpeg","-v","error","-i",str(path),"-f","s32le"]
    if channels: cmd+=["-ac",str(channels)]
    cmd+=["-"]
    raw=subprocess.run(cmd,capture_output=True,check=True).stdout
    return hashlib.md5(raw).hexdigest()

def _write_job(job):
    kind,srcs,dest,pad_frames,sr = job
    dest=Path(dest)
    if kind=="copy":
        shutil.copyfile(srcs[0],dest); return (str(dest),None)
    if kind=="convert":  # WAV/outro -> FLAC lossless, sem resample
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(srcs[0]),
                        "-c:a","flac","-compression_level","8",str(dest)],check=True)
        return (str(dest),pcm_md5(srcs[0])==pcm_md5(dest))
    if kind=="join":  # 2 mono -> estéreo
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(srcs[0]),"-i",str(srcs[1]),
            "-filter_complex","[0:a][1:a]join=inputs=2:channel_layout=stereo[a]",
            "-map","[a]","-c:a","flac","-compression_level","8",str(dest)],check=True)
        import array
        def raw(p):
            return subprocess.run(["ffmpeg","-v","error","-i",str(p),"-f","s32le","-ac","1","-"],
                                  capture_output=True,check=True).stdout
        la=array.array("i"); la.frombytes(raw(srcs[0]))
        ra=array.array("i"); ra.frombytes(raw(srcs[1]))
        inter=array.array("i",bytes(8*len(la))); inter[0::2]=la; inter[1::2]=ra
        return (str(dest),hashlib.md5(inter.tobytes()).hexdigest()==pcm_md5(dest))
    if kind in ("pad","joinpad","convertpad"):
        # completa com silêncio no fim até pad_frames (ataque/alinhamento intactos)
        if kind=="joinpad":
            inp=["-i",str(srcs[0]),"-i",str(srcs[1])]
            fc=f"[0:a][1:a]join=inputs=2:channel_layout=stereo[j];[j]apad=whole_dur={pad_frames/sr}[a]"
        else:
            inp=["-i",str(srcs[0])]
            fc=f"[0:a]apad=whole_dur={pad_frames/sr}[a]"
        subprocess.run(["ffmpeg","-v","error","-y",*inp,"-filter_complex",fc,
            "-map","[a]","-c:a","flac","-compression_level","8",str(dest)],check=True)
        info=flac_streaminfo(dest)
        return (str(dest),info["frames"]==pad_frames)
    raise ValueError(kind)

def write_pack(cfg, pieces, out_dir, jobs=2):
    """cfg: id,name,source{...},license_text,notice_text,empty_slots,extra_kit{...}"""
    t0=time.time(); out=Path(out_dir)
    # coleta fontes únicas + valida estrutura
    srcs=set(); counts={"pieces":0,"articulations":0,"layers":0,"takes":0,"stems":0}
    for piece in pieces:
        counts["pieces"]+=1
        for art in piece["articulations"]:
            counts["articulations"]+=1
            expect=1
            for layer in art["layers"]:
                counts["layers"]+=1
                assert layer["vel_min"]==expect, f"{piece['id']}/{art['id']} buraco vel {layer['vel_min']}!={expect}"
                expect=layer["vel_max"]+1
                assert layer["takes"], f"{piece['id']}/{art['id']} camada sem take"
                for take in layer["takes"]:
                    counts["takes"]+=1
                    assert 1<=len(take["stems"])<=16, f"{piece['id']}/{art['id']} stems={len(take['stems'])}"
                    roles=[s["role"] for s in take["stems"]]
                    assert roles.count("overhead")<=1 and roles.count("room")<=1
                    for s in take["stems"]:
                        counts["stems"]+=1
                        for f in s["sources"]:
                            assert Path(f).exists(), f"fonte faltando {f}"
                            srcs.add(str(f))
            assert expect==128, f"{piece['id']}/{art['id']} termina {expect-1}"
    measured=measure_all(sorted(srcs),jobs=jobs)
    srs={m["sample_rate"] for m in measured.values()}
    assert len(srs)==1, f"SR misturados {srs}"
    sr=srs.pop(); bps=sorted({m["bit_depth"] for m in measured.values()})
    # plano de escrita
    if out.exists(): shutil.rmtree(out)
    (out/"audio").mkdir(parents=True)
    jobs_list=[]; size_by_role={}; frames_by_role={}; padded=[]; empty_stems=[]
    pieces_json=[]; slots_json=[]
    for piece in pieces:
        arts_json=[]
        for art in piece["articulations"]:
            layers_json=[]
            for layer in art["layers"]:
                takes_json=[]
                for ti,take in enumerate(layer["takes"],1):
                    # frames do take = max dos stems (padding nos mais curtos)
                    stem_frames=[]
                    for s in take["stems"]:
                        ms=[measured[str(f)] for f in s["sources"]]
                        assert len({m["frames"] for m in ms})==1, f"fontes do stem divergem {s}"
                        stem_frames.append(ms[0]["frames"])
                    take_frames=max(stem_frames)
                    base=(f"{piece['id']}-{art['id']}-v{layer['vel_min']:03d}-"
                          f"{layer['vel_max']:03d}-t{ti:02d}")
                    stems_json=[]
                    for s,fr in zip(take["stems"],stem_frames):
                        dest_rel=f"audio/{base}-{s['role']}-{s['name']}.flac"
                        dest=out/dest_rel
                        src_list=[str(f) for f in s["sources"]]
                        is_flac=all(f.lower().endswith(".flac") for f in src_list)
                        if fr<take_frames:
                            kind="joinpad" if len(src_list)==2 else ("pad" if is_flac else "convertpad")
                            padded.append({"file":dest_rel,"from_frames":fr,"to_frames":take_frames})
                        elif len(src_list)==2:
                            kind="join"
                        elif is_flac:
                            kind="copy"
                        else:
                            kind="convert"
                        jobs_list.append((kind,src_list,str(dest),take_frames,sr))
                        m=measured[src_list[0]]
                        if len(src_list)==2:
                            m2=measured[src_list[1]]
                            peak=max(x for x in [m["peak_dbfs"],m2["peak_dbfs"]] if x is not None)
                            # rms combinado dos dois canais
                            rms=round(10*math.log10((10**(m["rms_dbfs"]/10)+10**(m2["rms_dbfs"]/10))/2),2)
                            entry_m={"peak_dbfs":peak,"rms_dbfs":rms,"dc":round((m["dc"]+m2["dc"])/2,6),
                                     "lead_silence_ms":min(m["lead_silence_ms"],m2["lead_silence_ms"]),
                                     "tail_silence_ms":min(m["tail_silence_ms"],m2["tail_silence_ms"])}
                            channels=2
                        else:
                            entry_m={k:m[k] for k in ("peak_dbfs","rms_dbfs","dc","lead_silence_ms","tail_silence_ms")}
                            channels=m["channels"]
                        if m["empty"]: empty_stems.append(dest_rel)
                        entry={"role":s["role"],"name":s["name"],"file":dest_rel,
                               "channels":channels,"frames":take_frames,"gain_db":0.0,
                               **entry_m,
                               "source_files":s.get("source_files_rel") or src_list,
                               "bytes":0}
                        for k in ("mic_layer","bus","optional","default_enabled","source_mic","source_trim_db"):
                            if k in s: entry[k]=s[k]
                        if fr<take_frames: entry["padded_silence_frames"]=take_frames-fr
                        stems_json.append(entry)
                        frames_by_role[s["role"]]=frames_by_role.get(s["role"],0)+take_frames*channels
                    takes_json.append({"source_ref":take.get("source_ref"),"stems":stems_json})
                layers_json.append({"vel_min":layer["vel_min"],"vel_max":layer["vel_max"],"takes":takes_json})
            art_json={"id":art["id"],"source_ref":art.get("source_ref"),"layers":layers_json}
            if art.get("openness") is not None: art_json["openness"]=art["openness"]
            if art.get("extra"): art_json.update(art["extra"])
            arts_json.append(art_json)
        pj={"id":piece["id"],"family":piece["family"],"label":piece["label"],
            "diameter_in":piece.get("diameter_in"),"depth_in":piece.get("depth_in"),
            "finish_id":piece.get("finish_id"),"gain_db":0.0,
            "close_mics_source":piece.get("close_mics_source",[]),
            "articulations":arts_json}
        if piece.get("extra"): pj.update(piece["extra"])
        pieces_json.append(pj)
        if piece.get("slot"):
            slots_json.append({**piece["slot"],"piece_id":piece["id"]})
    print(f"escrevendo {len(jobs_list)} stems em {out} (jobs={jobs})...",flush=True)
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        results=list(ex.map(_write_job,jobs_list,chunksize=8))
    bad=[r for r in results if r[1] is False]
    assert not bad, f"lossless/padding falhou: {bad[:5]}"
    # bytes por stem/role
    for pj in pieces_json:
        for art in pj["articulations"]:
            for layer in art["layers"]:
                for take in layer["takes"]:
                    for s in take["stems"]:
                        s["bytes"]=(out/s["file"]).stat().st_size
                        size_by_role[s["role"]]=size_by_role.get(s["role"],0)+s["bytes"]
    kit={"schema_version":1,"id":cfg["id"],"name":cfg["name"],"source":cfg["source"],
         "sample_rate":sr,"bit_depth":bps,
         "includes_bleed_stems":any(s["role"]=="bleed" for pj in pieces_json
             for a in pj["articulations"] for l in a["layers"] for t in l["takes"] for s in t["stems"]),
         "slots":slots_json,"empty_slots":cfg.get("empty_slots",[]),
         "pieces":pieces_json,"counts":counts}
    if cfg.get("extra_kit"): kit.update(cfg["extra_kit"])
    (out/"kit.json").write_text(json.dumps(kit,indent=1,ensure_ascii=False))
    (out/"LICENSE.txt").write_text(cfg["license_text"])
    (out/"NOTICE.txt").write_text(cfg["notice_text"])
    lines=[]
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name!="manifest.sha256":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}")
    (out/"manifest.sha256").write_text("\n".join(lines)+"\n")
    pack_bytes=sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    ram=sum(frames_by_role.values())*4
    ram_nb=sum(v for k,v in frames_by_role.items() if k!="bleed")*4
    report={"kit":cfg["id"],"source_commit":cfg["source"].get("commit"),
        "pack_bytes":pack_bytes,"pack_bytes_por_role":size_by_role,
        "pack_bytes_sem_bleed":pack_bytes-size_by_role.get("bleed",0),
        "ram_float32_bytes":ram,"ram_float32_sem_bleed_bytes":ram_nb,
        "ram_int16_bytes":ram//2,"ram_int16_sem_bleed_bytes":ram_nb//2,
        "sample_rate":sr,"bit_depth":bps,"counts":counts,
        "empty_slots":cfg.get("empty_slots",[]),
        "stems_padded_silence":len(padded),"padded_detail":padded[:20],
        "empty_stems":empty_stems,
        "tempo_conversao_s":round(time.time()-t0,1),
        "includes_bleed":kit["includes_bleed_stems"]}
    (out/"relatorio-conversao.json").write_text(json.dumps(report,indent=1,ensure_ascii=False))
    print(json.dumps(report,indent=1,ensure_ascii=False))
    return report

def make_sem_bleed(pack_dir, out_dir):
    """Variante sem stems bleed: hardlinks locais p/ áudio (declarado),
    kit.json filtrado, manifest próprio. Instalador deve materializar."""
    import os
    pack,out=Path(pack_dir),Path(out_dir)
    if out.exists(): shutil.rmtree(out)
    (out/"audio").mkdir(parents=True)
    kit=json.loads((pack/"kit.json").read_text())
    kit["id"]=kit["id"]+"-sem-bleed"; kit["includes_bleed_stems"]=False
    counts={"pieces":0,"articulations":0,"layers":0,"takes":0,"stems":0}
    for piece in kit["pieces"]:
        counts["pieces"]+=1
        for art in piece["articulations"]:
            counts["articulations"]+=1
            for layer in art["layers"]:
                counts["layers"]+=1
                for take in layer["takes"]:
                    counts["takes"]+=1
                    take["stems"]=[s for s in take["stems"] if s["role"]!="bleed"]
                    counts["stems"]+=len(take["stems"])
                    for s in take["stems"]:
                        dst=out/s["file"]
                        if not dst.exists(): os.link(pack/s["file"],dst)
    kit["counts"]=counts
    (out/"kit.json").write_text(json.dumps(kit,indent=1,ensure_ascii=False))
    for name in ("LICENSE.txt","NOTICE.txt"):
        shutil.copyfile(pack/name,out/name)
    lines=[]
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name!="manifest.sha256":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}")
    (out/"manifest.sha256").write_text("\n".join(lines)+"\n")
    rep=json.loads((pack/"relatorio-conversao.json").read_text())
    rep2=dict(rep); rep2["kit"]=kit["id"]; rep2["includes_bleed"]=False
    rep2["counts"]=counts
    rep2["pack_bytes"]=sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    rep2["hardlinks_locais_audio"]=True
    rep2["nota"]="audio/ sao hardlinks locais p/ o pack com bleed; materializar ao empacotar"
    (out/"relatorio-conversao.json").write_text(json.dumps(rep2,indent=1,ensure_ascii=False))
    return rep2
