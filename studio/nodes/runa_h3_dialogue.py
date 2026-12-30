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

class RunaDialogue39:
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

NODE_CLASS_MAPPINGS={"RunaDialogue39":RunaDialogue39}
NODE_DISPLAY_NAME_MAPPINGS={"RunaDialogue39":"RUNA H3 • Dialogue 39"}
