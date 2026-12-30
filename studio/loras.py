"""Optional Civitai LoRA downloads. Keep credentials off URLs and logs."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https":
            raise ValueError("insecure redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def get(url,key):
    parsed=urlsplit(url)
    if parsed.scheme!="https" or parsed.netloc!="civitai.com" or not parsed.path.startswith("/api/"):
        raise ValueError("unexpected URL")
    request=Request(url,headers={"User-Agent":"RUNA-Studio/1"})
    if key:
        request.add_unredirected_header("Authorization","Bearer "+key)
    return build_opener(SecureRedirect()).open(request,timeout=60)

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def download(folder,version,key):
    with get("https://civitai.com/api/v1/model-versions/"+version,key) as response:
        meta=json.load(response)
    if str(meta["id"])!=version or meta["model"]["type"].upper() not in ("LORA","LOCON","DORA"):
        raise ValueError("not a LoRA")
    files=[f for f in meta["files"] if f["type"]=="Model" and f["name"].lower().endswith(".safetensors")]
    file=next((f for f in files if f.get("primary")),files[0] if len(files)==1 else None)
    if not file:
        raise ValueError("ambiguous or missing weights")
    expected=file["hashes"]["SHA256"].lower()
    if not re.fullmatch("[0-9a-f]{64}",expected):
        raise ValueError("missing digest")
    name=re.sub(r'[^A-Za-z0-9_. -]','_',file['name']).lstrip('. ')[:210]
    if not name.lower().endswith(".safetensors") or name.lower()=='safetensors':
        name=version+".safetensors"
    target=folder/name
    if target.is_symlink() or (target.exists() and digest(target)!=expected):
        target=folder/(version+"_"+name)
    if target.is_symlink():
        raise ValueError("symlink")
    if target.exists():
        if digest(target)==expected:
            return "cached"
        raise ValueError("existing file differs")
    with tempfile.NamedTemporaryFile(dir=folder,delete=False,suffix=".part") as tmp:
        path=Path(tmp.name)
    try:
        with get(file['downloadUrl'],key) as response,path.open("wb") as out:
            while chunk:=response.read(1024*1024):
                out.write(chunk)
        if digest(path)!=expected:
            raise ValueError("SHA256 mismatch")
        with path.open("rb") as inp:
            size=int.from_bytes(inp.read(8),"little")
            if not 2<=size<=100_000_000 or size+8>=path.stat().st_size:
                raise ValueError("invalid safetensors")
            header=json.loads(inp.read(size))
            if not isinstance(header,dict) or not set(header)-{"__metadata__"}:
                raise ValueError("no tensors")
        os.link(path,target)
        return "installed"
    finally:
        path.unlink(missing_ok=True)

def main(folder):
    ids=os.getenv("CIVITAI_LORA_IDS","").strip()
    if not ids or os.getenv("RUNA_MODEL_PROFILE","dasiwa").strip().lower()=="none":
        return
    folder.mkdir(exist_ok=True,parents=True)
    for version in dict.fromkeys(re.split(r"[,;\s]+",ids)):
        if not re.fullmatch("[1-9][0-9]{0,17}",version):
            print("[Studio] Invalid model version ID skipped")
            continue
        try:
            status=download(folder,version,os.getenv("CIVITAI_API_KEY","").strip())
        except HTTPError as exc:
            status=f"skipped (HTTP {exc.code})"
        except Exception as exc:
            status=f"skipped ({type(exc).__name__})"
        print("[Studio] LoRA",version,status,flush=True)

if __name__=="__main__":
    main(Path("/workspace/runpod-slim/ComfyUI/models/loras"))
