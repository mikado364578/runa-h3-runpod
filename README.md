# RUNA H3 — CUDA 13.2 experimental template

This branch is isolated from main (CUDA 12.8) and test-cuda13 (CUDA 13.0).
It retains the four existing H3 workflows without changing their JSON.

## Versions

- Base: `runpod/comfyui:4.1.0-comfyuiv0.46.0-cuda13.2`
- ComfyUI 0.46.0; PyTorch CUDA 13.2 (base advertises 2.13.0).
- Civicomfy 2.0.1 pinned to `3888cff0a14727c15c31fe545a68e378a1a5b11c`; installs upstream requirements.
- H3-Optimizations 0.4.0 pinned to `c86419305a4563b54aa988722ef7c0dcb465a385`; fixes the FinalLayer signature/sigma-grid compatibility issue. Per-head sparse budgets are enabled by default upstream.
- Other custom nodes retain their previous versions; ClipProj remains unpinned as in the previous image.
- No Qwen Image 2.1 workflow or models added.

## RunPod deployment

After a successful GitHub Actions build, use:

`ghcr.io/mikado364578/runa-h3-runpod:cuda132-test-v2`

Leave container start command blank. HTTP ports 8188, 8080, 8888; TCP 22.
Use a fresh workspace for initial validation; existing volumes may retain old ComfyUI or nodes.
Do not delete an existing volume without saving outputs and models.
Allow at least 150 GB for the all-model profile, preferably 200 GB or more; actual usage must be checked. The previous H3 workflows were tested on large-VRAM GPUs; A first music-video generation succeeded on RTX PRO 6000 Blackwell after manually updating H3-Optimizations to 0.4.0 on the CUDA 13.2 test pod. Fresh v2 image deployment and other workflows remain to be validated.

## Security

Set strong unique `COMFYUI_PASSWORD` and `FILEBROWSER_PASSWORD` via RunPod Secrets; startup refuses missing values. Set `JUPYTER_PASSWORD` as well, or retrieve the generated token via the private terminal from `/workspace/.runa-jupyter-token`. Do not share passwords or pod URLs.
The official RunPod startup/authentication proxy is retained. The old early Jupyter instance and wildcard CORS injection are removed. Jupyter starts after model downloads. Do not expose a raw ComfyUI port or bypass the proxy. Verify unauthenticated access is denied before adding API keys.
Civicomfy 2.0.1 removes HTTP-based arbitrary download root configuration and restricts folder operations. Use default model folders, `extra_model_paths.yaml` or `CIVICOMFY_MODELS_DIR` if necessary. Keep Civitai/HF keys out of Git and grant minimal permissions; verify MCP authentication and spending limits before enabling AI access.
Upstream security documentation: https://github.com/MoonGoblinDev/Civicomfy/blob/3888cff0a14727c15c31fe545a68e378a1a5b11c/docs/cloud.md

## Automatic model downloads

Set `RUNA_MODEL_PROFILE` in RunPod environment variables:

| Profile | Files | Purpose |
| --- | ---: | --- |
| all (default) | 13 | All existing workflows, including PRISM |
| music | 10 | Both music-video workflows |
| ref2v | 5 | Official reference-to-video |
| prism | 4 | PRISM workflow |
| none | 0 | Skip automatic downloads; install manually |

The 13 existing files are retained because they are referenced by the four workflows. Profiles avoid downloading unrelated weights. The downloader uses three parallel workers, up to three attempts per file, Hugging Face's local cache and a dynamic progress summary. A selected download failure stops startup. A successful download checks the expected file exists and is nonempty; it is not an independent checksum audit.
Optional user LoRAs, reference images and audio are not included. Supply HF_TOKEN via RunPod Secrets if needed.

## Bundled workflows (unchanged)

- RUNA_H3_Cuda13.json — 20-clip music workflow, one clip enabled by default.
- NEW - Music Video.json — alternative 20-clip workflow; check active clips and output settings before running.
- H3_ComfyUI_Official_Ref2V.json — official reference-to-video, optional Turbo LoRA.
- RUNA_PRISM_Beta57_Shift12-3.json — PRISM INT8, Euler, Beta57 (0.5/0.7), 8 steps, shifts 12/3, FP16 video VAE, FP32 audio VAE, optional rgthree LoRA stack.

## Validation boundary

GitHub Actions checks shell/Python syntax and builds/publishes the image; this is not GPU validation.
Before production use: verify the official authentication proxy, Civicomfy imports and download paths, all custom-node imports, model profiles, and a short H3/PRISM generation. The exact local RunPod patches from any previous pod are not included unless separately reviewed and ported. No independent GPU or full security audit has been performed.
