"""Runa H3 full-timeline RGB seam correction. ComfyUI IMAGE = NHWC."""
import numpy as np

def correct(x, first, step, strength, window):
    # x is a private writable CPU float32 copy. Never edit the first shot.
    for cut in range(first, len(x), step):
        w = min(window, first, step)
        def stats(start):
            pixels=x[start:start+w,::8,::8,:3].reshape(-1,3)
            return pixels.mean(0), pixels.std(0)
        ref,rs=stats(cut-w)
        cur,cs=stats(cut)
        if not np.isfinite([ref,rs,cur,cs]).all():
            continue
        gain=1+strength*np.clip((rs-cs)/np.maximum(cs,0.04),-0.1,0.1)
        bias=strength*np.clip(ref-cur,-0.075,0.075)+cur*(1-gain)
        for frame in x[cut:cut+step]:
            rgb=frame[...,:3]
            rgb *= gain
            rgb += bias
            np.clip(rgb,0,1,out=rgb)
        print('[RUNA] RGB correction from frame',cut,'gain',gain,'offset',bias)

class RunaH3Color:
    CATEGORY='RUNA/H3'
    RETURN_TYPES=('IMAGE',)
    FUNCTION='apply'
    @classmethod
    def INPUT_TYPES(cls):
        return {'required':{
            'images':('IMAGE',),
            'enabled':('BOOLEAN',{'default':True}),
            'strength':('FLOAT',{'default':0.60,'min':0.,'max':1.,'step':0.05}),
            'first_frames':('INT',{'default':362,'min':1,'max':100000}),
            'added_frames':('INT',{'default':357,'min':1,'max':100000}),
            'window':('INT',{'default':5,'min':1,'max':24})}}
    def apply(self,images,enabled,strength,first_frames,added_frames,window):
        n=len(images)
        if not enabled or not strength or n<=first_frames:
            return (images,)
        if (n-first_frames)%added_frames:
            print('[RUNA] No correction: unexpected timeline length',n)
            return (images,)
        import torch
        result=images.detach().to(device='cpu',dtype=torch.float32,copy=True)
        correct(result.numpy(),first_frames,added_frames,strength,window)
        return (result,)

NODE_CLASS_MAPPINGS={'RunaH3Color':RunaH3Color}
NODE_DISPLAY_NAME_MAPPINGS={'RunaH3Color':'RUNA H3 - Color Continuity'}
