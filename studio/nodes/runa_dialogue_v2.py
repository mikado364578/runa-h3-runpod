"""ComfyUI | RUNA H3, 24 fps. No file or network access."""
import torch
from comfy.nested_tensor import NestedTensor

def streams(x):
    pair=x["samples"]
    v,a=pair.tensors if hasattr(pair,"tensors") else pair.unbind()
    if v.ndim!=5 or a.ndim!=4 or v.shape[0]!=1 or a.shape[0]!=1:
        raise ValueError("RUNA requires a single H3 AV pair [B,C,T,H,W], [B,C,2,T].")
    if v.shape[2] <= 12 or v.shape[2]%5!=2 or a.shape[-1]<=65:
        raise ValueError("RUNA requires a complete H3 clip longer than 39 frames.")
    return v,a

class RunaDialogue39V2:
    CATEGORY="RUNA/H3"
    FUNCTION="prepare"
    RETURN_TYPES=("LATENT","STRING")
    RETURN_NAMES=("latent","start_mode")
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"latent":("LATENT",),"lock_audio":("BOOLEAN",{"default":False})},
                "optional":{"previous":("LATENT",)}}
    def prepare(self,latent,lock_audio,previous=None):
        v,a=streams(latent)
        out=latent.copy()
        out.pop("noise_mask",None)
        if previous is None and not lock_audio:
            print("[RUNA] Starter: native audio and video")
            return out,"generated"
        vm=torch.ones((1,1,*v.shape[2:]),device=v.device,dtype=torch.float32)
        am=torch.ones((1,1,*a.shape[2:]),device=a.device,dtype=torch.float32)
        if previous is not None:
            pv,pa=streams(previous)
            if pv.shape!=v.shape or pa.shape!=a.shape:
                raise ValueError("RUNA: keep all clip durations, dimensions and upscale factors identical.")
            # H3: 39 frames = 2 complete 17-frame runs + 5 frames.
            # 12 video tokens and 39/24 * 40 = 65 audio ticks.
            v=v.clone()
            v[:,:,:12]=pv[:,:,-12:].to(v)
            vm[:,:,:12]=0
            if not lock_audio:
                a=a.clone()
                a[...,:65]=pa[...,-65:].to(a)
                am[...,:65]=0
        if lock_audio:
            am.zero_()
        out["samples"]=NestedTensor((v,a))
        out["noise_mask"]=NestedTensor((vm,am))
        print("[RUNA] AV context frames:",39 if previous is not None else 0,"upscale audio lock:",lock_audio)
        return out,"generated"

import sys
import numpy as np

MODES=["Montage","Aperçu seul","Aperçus + montage"]
class RunaPanel39:
    CATEGORY="RUNA/H3"
    FUNCTION="settings"
    RETURN_TYPES=("RUNA_PLAN",)
    RETURN_NAMES=("plan",)
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{
            "clips":("INT",{"default":3,"min":1,"max":20}),
            "sortie":(MODES,),
            "apercu_numero":("INT",{"default":1,"min":1,"max":20}),
            "couleur":("BOOLEAN",{"default":False}),
            "intensite":("FLOAT",{"default":0.55,"min":0.,"max":1.,"step":0.05}),
            "retour_images":("INT",{"default":16,"min":6,"max":48})}}
    def settings(self,clips,sortie,apercu_numero,couleur,intensite,retour_images):
        if sortie==MODES[1] and apercu_numero>clips:
            raise ValueError("RUNA : le numéro de l’aperçu dépasse le nombre de clips.")
        return ((clips,sortie,apercu_numero,intensite if couleur else 0.,retour_images),)

def needed(plan):
    n,mode,idx,_,_=plan
    return [idx] if mode==MODES[1] else list(range(1,n+1))

# Rec.709 luma, luma spread, mean colour residual and chroma amplitude.
W=np.array([.2126,.7152,.0722],dtype=np.float32)
def measure(frame):
    rgb=frame[::8,::8,:3].detach().float().cpu().numpy()
    y=rgb@W
    c=rgb-y[...,None]
    return np.array([y.mean(),y.std(),*c.mean(axis=(0,1)),np.sqrt((c*c).mean())])

def estimate(left,right,strength):
    a=np.mean(left,axis=0); b=np.mean(right,axis=0)
    if not np.isfinite([a,b]).all() or abs(a[0]-b[0])>.09 or min(a[1],b[1])<.015:
        return None
    dy=np.clip(a[0]-b[0],-.018,.018)
    contrast=np.clip(a[1]/b[1]-1,-.04,.04)
    sat=np.clip(a[5]/max(.005,b[5])-1,-.05,.05) if b[5]>.005 else 0.
    tint=np.clip(a[2:5]-(1+sat)*b[2:5],-.008,.008)
    tint-=tint@W
    return float(b[0]),float(dy*strength),float(contrast*strength),float(sat*strength),tint*strength

def ramp(j,fade):
    # j=0 is the first frame outside the protected context.
    if j<0:return .45*(1+np.cos(np.pi*j/5))
    if j<3:return 1.
    return .5*(1+np.cos(np.pi*min(1.,(j-2)/(fade-2))))

def adjust(frame,coef,weight):
    if coef is None or weight<=0:return frame
    mid,dy,dc,ds,tint=coef
    x=frame[...,:3]
    y=(x*x.new_tensor(W)).sum(-1,keepdim=True)
    z=frame.clone()
    z[...,:3]=(x+float(weight)*(dy+dc*(y-mid)+ds*(x-y)+x.new_tensor(tint))).clamp(0,1)
    return z

def soften(source,cuts,strength,fade):
    it=iter(source); pos=0
    for cut in cuts:
        while pos<cut-5:
            yield next(it)
            pos+=1
        block=[next(it) for _ in range(10)]
        stats=[measure(f) for f in block]
        coef=estimate(stats[:5],stats[5:],strength)
        print("[RUNA V2] seam",cut,"luma adjustment",round(coef[1],5) if coef else "skipped")
        for j in range(-5,fade):
            f=block[j+5] if j<5 else next(it)
            yield adjust(f,coef,ramp(j,fade))
            pos+=1
        del block
    yield from it

def backend():
    import nodes
    cls=nodes.NODE_CLASS_MAPPINGS.get("MiniMaxH3StreamLiveExtensionAVToVHS")
    mod=sys.modules.get(getattr(cls,"__module__",""))
    names=("_assemble_av_audio","_generated_frame_generator","_OneShotFrameSequence","_run_vhs_h264","_pixel_frames")
    for candidate in (mod, getattr(getattr(cls,"stream_to_vhs",None),"__globals__",{})):
        obj=vars(candidate) if candidate is not None and not isinstance(candidate,dict) else candidate or {}
        if all(callable(obj.get(k)) for k in names):return obj
    raise RuntimeError("RUNA : version incompatible de ComfyUI-H3-Motion-Context-MultiRef (h3_streaming_vhs).")

class RunaExport39:
    CATEGORY="RUNA/H3"
    FUNCTION="render"
    RETURN_TYPES=()
    OUTPUT_NODE=True
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"plan":("RUNA_PLAN",),"video_vae":("VAE",),"audio_vae":("VAE",)},
                "optional":{f"clip_{i}":("LATENT",{"lazy":True}) for i in range(1,21)},
                "hidden":{"prompt":"PROMPT","extra_pnginfo":"EXTRA_PNGINFO","unique_id":"UNIQUE_ID"}}
    def check_lazy_status(self,plan,**kw):
        backend()
        return [f"clip_{i}" for i in needed(plan) if kw.get(f"clip_{i}") is None]
    def render(self,plan,video_vae,audio_vae,prompt=None,extra_pnginfo=None,unique_id=None,**kw):
        api=backend()
        n,mode,idx,strength,fade=plan
        clips={i:streams(kw[f"clip_{i}"]) for i in needed(plan)}
        previews=[]
        def encode(ids,prefix,power):
            import comfy.model_management as mm
            mm.throw_exception_if_processing_interrupted()
            av=[clips[i] for i in ids]
            videos=[p[0] for p in av]
            if any(x.shape!=videos[0].shape for x in videos):
                raise ValueError("RUNA : résolution ou durée différente entre les clips.")
            sizes=[api["_pixel_frames"](int(x.shape[2])) for x in videos]
            contexts=[0]+[39]*(len(ids)-1)
            total=sum(sizes)-sum(contexts)
            cuts=list(np.cumsum(np.subtract(sizes,contexts))[:-1])
            audio=api["_assemble_av_audio"](audio_vae,"generated",sizes[0],av[0][1],None,av[1:],sizes[1:],contexts[1:])
            def factory():
                raw=api["_generated_frame_generator"](video_vae,videos,sizes,contexts,39,"RUNA_V2")
                if power and cuts:
                    return soften(raw,cuts,power,min(fade,min(sizes)-45))
                return raw
            frames=api["_OneShotFrameSequence"](total,factory)
            print("[RUNA V2]",prefix,"frames",total,"seams",cuts,"strength",power)
            result=api["_run_vhs_h264"](frames,audio,prefix,"yuv420p",19,True,False,True,prompt,extra_pnginfo,unique_id)
            if isinstance(result,dict):
                ui=result.get("ui",{})
                previews.extend(ui.get("images") or [{key:g.get(key,"") for key in ("filename","subfolder","type")} for g in ui.get("gifs",[])])
        if mode!=MODES[0]:
            for i in needed(plan):
                encode([i],f"video/RUNA_V2/apercus/Clip_{i:02d}",0.)
        if mode!=MODES[1]:
            encode(list(range(1,n+1)),f"video/RUNA_V2/Montage_{n:02d}_"+("couleur" if strength and n>1 else "brut"),strength)
        return {"ui":{"images":previews,"animated":[True]},"result":()}

NODE_CLASS_MAPPINGS={"RunaDialogue39V2":RunaDialogue39V2,"RunaPanel39":RunaPanel39,"RunaExport39":RunaExport39}
NODE_DISPLAY_NAME_MAPPINGS={"RunaDialogue39V2":"RUNA V2 • Contexte AV 39","RunaPanel39":"RUNA V2 • Commandes","RunaExport39":"RUNA V2 • Export vidéo"}
