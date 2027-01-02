"""Install Studio additions on new and persistent RunPod workspaces."""
from pathlib import Path
import sys
import shutil

def install(root, baked=Path('/opt/comfyui-baked')):
    # Existing volumes skip the base image copy. Include non-Python assets too.
    name = 'ComfyUI-SeedVR2_VideoUpscaler'
    nodes = root / 'custom_nodes'
    nodes.mkdir(parents=True, exist_ok=True)
    if not any(p.name.casefold() == name.casefold() for p in nodes.iterdir()):
        import tempfile
        with tempfile.TemporaryDirectory(dir=nodes) as tmp:
            stage = Path(tmp) / name
            shutil.copytree(baked / 'custom_nodes' / name, stage)
            stage.rename(nodes / name)
        print('[Studio] Installed', name, flush=True)
    else:
        print('[Studio] Existing SeedVR2 installation preserved', flush=True)

    for folder, dest in [('nodes','custom_nodes'),('workflows','user/default/workflows')]:
        src=Path(__file__).parent / folder
        for f in sorted(src.rglob('*')):
            if not f.is_file() or f.suffix not in ('.js','.py','.json'):
                continue
            dst=root/dest/f.relative_to(src)
            dst.parent.mkdir(parents=True,exist_ok=True)
            if dst.exists():
                if dst.read_bytes()!=f.read_bytes():
                    print('[Studio] Existing file preserved:',dst,flush=True)
                continue
            with dst.open('xb') as out, f.open('rb') as inp:
                shutil.copyfileobj(inp,out)
            print('[Studio] Installed',dst.name,flush=True)

if __name__=='__main__':
    install(Path(sys.argv[1]))
