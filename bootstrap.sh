#!/usr/bin/env bash
set -Eeuo pipefail
trap 'echo "[RUNA H3] ERROR at line $LINENO: startup incomplete." >&2' ERR

COMFY_DIR=/workspace/runpod-slim/ComfyUI
BAKED_DIR=/opt/comfyui-baked
echo "[RUNA H3] CUDA 13.2 experimental startup"
python3 -c "import torch; print('PyTorch:', torch.__version__, 'CUDA:', torch.version.cuda); assert torch.version.cuda is not None and torch.version.cuda.startswith('13.2')"

# Keep the official RunPod authentication proxy; do not enable wildcard CORS.
: "${COMFYUI_PASSWORD:?Set COMFYUI_PASSWORD in RunPod Secrets before starting}"
: "${FILEBROWSER_PASSWORD:?Set FILEBROWSER_PASSWORD in RunPod Secrets before starting}"
if [[ "${JUPYTER_DISABLE_AUTH:-false}" == "true" ]]; then
  echo "[RUNA H3] Refusing unauthenticated Jupyter." >&2
  exit 1
fi
if [[ -z "${JUPYTER_PASSWORD:-}" ]]; then
  export JUPYTER_PASSWORD
  JUPYTER_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
  umask 077
  mkdir -p /workspace
  printf '%s\n' "$JUPYTER_PASSWORD" > /workspace/.runa-jupyter-token
  chmod 600 /workspace/.runa-jupyter-token
fi
mkdir -p /workspace/runpod-slim
if [[ ! -d "$COMFY_DIR" ]]; then
  cp -a "$BAKED_DIR" "$COMFY_DIR"
else
  echo "[RUNA H3] Existing workspace detected; baked node versions may not replace existing files."
fi
mkdir -p "$COMFY_DIR/models"/{diffusion_models,text_encoders,vae,loras,clip_projections,latent_upscale_models}
if [[ "${RUNA_MODEL_PROFILE:-all}" != "none" ]]; then
  command -v hf >/dev/null || { echo "[RUNA H3] hf CLI missing." >&2; exit 1; }
fi
python3 /opt/runa-h3/model_downloads.py
echo "[RUNA H3] Selected model downloads complete; handing startup to official RunPod services."
exec /start.sh
