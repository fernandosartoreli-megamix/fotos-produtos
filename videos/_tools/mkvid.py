# Smart Skill de Video Megamix - montagem (anuncio 1:1, feed Shopee 9:16, TikTok 9:16)
# uso: python3 mkvid.py cfg.json   (ver exemplo no final do arquivo)
import json, subprocess, sys, os, wave
import numpy as np
from PIL import Image, ImageFilter
cfg = json.load(open(sys.argv[1]))
S = cfg['sku']; W = cfg['work']; os.makedirs(W, exist_ok=True)
FPS = 30
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
def run(c): subprocess.run(c, check=True)
def ts(t):
    h=int(t//3600); m=int(t%3600//60); s=t%60; return f"{h}:{m:02d}:{s:05.2f}"

def music(d, out):
    sr=44100; t=np.arange(int(sr*d))/sr; beat=60/112; m=np.zeros_like(t)
    chords=[[60,64,67],[57,60,64],[65,69,72],[67,71,74]]; bar=beat*4
    for i in range(int(d/bar)+1):
        c=chords[i%4]; s=int(i*bar*sr); e=min(len(m),int((i+1)*bar*sr)); tt=np.arange(e-s)/sr
        for st in range(8):
            ps=int(st*beat/2*sr)
            if ps>=len(tt): break
            seg=tt[ps:]-tt[ps]; m[s+ps:e]+=0.12*np.sin(2*np.pi*440*2**((c[st%3]+12-69)/12)*seg)*np.exp(-seg*6)
        for nn in c: m[s:e]+=0.05*np.sin(2*np.pi*440*2**((nn-81)/12)*tt)
    for i in range(int(d/beat)+1):
        s=int(i*beat*sr); n=int(0.2*sr); tt=np.arange(n)/sr; e=min(len(m),s+n)
        m[s:e]+=0.5*(np.sin(2*np.pi*(50+70*np.exp(-tt*25))*tt)*np.exp(-tt*10))[:e-s]
    m=m/np.max(np.abs(m))*0.9; fl=int(sr*1.2); m[-fl:]*=np.linspace(1,0,fl)
    w=wave.open(out,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((m*32767).astype(np.int16).tobytes()); w.close()

def bgframe(img, Wd, Ht, out):
    im=Image.open(img).convert('RGB')
    bg=im.resize((Ht,Ht)).crop(((Ht-Wd)//2,0,(Ht+Wd)//2,Ht)).resize((Wd//4,Ht//4)).filter(ImageFilter.GaussianBlur(6)).resize((Wd,Ht))
    bg=Image.blend(bg,Image.new('RGB',bg.size,(0,0,0)),0.3); bg.save(out)

def ass(path, Wd, Ht, caps, bans, capsize, capmv, box=False):
    hdr=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {Wd}
PlayResY: {Ht}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,{capsize},&H00FFFFFF,&H00FFFFFF,{'&H38000000' if box else '&H00000000'},&H80000000,1,0,0,0,100,100,0,0,{3 if box else 1},{14 if box else 7},{0 if box else 2},2,50,50,{capmv},1
Style: Red,Inter ExtraBold,68,&H00FFFFFF,&H00FFFFFF,&H002A2AD8,&H002A2AD8,1,0,0,0,100,100,0,0,3,22,0,8,60,60,150,1
Style: Blue,Inter ExtraBold,68,&H00FFFFFF,&H00FFFFFF,&H00A0581E,&H00A0581E,1,0,0,0,100,100,0,0,3,22,0,8,60,60,150,1
Style: Orange,Inter ExtraBold,68,&H00FFFFFF,&H00FFFFFF,&H00105AEE,&H00105AEE,1,0,0,0,100,100,0,0,3,22,0,8,60,60,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    L=[]
    for a,b,sty,tx in bans: L.append(f"Dialogue: 0,{ts(a)},{ts(b)},{sty},,0,0,0,,{{\\fad(120,0)}}{tx}")
    for a,b,tx in caps: L.append(f"Dialogue: 1,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\fscx90\\fscy90\\t(0,120,\\fscx100\\fscy100)}}{tx}")
    open(path,'w').write(hdr+"\n".join(L)+"\n")

def build(kind):
    vert = kind!='anuncio'
    Wd,Ht = (1080,1920) if vert else (1080,1080)
    voice=cfg['voice']; vd=dur(voice)
    cta = cfg.get('cta_'+kind); cd = dur(cta) if cta else 0
    cta_start = vd+0.25
    end = (cta_start+cd+0.9) if cta else vd+cfg.get('tail',1.6)
    clip=cfg['clip']; cl=min(cfg.get('clip_max',10.0),dur(clip))
    # photo scenes after clip: list of (img, until)
    p_until = vd if cta else vd
    mid=(cl+p_until)/2
    scenes=[(cfg['photos'][0],cl,mid),(cfg['photos'][1],mid,p_until),(cfg['cover'],p_until,end)]
    if (vert and cfg.get('modelo')=='7255') or p_until-cl<2:  # feed: cena do Gemini + cartao final, sem fotos no meio
        scenes=[(cfg['cover'],cl,end)]
    parts=[]
    # clip part
    cp=f"{W}/{kind}_p0.mp4"
    vf = "scale=1080:1920:flags=lanczos" if vert else f"crop=720:720:0:{cfg.get('crop_y',280)},scale=1080:1080:flags=lanczos"
    run(['ffmpeg','-v','error','-y','-t',str(cl),'-i',clip,'-vf',vf+f",fps={FPS},format=yuv420p",'-an','-c:v','libx264','-preset','veryfast','-crf','18',cp]); parts.append(cp)
    for k,(img,a,b) in enumerate(scenes,1):
        d=b-a; n=int(round(d*FPS)); o=f"{W}/{kind}_p{k}.mp4"
        zp=f"scale=2160:2160,zoompan=z='min(zoom+0.0007,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1080:fps={FPS}"
        if vert:
            bgp=f"{W}/{kind}_bg{k}.png"; bgframe(img,Wd,Ht,bgp)
            fc=f"[1:v]{zp}[fg];[0:v][fg]overlay=0:420,format=yuv420p"
            run(['ffmpeg','-v','error','-y','-loop','1','-t',f"{d:.3f}",'-i',bgp,'-i',img,'-filter_complex',fc,'-frames:v',str(n),'-r',str(FPS),'-c:v','libx264','-preset','veryfast','-crf','18',o])
        else:
            run(['ffmpeg','-v','error','-y','-i',img,'-vf',zp+",format=yuv420p",'-frames:v',str(n),'-r',str(FPS),'-c:v','libx264','-preset','veryfast','-crf','18',o])
        parts.append(o)
    lst=f"{W}/{kind}_list.txt"; open(lst,'w').write("".join(f"file '{p}'\n" for p in parts))
    raw=f"{W}/{kind}_raw.mp4"; run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',lst,'-c','copy',raw])
    # subtitles
    caps=[tuple(c) for c in cfg['caps']]
    bans=[tuple(b) for b in cfg['banners']]
    if cta:
        caps.append((cta_start,end,cfg['cta_text_'+kind]))
        bans=[(a,min(b,cta_start),s,t) for a,b,s,t in bans]
        bans.append((cta_start,end,'Orange',cfg['cta_banner_'+kind]))
    else:
        bans=[]   # 1:1: sem faixa no topo (cobre rosto/cabecalho da foto)
    bans=[(a,(end if b>=vd-0.01 and cta is None and False else b),s,t) for a,b,s,t in bans]
    ap=f"{W}/{kind}.ass"; ass(ap,Wd,Ht,caps,bans,74 if vert else 54, 250 if vert else 50, box=not vert)
    # audio
    mus=f"{W}/music_{kind}.wav"; music(end,mus)
    ins=['-i',raw,'-i',voice,'-i',clip,'-i',mus]
    fa=f"[1:a]adelay=0|0,apad[v];[2:a]atrim=0:{cl},volume={cfg.get('amb',0.35)},apad[amb];[3:a]volume={cfg.get('mus',0.12)}[m]"
    mix="[v][amb][m]"; nin=3
    if cta and cfg.get('cta_audio',True):
        ins+=['-i',cta]; ms=int(cta_start*1000)
        fa+=f";[4:a]adelay={ms}|{ms},apad[c]"; mix+="[c]"; nin=4
    fa+=f";{mix}amix=inputs={nin}:duration=longest:normalize=0,atrim=0:{end:.3f},afade=t=out:st={end-0.6:.3f}:d=0.6[a]"
    out=f"{cfg['out']}/{S}_video_{ {'anuncio':'anuncio_1x1','shopee':'feed_shopee','tiktok':'tiktok'}[kind] }.mp4"
    run(['ffmpeg','-v','error','-y',*ins,'-filter_complex',fa+f";[0:v]ass={ap}[vv]",'-map','[vv]','-map','[a]','-t',f"{end:.3f}",'-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',out])
    print(out, f"{end:.1f}s", os.path.getsize(out)//1024, 'KB')

for k in cfg.get('kinds',['anuncio','shopee','tiktok']): build(k)
