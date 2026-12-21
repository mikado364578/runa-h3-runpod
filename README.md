# RUNA H3 — CUDA 13.2 DaSiWa V1

Independent derivative of `singularity-upscale-v5`. The original V5 branch and image remain untouched.

Image: `ghcr.io/mikado364578/runa-h3-runpod:cuda132-dasiwa-v1` (after successful build).

The default model profile is `dasiwa`: seven files, selected to match the tested REF2VA workflow:
- Singularity V3 × 10ErosMax RAW INT8 ConvRot in diffusion_models
- Singularity V3 REF2VA INT8 in diffusion_models (alternative)
- LightX2V REF2VA Turbo 8-step V1.1 in loras
- Qwen3VL 32B INT8 ConvRot in text_encoders
- FP16 video VAE and FP32 audio VAE in vae
- Kijai TAEH3 preview in vae_approx

The downloaded weights are subject to their own licenses, including the MiniMax H3 territorial restrictions. Confirm eligibility before deploying; set RUNA_MODEL_PROFILE=none to skip automatic downloads. No model weights are embedded in the Docker image. Other profiles are inherited from V5.

DaSiWa Nodes is pinned to 1e2a4a472b1593c0fa9be37ea80da498cff15ac4, GGUF to 6ea2651e7df66d7585f6ffee804b20e92fb38b8a. New Python dependencies are pinned to gguf 0.19.0, nvidia-vfx 0.2.1.0 and protobuf 7.37.1, with existing packages constrained. PyTorch 2.13.0+cu132 is checked at build time.

Import the private saved RUNA_H3_DaSiWa_SingularityV3_RAW_V1.json manually. The JSON, reference images, music and prompts are not published in this public repository. Starting experimental settings: REF2VA, Euler/Beta57, 8 steps, video/audio shifts 12/3, Turbo strength 1.0; optional upscale stages off. The hybrid checkpoint is RAW; do not assume acceleration is baked in.

RunPod: leave start command blank, HTTP ports 8188, 8080, 8888, TCP 22; start with 200 GB container disk for the DaSiWa profile and confirm free space. Retain the V5 security configuration and secrets. A Docker build is not GPU validation; test on a fresh Pod before production.

## Inherited V5 reference

# RUNA H3 — CUDA 13.2 Singularity V5 template

This branch is isolated from main (CUDA 12.8) and test-cuda13 (CUDA 13.0).
It retains the four existing H3 workflows without changing their JSON. V5 is based on the verified V4 image configuration; the new default is the dedicated Singularity two-pass profile. The personal Upscale15 workflow remains a separate import.

## Versions

- Base: `runpod/comfyui:4.1.0-comfyuiv0.46.0-cuda13.2`
- ComfyUI 0.46.0; PyTorch CUDA 13.2 (base advertises 2.13.0).
- Civicomfy 2.0.1 pinned to `3888cff0a14727c15c31fe545a68e378a1a5b11c`; installs upstream requirements.
- H3-Optimizations 0.4.0 pinned to `c86419305a4563b54aa988722ef7c0dcb465a385`; fixes the FinalLayer signature/sigma-grid compatibility issue. Per-head sparse budgets are enabled by default upstream.
- Other custom nodes retain their previous versions; ClipProj remains unpinned as in the previous image.
- No Qwen Image 2.1 workflow or models added.
- V3 adds VRGDG Video Builder (`a5eeaff`), VRGDG Custom Node Pack (`b00d2f6`), MMH3 Ultimate Upscale (`c10e114`) and MiniMax H3 Audio T8 (`523e1af`). Full commits are pinned in Dockerfile. The 30 added Python packages are pinned to the test pod versions; existing packages are constrained during installation. Optional VoxCPM is not installed.

- V4 defaults to classic ComfyUI caching to retain previously generated H3 clips when extending a sequence. Explicit cache options in `/workspace/runpod-slim/comfyui_args.txt` are preserved. Classic caching can increase RAM/VRAM usage; monitor memory during long sequences.

- V5 adds Self-Refining Sampler+ 1.1.0 at `2f46bb99854bcf89b320a6e225c10e4d0b6bccda` for compatibility with the experimental workflow; keep it bypassed for the current two-pass test. It adds Singularity V3 REF2VA INT8 and the exact Ref2V Turbo 8-step V1.1 BF16 ComfyUI LoRA. The VRGDG upscaler and existing V4 cache behavior are retained.

## RunPod deployment

After a successful GitHub Actions build, use:

`ghcr.io/mikado364578/runa-h3-runpod:cuda132-singularity-v5`

Leave container start command blank. HTTP ports 8188, 8080, 8888; TCP 22.
Use a fresh workspace for initial validation; existing volumes may retain old ComfyUI or nodes.
Do not delete an existing volume without saving outputs and models.
Use a 150 GB container disk for the six-file `singularity` profile (200 GB gives more room for outputs); actual usage must be checked. The expanded `all` profile needs substantially more space than before; use at least 250 GB and verify disk headroom. The previous H3 workflows were tested on large-VRAM GPUs; A first music-video generation succeeded on RTX PRO 6000 Blackwell after manually updating H3-Optimizations to 0.4.0 on the CUDA 13.2 test pod. V3 image deployment, new extension imports and Video Builder rendering remain to be validated. The previous v2 and v3 image tags are retained. The classic cache option was manually validated when adding clip 4 after clips 1–3; the new image and longer sequences still require validation.

## Security

Set strong unique `COMFYUI_PASSWORD` and `FILEBROWSER_PASSWORD` via RunPod Secrets; startup refuses missing values. Set `JUPYTER_PASSWORD` as well, or retrieve the generated token via the private terminal from `/workspace/.runa-jupyter-token`. Do not share passwords or pod URLs.
The official RunPod startup/authentication proxy is retained. The old early Jupyter instance and wildcard CORS injection are removed. Jupyter starts after model downloads. Do not expose a raw ComfyUI port or bypass the proxy. Verify unauthenticated access is denied before adding API keys.
Civicomfy 2.0.1 removes HTTP-based arbitrary download root configuration and restricts folder operations. Use default model folders, `extra_model_paths.yaml` or `CIVICOMFY_MODELS_DIR` if necessary. Keep Civitai/HF keys out of Git and grant minimal permissions; verify MCP authentication and spending limits before enabling AI access.
Upstream security documentation: https://github.com/MoonGoblinDev/Civicomfy/blob/3888cff0a14727c15c31fe545a68e378a1a5b11c/docs/cloud.md

## Automatic model downloads

Set `RUNA_MODEL_PROFILE=singularity` in RunPod environment variables (or leave it unset on this V5 image). The profile defaults to `singularity`; an inherited explicit `all` setting must be changed.

| Profile | Files | Purpose |
| --- | ---: | --- |
| singularity (default) | 6 | Singularity V3 INT8, Qwen3VL 32B INT8 ConvRot, video/audio VAEs, Ref2V Turbo 8-step V1.1 BF16, learned latent upscaler |
| all | 16 | All existing weights plus the two new Singularity/Turbo files |
| music | 10 | Both music-video workflows |
| ref2v | 5 | Official reference-to-video |
| prism | 4 | PRISM workflow |
| builder | 6 | H3 Ref2VA, FP16 video VAE, audio VAE, NVFP4 encoder, 4-step Turbo LoRA and latent upscaler |
| none | 0 | Skip automatic downloads; install manually |

The fourteen V4 files are retained as optional profiles. The new Turbo LoRA is pinned to HF revision `1a4a150fc6707329409eb52e5d75a0e987ac1928`. Singularity V3 uses the same repository and filename downloaded successfully on the test Pod; its upstream revision has not been pinned. Profiles avoid downloading unrelated weights. The downloader uses three parallel workers, up to three attempts per file, Hugging Face's local cache and a dynamic progress summary. A selected download failure stops startup. A successful download checks the expected file exists and is nonempty; it is not an independent checksum audit.
Optional user LoRAs, reference images and audio are not included. Supply HF_TOKEN via RunPod Secrets if needed.

## Current two-pass test (private workflow import)

Import your saved Upscale15 JSON manually and upload the three reference images and master WAV. Do not publish personal media, prompts, LoRAs or credentials. Select only clips 1–2: the second-pass branch is wired for these two clips only. First pass: native 20 steps, res_multistep/simple, 1 MP, Self-Refining bypassed; second pass: learned latent ×1.5, Ref2V Turbo 8-step V1.1 at strength 1.0, four steps, res_multistep/simple, denoise 0.30. Neither the V5 image nor this experimental GPU workflow is validated by a successful Docker build alone.

## Bundled workflows (unchanged)

- RUNA_H3_Cuda13.json — 20-clip music workflow, one clip enabled by default.
- NEW - Music Video.json — alternative 20-clip workflow; check active clips and output settings before running.
- H3_ComfyUI_Official_Ref2V.json — official reference-to-video, optional Turbo LoRA.
- RUNA_PRISM_Beta57_Shift12-3.json — PRISM INT8, Euler, Beta57 (0.5/0.7), 8 steps, shifts 12/3, FP16 video VAE, FP32 audio VAE, optional rgthree LoRA stack.

## Validation boundary

GitHub Actions checks shell/Python syntax and builds/publishes the image; this is not GPU validation.
Before production use: verify the official authentication proxy, Civicomfy imports and download paths, all custom-node imports, model profiles, and a short H3/PRISM generation. The exact local RunPod patches from any previous pod are not included unless separately reviewed and ported. No independent GPU or full security audit has been performed.

The V3 image does not include local Builder project data, reference images, music, SmoothMix or other user LoRAs, or the experimental 10Eros checkpoint. Save/export projects separately. Existing workspace files may shadow the baked nodes.
