#!/usr/bin/env python3
"""Download the pinned RUNA H3 and official music-video models concurrently."""
import concurrent.futures
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path("/workspace/runpod-slim/ComfyUI/models")
JOBS = [
    ("PRISM diffusion INT8", "OliviaRossi/Minimax-h3_Singularity-x-10Eros-Max_PRISM", "PRISM_DMAD_PDMD_int8.safetensors", ROOT / "diffusion_models"),
    ("H3 diffusion", "Comfy-Org/MiniMax-H3", "diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors", ROOT),
    ("Official H3 REF2VA diffusion", "Comfy-Org/MiniMax-H3", "diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors", ROOT),
    ("H3 video VAE", "Comfy-Org/MiniMax-H3", "vae/minimax_h3_video_vae_fp16.safetensors", ROOT),
    ("H3 audio VAE", "Comfy-Org/MiniMax-H3", "vae/minimax_h3_audio_vae_fp32.safetensors", ROOT),
    ("Qwen3-VL encoder", "Comfy-Org/Qwen3-VL", "text_encoders/qwen3vl_4b_fp8_scaled.safetensors", ROOT),
    ("Ref2VA LoRA", "ethanfel/MiniMax-H3-Pruned-Ref2VA-Delta-LoRAs-Experimental", "minimax_h3_pruned_bf16__apply_to_fl2va__toward_ref2va__rank512.safetensors", ROOT / "loras"),
    ("H3 turbo LoRA", "lightx2v/Minimax-h3-Turbo", "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors", ROOT / "loras"),
    ("ClipProj", "NicoLab28/ClipProj-MiniMax-H3", "mmh3-4b-ClipProj-v3.1.safetensors", ROOT / "clip_projections"),
    ("Official Qwen3-VL 32B", "Comfy-Org/MiniMax-H3", "text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors", ROOT),
    ("Official H3 video VAE INT8", "Kijai/MiniMax-H3-experimental", "minimax_h3_video_vae_int8_convrot.safetensors", ROOT / "vae"),
    ("Official ComfyUI Qwen3-VL 32B NVFP4", "Comfy-Org/MiniMax-H3", "text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", ROOT),
    ("Official ComfyUI Ref2V Turbo 4-step", "Comfy-Org/MiniMax-H3", "loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", ROOT),
    ("H3 latent upscaler BF16", "LBH-123-AI/Minimax_h3_latent_Upscaler", "minimax_h3_latent_upscaler_3d_bf16.safetensors", ROOT / "latent_upscale_models"),
    ("Singularity V3 REF2VA INT8", "DataifyResearch/Minimax-h3_Singularity_V3", "Minimax-h3_Singularity_ref2va_v3_int8.safetensors", ROOT / "diffusion_models"),
    ("Ref2V Turbo 8-step V1.1 BF16", "lightx2v/Minimax-h3-Turbo", "minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16.safetensors", ROOT / "loras"),
    ("Singularity V3 x 10ErosMax RAW REF2VA INT8", "OliviaRossi/Minimax-H3-SingularityV3-x-10ErosMax-Ref2VA", "Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_pruned_int8_convrot.safetensors", ROOT / "diffusion_models"),
    ("TAEH3 preview", "Kijai/MiniMax-H3-TAE", "vae_approx/taeh3.safetensors", ROOT),
    ("RealESRGAN x2plus", "Rennart/realesrgan-x2", "RealESRGAN_x2plus.pth", ROOT / "upscale_models"),
    ("SeedVR2 7B FP16", "numz/SeedVR2_comfyUI", "seedvr2_ema_7b_fp16.safetensors", ROOT / "SEEDVR2"),
    ("SeedVR2 VAE FP16", "numz/SeedVR2_comfyUI", "ema_vae_fp16.safetensors", ROOT / "SEEDVR2"),
]
SHA256 = {
    "seedvr2_ema_7b_fp16.safetensors": "7b8241aa957606ab6cfb66edabc96d43234f9819c5392b44d2492d9f0b0bbe4a",
    "ema_vae_fp16.safetensors": "20678548f420d98d26f11442d3528f8b8c94e57ee046ef93dbb7633da8612ca1",
    "RealESRGAN_x2plus.pth": "49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb",
    "minimax_h3_latent_upscaler_3d_bf16.safetensors": "4f57821f5837f32f7142b67d815606dbd7550f194e5c769f7d6c3f83b146a5e6",
}
# Pin the revision of the upscaler used on the test pod.
REVISIONS = {"LBH-123-AI/Minimax_h3_latent_Upscaler": "27236837051793bc7cccf628e5936c6110361dab"}
# Pin the new Turbo file without changing the existing FL2V Turbo revision.
FILE_REVISIONS = {
    ("lightx2v/Minimax-h3-Turbo", "minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16.safetensors"): "1a4a150fc6707329409eb52e5d75a0e987ac1928",
}
# Default to the DaSiWa files plus SeedVR2.
# Legacy profiles remain selectable; all includes every listed file.
PROFILES = {
    "all": tuple(range(len(JOBS))),
    "none": (),
    "music": (1, 2, 3, 4, 5, 6, 7, 8, 9, 10),
    "ref2v": (2, 4, 10, 11, 12),
    "prism": (0, 3, 4, 11),
    "builder": (2, 3, 4, 11, 12, 13),
    "singularity": (14, 3, 4, 9, 15, 13),
    "dasiwa": (16, 14, 3, 4, 9, 15, 17, 13, 18, 19, 20),
    "seedvr2": (19, 20),
}
MAX_WORKERS = 3
ATTEMPTS = 3


def download(job):
    name, repo, filename, directory = job
    directory.mkdir(parents=True, exist_ok=True)
    expected = directory / filename
    revision = FILE_REVISIONS.get((repo, filename), REVISIONS.get(repo))
    revision_args = ["--revision", revision] if revision else []
    for attempt in range(1, ATTEMPTS + 1):
        process = subprocess.run(
            ["hf", "download", repo, filename, "--local-dir", str(directory), *revision_args],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            errors="replace", check=False,
        )
        if process.returncode == 0 and expected.is_file() and expected.stat().st_size > 0:
            if filename not in SHA256:
                return name, expected.stat().st_size
            with expected.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == SHA256[filename]:
                    return name, expected.stat().st_size
            print(f"[RUNA H3] SHA256 mismatch for {name}", flush=True)
            revision_args = ["--force-download", *revision_args] if "--force-download" not in revision_args else revision_args
        print(f"[RUNA H3] WARNING {name}: attempt {attempt}/{ATTEMPTS} failed (exit={process.returncode})", flush=True)
        # Avoid printing download tool output: URLs or credentials may be included.
        if attempt < ATTEMPTS:
            time.sleep(min(10 * attempt, 30))
    raise RuntimeError(f"{name}: failed after {ATTEMPTS} attempts")


def main():
    profile = os.environ.get("RUNA_MODEL_PROFILE", "dasiwa").strip().lower()
    if profile not in PROFILES:
        print("[RUNA H3] ERROR: invalid RUNA_MODEL_PROFILE; choose dasiwa, seedvr2, singularity, all, none, music, ref2v, prism or builder.", flush=True)
        return 2
    jobs = [JOBS[i] for i in PROFILES[profile]]
    print(f"[RUNA H3] Model profile: {profile}", flush=True)
    if not jobs:
        print("[RUNA H3] Automatic model downloads disabled.", flush=True)
        return 0
    print(f"[RUNA H3] Downloading {len(jobs)} models, {MAX_WORKERS} parallel workers; retry on network errors.", flush=True)
    started = time.monotonic()
    completed = 0
    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {pool.submit(download, job): job[0] for job in jobs}
        pending = set(futures)
        while pending:
            done, pending = concurrent.futures.wait(pending, timeout=15, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in done:
                try:
                    name, size = future.result()
                    completed += 1
                    print(f"[RUNA H3] OK {name} ({size / 1e9:.2f} GB) — {completed}/{len(jobs)}", flush=True)
                except Exception as exc:
                    failures.append(str(exc))
                    print(f"[RUNA H3] ERROR: {exc}", flush=True)
            if pending:
                print(f"[RUNA H3] Download status: {completed}/{len(jobs)} completed, {len(pending)} remaining, elapsed {int(time.monotonic()-started)}s.", flush=True)
    if failures:
        print("[RUNA H3] ERROR: downloads incomplete; ComfyUI will NOT be marked ready.", flush=True)
        return 1
    print(f"[RUNA H3] All {len(jobs)} models verified in {int(time.monotonic()-started)}s.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
