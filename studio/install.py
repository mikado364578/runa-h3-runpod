"""Install Studio additions on new and persistent RunPod workspaces."""
from pathlib import Path
import sys
import shutil

def install(root):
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
