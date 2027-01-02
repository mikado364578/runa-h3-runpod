# RUNA H3 — isolated CUDA 13.2 Studio V1 build.
FROM runpod/comfyui:4.1.0-comfyuiv0.46.0-cuda13.2

# Fail the build immediately if the selected base is not running PyTorch CUDA 13.
RUN python3 -c "import torch; print('Build PyTorch:', torch.__version__, 'CUDA:', torch.version.cuda); assert torch.version.cuda is not None and torch.version.cuda.startswith('13.2'), 'Expected PyTorch CUDA 13.2'"

USER root

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# The official image copies /opt/comfyui-baked to /workspace on first boot.
# Bake nodes there, so ComfyUI sees them on its very first process launch.
RUN set -eux; \
    base=/opt/comfyui-baked/custom_nodes; \
    mkdir -p "$base"; \
    clone_pin() { name="$1"; repo="$2"; commit="$3"; git clone -q "$repo" "$base/$name"; git -C "$base/$name" checkout -q --detach "$commit"; }; \
    clone_pin ComfyUI-H3-Motion-Context-MultiRef https://github.com/seitanism/ComfyUI-H3-Motion-Context-MultiRef.git 361624fb406b63eb6694442eac6c895fc1533a70; \
    clone_pin H3-Optimizations https://github.com/Zironic/H3-Optimizations.git c86419305a4563b54aa988722ef7c0dcb465a385; \
    clone_pin comfyui-workflow-encrypt https://github.com/jtydhr88/ComfyUI-Workflow-Encrypt.git 5ec45fdac73d8bd6d732af76bbe81c94413b3e36; \
    clone_pin ComfyUI-VideoHelperSuite https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git 4d907bee61e92c2e65af3bd6383a4e4d356126d1; \
    if [ ! -d "$base/rgthree-comfy" ]; then clone_pin rgthree-comfy https://github.com/rgthree/rgthree-comfy.git 6b76ee6f2c5a007710b5a16f97c94330d6ecc871; fi; \
    if [ -d "$base/Civicomfy" ]; then rm -rf "$base/Civicomfy"; fi; \
    clone_pin Civicomfy https://github.com/MoonGoblinDev/Civicomfy.git 3888cff0a14727c15c31fe545a68e378a1a5b11c; \
    git clone -q https://github.com/nicolab28/ComfyUI-ClipProj.git "$base/comfyui-clipproj"; \
    python3 -m pip install --no-cache-dir cryptography opencv-python imageio-ffmpeg -r "$base/Civicomfy/requirements.txt"

# Reproduce the VRGDG additions tested on the CUDA 13.2 pod.
COPY requirements-vrgdg-cu132.txt /opt/runa-h3/requirements-vrgdg-cu132.txt
RUN set -eux; \
    base=/opt/comfyui-baked/custom_nodes; \
    clone_pin() { name="$1"; repo="$2"; commit="$3"; git clone -q "$repo" "$base/$name"; git -C "$base/$name" checkout -q --detach "$commit"; }; \
    clone_pin comfyui-vrgamedevgirl https://github.com/vrgamegirl19/comfyui-vrgamedevgirl.git a5eeaff29b8b1d838ad4595341eb45fd80f2d0e2; \
    clone_pin VRGDG_CustomNodePack https://github.com/vrgamegirl19/VRGDG_CustomNodePack.git b00d2f64268a9aba6ec39d1fc4efce302df3b3c8; \
    clone_pin Comfyui-MMH3-UltimateUpscale https://github.com/bbaudio-2025/Comfyui-MMH3-UltimateUpscale.git c10e114aedd74cde458adcca43ed53dd47f7bd69; \
    clone_pin comfyui-minimax-h3-audio-T8 https://github.com/T8mars/comfyui-minimax-h3-audio-T8.git 523e1af41530d83bc5e38825d43b8d48430669d3; \
    clone_pin ComfyUI-SelfRefiningSamplerPlus https://github.com/Alex240z/ComfyUI-SelfRefiningSamplerPlus.git 2f46bb99854bcf89b320a6e225c10e4d0b6bccda; \
    python3 -m pip list --format=freeze > /tmp/runa-vrgdg-base-constraints.txt; \
    CMAKE_BUILD_PARALLEL_LEVEL=2 python3 -m pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cu132 -c /tmp/runa-vrgdg-base-constraints.txt -r /opt/runa-h3/requirements-vrgdg-cu132.txt; \
    python3 -m pip check; \
    python3 -c "import torch; assert torch.__version__ == '2.13.0+cu132' and torch.version.cuda == '13.2'"; \
    rm /tmp/runa-vrgdg-base-constraints.txt

# DaSiWa and GGUF: exact node revisions and package versions verified on the test Pod.
RUN set -eux; \
    base=/opt/comfyui-baked/custom_nodes; \
    git clone -q https://github.com/darksidewalker/ComfyUI-DaSiWa-Nodes.git "$base/ComfyUI-DaSiWa-Nodes"; \
    git -C "$base/ComfyUI-DaSiWa-Nodes" checkout -q --detach 1e2a4a472b1593c0fa9be37ea80da498cff15ac4; \
    git clone -q https://github.com/city96/ComfyUI-GGUF.git "$base/ComfyUI-GGUF"; \
    git -C "$base/ComfyUI-GGUF" checkout -q --detach 6ea2651e7df66d7585f6ffee804b20e92fb38b8a; \
    python3 -m pip list --format=freeze > /tmp/runa-dasiwa-base-constraints.txt; \
    python3 -m pip install --no-cache-dir -c /tmp/runa-dasiwa-base-constraints.txt -r "$base/ComfyUI-DaSiWa-Nodes/requirements.txt" -r "$base/ComfyUI-GGUF/requirements.txt" gguf==0.19.0 nvidia-vfx==0.2.1.0 protobuf==7.37.1; \
    python3 -m pip check; \
    python3 -c "import torch; assert torch.__version__ == '2.13.0+cu132' and torch.version.cuda == '13.2'"; \
    rm /tmp/runa-dasiwa-base-constraints.txt

# SeedVR2 2.5.24. Keep the existing CUDA and H3 dependency stack.
RUN set -eux; \
    node=/opt/comfyui-baked/custom_nodes/ComfyUI-SeedVR2_VideoUpscaler; \
    git clone -q https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler.git "$node"; \
    git -C "$node" checkout -q --detach f7362118d67db1045f4374428a0f5c814c7d0b7a; \
    python3 -m pip list --format=freeze > /tmp/seedvr2-constraints.txt; \
    python3 -m pip install --no-cache-dir -c /tmp/seedvr2-constraints.txt -r "$node/requirements.txt"; \
    python3 -m pip check; \
    python3 -c "import torch, rotary_embedding_torch, omegaconf, gguf; assert torch.version.cuda == '13.2'"; \
    rm /tmp/seedvr2-constraints.txt

# Install all six CUDA 13 workflows for side-by-side testing.
# Existing workflows from the base image are removed from the baked installation.
RUN mkdir -p /opt/comfyui-baked/user/default/workflows \
    && find /opt/comfyui-baked/user/default/workflows -maxdepth 1 -type f -name '*.json' -delete
COPY RUNA_H3_Cuda13.json /opt/comfyui-baked/user/default/workflows/RUNA_H3_Cuda13.json
COPY ["NEW - Music Video.json", "/opt/comfyui-baked/user/default/workflows/NEW - Music Video.json"]
COPY H3_ComfyUI_Official_Ref2V.json /opt/comfyui-baked/user/default/workflows/H3_ComfyUI_Official_Ref2V.json
COPY RUNA_PRISM_Beta57_Shift12-3.json /opt/comfyui-baked/user/default/workflows/RUNA_PRISM_Beta57_Shift12-3.json

COPY RUNA_H3_Turbo_8plus4_3D_V1.json RUNA_H3_Singularity_V3_TEST_E_Upscale15_Sparse30.json /opt/comfyui-baked/user/default/workflows/

COPY studio/ /opt/runa-h3/studio/
RUN python3 -m compileall -q /opt/runa-h3/studio && python3 -c "import hashlib; assert hasattr(hashlib, 'file_digest')" && test -d /opt/comfyui-baked/custom_nodes/ComfyUI-KJNodes
COPY bootstrap.sh model_downloads.py /opt/runa-h3/
RUN chmod 755 /opt/runa-h3/bootstrap.sh

# Override the base image ENTRYPOINT so model downloads run BEFORE /start.sh.
# bootstrap.sh invokes /start.sh once downloads complete.
ENTRYPOINT ["/usr/bin/tini", "-s", "-g", "--", "/opt/runa-h3/bootstrap.sh"]

