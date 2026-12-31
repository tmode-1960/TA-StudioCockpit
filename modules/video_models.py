"""Model Manifest and Disk Space Verification for tA-VideoMaker.

Defines required models for MiniMax H3 (and lightweight fallbacks),
checks local presence, verifies disk space, and provides download endpoints.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from typing import Dict, List, Optional

_WSL_PATH_CACHE: Dict[str, str] = {}
_WSL_YAML_CACHE: tuple = (0.0, [])

# Official Hugging Face models hosted by Comfy-Org for MiniMax H3
KNOWN_VIDEO_MODELS: Dict[str, dict] = {
    # 1. Main Diffusion Backbone (Pruned INT8 / FastH3 8-Step / Hybrid / Ref2VA)
    "minimax_h3_fl2va_pruned_int8_convrot.safetensors": {
        "name": "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
        "title": "MiniMax H3 Diffusion Model (FL2VA / FastH3 8-Step / Ref2VA INT8)",
        "description": "Haupt-Diffusionsmodell für Video- und Stereo-Audio-Generierung (inkl. FastH3 8-Step, Hybrid & Ref2VA Varianten)",
        "description_en": "Primary diffusion model for video and stereo audio generation (incl. FastH3 8-Step, Hybrid & Ref2VA variants)",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 14.5,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors",
        "tier": "minimax_h3",
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
            "fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors",
            "minimax_h3_hybrid_fl2va_ref2va_b30-49-int8.safetensors",
            "MiniMax_H3_Ref2VA_pruned_int8_convrot.safetensors",
            "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
            "minimax_h3_fl2va_bf16.safetensors",
            "minimax_h3_ref2va_bf16.safetensors",
        ],
    },

    # 2. Text Encoder (Qwen3-VL 32B INT4 / INT8 / AWQ / BF16)
    "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors": {
        "name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
        "title": "Qwen3-VL 32B Text Encoder (INT4 / INT8 / AWQ)",
        "description": "Versteht Prompts & Bildreferenzen (unterstützt INT4_convrot, INT8_convrot, AWQ & BF16)",
        "description_en": "Understands prompts & image references (supports INT4_convrot, INT8_convrot, AWQ & BF16)",
        "directory": "text_encoders",
        "alt_directories": ["text_encoders", "clip"],
        "comfy_category": "clips",
        "size_gb": 15.7,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
        "tier": "minimax_h3",
        "tiers": ["minimax_h3", "minimax_h3_image"],
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": [
            "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
            "qwen3vl_32b_minimax_h3_int4_convrot.safetensors",
            "qwen3vl_32b_minimax_h3_int8_convrot.safetensors",
            "qwen3vl_32b_minimax_h3_bf16.safetensors",
        ],
    },

    # 2b. Optional Plato's Keys Donor Text Encoders (Qwen 3.5 / Gemma 4 instead of 32B encoder)
    "qwen3.5_2b_bf16.safetensors": {
        "name": "qwen3.5_2b_bf16.safetensors",
        "title": "Qwen 3.5 2B Text Encoder (BF16 • Plato's Key)",
        "description": "Kompakter Donor-Text-Encoder für Plato's Keys mit MiniMax H3 (Low-VRAM, statt 32B-Encoder)",
        "description_en": "Compact donor text encoder for Plato's Keys with MiniMax H3 (Low-VRAM, replaces 32B encoder)",
        "directory": "text_encoders",
        "alt_directories": ["text_encoders", "clip"],
        "comfy_category": "clips",
        "size_gb": 4.55,
        "url": "https://huggingface.co/Comfy-Org/Qwen3.5/resolve/main/text_encoders/qwen3.5_2b_bf16.safetensors",
        "tier": "minimax_h3",
        "tiers": ["minimax_h3", "minimax_h3_image"],
        "optional": True,
        "recommended_for": ["8gb", "12gb"],
    },
    "qwen3.5_4b_bf16.safetensors": {
        "name": "qwen3.5_4b_bf16.safetensors",
        "title": "Qwen 3.5 4B Text Encoder (BF16 • Plato's Key)",
        "description": "Ausgewogener Donor-Text-Encoder für Plato's Keys mit MiniMax H3 (statt 32B-Encoder)",
        "description_en": "Balanced donor text encoder for Plato's Keys with MiniMax H3 (replaces 32B encoder)",
        "directory": "text_encoders",
        "alt_directories": ["text_encoders", "clip"],
        "comfy_category": "clips",
        "size_gb": 9.32,
        "url": "https://huggingface.co/Comfy-Org/Qwen3.5/resolve/main/text_encoders/qwen3.5_4b_bf16.safetensors",
        "tier": "minimax_h3",
        "tiers": ["minimax_h3", "minimax_h3_image"],
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb"],
    },
    "qwen3.5_9b_int8_convrot.safetensors": {
        "name": "qwen3.5_9b_int8_convrot.safetensors",
        "title": "Qwen 3.5 9B Text Encoder (INT8 • Plato's Key)",
        "description": "Hochwertiger Donor-Text-Encoder für Plato's Keys mit MiniMax H3 (statt 32B-Encoder)",
        "description_en": "High-quality donor text encoder for Plato's Keys with MiniMax H3 (replaces 32B encoder)",
        "directory": "text_encoders",
        "alt_directories": ["text_encoders", "clip"],
        "comfy_category": "clips",
        "size_gb": 9.75,
        "url": "https://huggingface.co/Comfy-Org/Qwen3.5/resolve/main/text_encoders/qwen3.5_9b_int8_convrot.safetensors",
        "tier": "minimax_h3",
        "tiers": ["minimax_h3", "minimax_h3_image"],
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "qwen3.5_9b_int8_convrot.safetensors",
            "qwen3.5_9b_w4a8_gptq.safetensors",
            "qwen3.5_9b_moss_image_sft_w4a8_gptq.safetensors",
            "qwen3.5_9b_bf16.safetensors",
        ],
    },
    "gemma4_e4b_it_int8_convrot.safetensors": {
        "name": "gemma4_e4b_it_int8_convrot.safetensors",
        "title": "Gemma 4 E4B Text Encoder (INT8 • Plato's Key)",
        "description": "Alternativer Gemma-4-Donor-Text-Encoder für Plato's Keys mit MiniMax H3 (statt 32B-Encoder)",
        "description_en": "Alternative Gemma 4 donor text encoder for Plato's Keys with MiniMax H3 (replaces 32B encoder)",
        "directory": "text_encoders",
        "alt_directories": ["text_encoders", "clip"],
        "comfy_category": "clips",
        "size_gb": 8.09,
        "url": "https://huggingface.co/Comfy-Org/gemma-4/resolve/main/text_encoders/gemma4_e4b_it_int8_convrot.safetensors",
        "tier": "minimax_h3",
        "tiers": ["minimax_h3", "minimax_h3_image"],
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": [
            "gemma4_e4b_it_int8_convrot.safetensors",
            "gemma4_e4b_it_fp8_scaled.safetensors",
            "gemma4_e4b_it_bf16.safetensors",
        ],
    },

    # 3. Video VAE
    "minimax_h3_video_vae_fp16.safetensors": {
        "name": "minimax_h3_video_vae_fp16.safetensors",
        "title": "MiniMax H3 Video VAE (FP16)",
        "description": "Dekodiert latente Frames in fertige Videobilder",
        "description_en": "Decodes latent video frames into full-resolution video frames",
        "directory": "vae",
        "alt_directories": ["vae"],
        "comfy_category": "vaes",
        "size_gb": 4.85,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_video_vae_fp16.safetensors",
        "tier": "minimax_h3",
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_video_vae_fp16.safetensors",
            "minimax_h3_video_vae_bf16.safetensors",
            "minimax_h3_video_vae_int8_convrot.safetensors",
            "minimax_h3_video_vae.safetensors",
            "minimax_video_vae_fp16.safetensors",
            "minimax_video_vae.safetensors",
            "minimax_h3_vae_fp16.safetensors",
            "minimax_h3_vae.safetensors",
            "minimax_vae.safetensors",
        ],
    },

    # 4. Audio VAE
    "minimax_h3_audio_vae_fp32.safetensors": {
        "name": "minimax_h3_audio_vae_fp32.safetensors",
        "title": "MiniMax H3 Audio VAE (FP32)",
        "description": "Dekodiert latente Tonspuren in 32 kHz Stereo-Audio",
        "description_en": "Decodes latent audio channels into 32 kHz stereo audio",
        "directory": "vae",
        "alt_directories": ["vae"],
        "comfy_category": "vaes",
        "size_gb": 0.56,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_audio_vae_fp32.safetensors",
        "tier": "minimax_h3",
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_audio_vae_fp32.safetensors",
            "minimax_h3_audio_vae_fp16.safetensors",
            "minimax_h3_audio_vae.safetensors",
            "minimax_audio_vae.safetensors",
        ],
    },

    # 5. Wav2Vec 2.0 Audio Activity & Lipsync Encoder (Optional addon for Eclipse Lipsync)
    "wav2vec2_large_english_fp16.safetensors": {
        "name": "wav2vec2_large_english_fp16.safetensors",
        "title": "Wav2Vec 2.0 Large Audio Encoder (FP16)",
        "description": "Akustische Sprach- und Gesangsanalyse für präzisen MiniMax H3 Lipsync",
        "description_en": "Acoustic speech and vocal analysis for precise MiniMax H3 lipsync",
        "directory": "audio_encoders",
        "alt_directories": ["audio_encoders"],
        "comfy_category": "audio_encoders",
        "size_gb": 0.6,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/audio_encoders/wav2vec2_large_english_fp16.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 6. MiniMax H3 8-Step Turbo Acceleration LoRA (Required for 8-Step Turbo speed on standard UNETs)
    "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors": {
        "name": "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors",
        "title": "MiniMax H3 FL2V 8-Step Turbo LoRA (BF16)",
        "description": "8-Step Beschleunigungs-LoRA (reduziert Renderzeit von 20 auf 8 Steps)",
        "description_en": "8-Step turbo speedup LoRA (cuts render steps from 20 down to 8)",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.96,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors",
        "tier": "minimax_h3",
        "optional": False,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 6b. Optional Pika H3 Flex 6-Step LoRA
    "pika_h3_flex_fl2va_v1_bf16.safetensors": {
        "name": "pika_h3_flex_fl2va_v1_bf16.safetensors",
        "title": "Pika H3 Flex FL2VA LoRA (6-Step Optional)",
        "description": "Optionaler Pika H3 Flex LoRA-Adapter (6 Steps mit Video+Audio & flexibler Bewegung)",
        "description_en": "Optional Pika H3 Flex LoRA adapter (6-step sampling with video+audio)",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.96,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/loras/pika_h3_flex_fl2va_v1_bf16.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 7. Optional lightweight alternative for low-end cards
    "wan2.1_t2v_1.3b_bf16.safetensors": {
        "name": "wan2.1_t2v_1.3b_bf16.safetensors",
        "title": "Wan 2.1 T2V 1.3B (Ultra-Lightweight)",
        "description": "Extrem schnelles und speichersparendes Alternativmodell für 8 GB Grafikkarten",
        "description_en": "Ultra-fast and memory-efficient fallback model for 8 GB GPUs",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 3.2,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/diffusion_models/wan2.1_t2v_1.3B_bf16.safetensors",
        "tier": "wan_lite",
        "recommended_for": ["8gb"],
    },

    # 8. Wan 2.1 14B High-Quality T2V & I2V
    "wan2.1_t2v_14B_bf16.safetensors": {
        "name": "wan2.1_t2v_14B_bf16.safetensors",
        "title": "Wan 2.1 T2V 14B (Cinematic Text-to-Video)",
        "description": "Führendes Open-Source Text-zu-Video Diffusionsmodell (14B Parameter, BF16 / FP8 / GGUF)",
        "description_en": "State-of-the-art open-source text-to-video diffusion model (14B parameters, BF16 / FP8 / GGUF)",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 14.2,
        "url": "https://huggingface.co/Comfy-Org/Wan-2.1/resolve/main/split_files/diffusion_models/wan2.1_t2v_14B_bf16.safetensors",
        "tier": "wan_2.1",
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "wan2.1_t2v_14B_bf16.safetensors",
            "wan2.1_t2v_14B_fp8.safetensors",
            "wan2.1_t2v_14B_Q4_K_M.gguf",
            "wan2.1_t2v_14b_fp8.safetensors",
            "wan2.1_t2v_14B_q8.gguf",
        ],
    },

    # 9. Wan 2.1 I2V 14B 480P
    "wan2.1_i2v_480p_14B_bf16.safetensors": {
        "name": "wan2.1_i2v_480p_14B_bf16.safetensors",
        "title": "Wan 2.1 I2V 14B 480P (Image-to-Video)",
        "description": "Bild-zu-Video Generation mit nativer Dynamik und Prompt-Treue (480P)",
        "description_en": "Image-to-video generation with native dynamics and prompt adherence (480P)",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 14.2,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/diffusion_models/wan2.1_i2v_480p_14B_bf16.safetensors",
        "tier": "wan_2.1",
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "wan2.1_i2v_480p_14B_bf16.safetensors",
            "wan2.1_i2v_480p_14B_fp8.safetensors",
            "wan2.1_i2v_720p_14B_fp8.safetensors",
            "wan2.1_i2v_480p_14B_Q4_K_M.gguf",
        ],
    },

    # 10. Wan 2.1 Text Encoder (UMT5-XXL FP8)
    "umt5_xxl_fp8_e4m3fn_scaled.safetensors": {
        "name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        "title": "UMT5-XXL Text Encoder (Wan 2.1)",
        "description": "Fortschrittlicher Text-Encoder für Wan 2.1 Prompts (FP8 skaliert)",
        "description_en": "Advanced multilingual text encoder for Wan 2.1 prompt conditioning (FP8 scaled)",
        "directory": "text_encoders",
        "alt_directories": ["text_encoders", "clip"],
        "comfy_category": "clips",
        "size_gb": 5.1,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        "tier": "wan_2.1",
        "tiers": ["wan_2.1", "wan_2.2"],
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 11. Wan 2.1 Video VAE
    "wan_2.1_vae.safetensors": {
        "name": "wan_2.1_vae.safetensors",
        "title": "Wan 2.1 Video VAE",
        "description": "Dekodiert latente Frames für Wan 2.1 Videos",
        "description_en": "Decodes Wan 2.1 latent frames into RGB video frames",
        "directory": "vae",
        "alt_directories": ["vae"],
        "comfy_category": "vaes",
        "size_gb": 1.4,
        "url": "https://huggingface.co/Wan-AI/Wan2.1-T2V-14B/resolve/main/Wan2.1_VAE.pth",
        "tier": "wan_2.1",
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": ["wan_2.1_vae.safetensors", "Wan2.1_VAE.pth", "wan2.1_vae.safetensors"],
    },

    # 12. Wan 2.1 InfiniteTalk Talking Head Lipsync
    "wan2.1_infiniteTalk_single_fp16.safetensors": {
        "name": "wan2.1_infiniteTalk_single_fp16.safetensors",
        "title": "Wan 2.1 InfiniteTalk (Single Speaker)",
        "description": "Audio-gesteuerte Mimik- und Gestikanimation für realistische Talking-Head-Avatare",
        "description_en": "Audio-driven facial and body motion synthesis for talking-head avatars",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "loras"],
        "comfy_category": "unets",
        "size_gb": 2.8,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/model_patches/wan2.1_infiniteTalk_single_fp16.safetensors",
        "tier": "wan_2.1",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },

    # 13. MMAudio Synchformer Audio & Foley AI
    "mmaudio_large_44k_v2_fp16.safetensors": {
        "name": "mmaudio_large_44k_v2_fp16.safetensors",
        "title": "MMAudio Large V2 (Video-to-Audio Foley)",
        "description": "Generiert bildsynchrone Foley- und Umgebungsgeräusche direkt aus dem Video",
        "description_en": "Generates frame-synchronized Foley and ambient sounds directly from video",
        "directory": "mmaudio",
        "alt_directories": ["mmaudio", "audio_encoders"],
        "comfy_category": "mmaudio",
        "size_gb": 3.7,
        "url": "https://huggingface.co/Kijai/MMAudio_safetensors/resolve/main/mmaudio_large_44k_v2_fp16.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 14. MiniMax H3 Image (Startbild / Character-Sheet Generator)
    "minimax_h3_image_pruned_int8_convrot.safetensors": {
        "name": "minimax_h3_image_pruned_int8_convrot.safetensors",
        "title": "MiniMax H3 Image (Text-to-Image & Multi-Ref Editor, INT8)",
        "description": "Schnelle Startbild-, Character-Sheet- und Multi-Referenz-Generierung (bis zu 16 Referenzen)",
        "description_en": "Fast keyframe, character-sheet and multi-reference image generation (up to 16 references)",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 19.54,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3-Image/resolve/main/diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors",
        "tier": "minimax_h3_image",
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_image_pruned_int8_convrot.safetensors",
            "minimax_h3_image_pruned_w4a8.safetensors",
            "minimax_h3_image_pruned_bf16.safetensors",
        ],
    },

    # 15. MiniMax H3 Image VAE
    "minimax_h3_image_vae_fp16.safetensors": {
        "name": "minimax_h3_image_vae_fp16.safetensors",
        "title": "MiniMax H3 Image VAE (FP16)",
        "description": "VAE-Decoder für MiniMax H3 Image (bis 4K Auflösung)",
        "description_en": "VAE decoder for MiniMax H3 Image (up to 4K resolution)",
        "directory": "vae",
        "alt_directories": ["vae"],
        "comfy_category": "vaes",
        "size_gb": 1.09,
        "url": "https://huggingface.co/Comfy-Org/MiniMax-H3-Image/resolve/main/vae/minimax_h3_image_vae_fp16.safetensors",
        "tier": "minimax_h3_image",
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 15b. Seedream-Style LoRA for MiniMax H3 Image (Optional)
    "Seedreamstyle_H3_Resume_6K.safetensors": {
        "name": "Seedreamstyle_H3_Resume_6K.safetensors",
        "title": "Seedream-Style LoRA (MiniMax H3 Image 6K)",
        "description": "Optionale Style-LoRA für filmisches Licht, Kontrast & feines Film-Grain (6 Steps / LCM)",
        "description_en": "Optional style LoRA for cinematic lighting, contrast and film grain (6 steps / LCM)",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 0.45,
        "url": "https://huggingface.co/Nebsh/Seedreamstyle-H3-6K/resolve/main/Seedreamstyle_H3_Resume_6K.safetensors",
        "tier": "minimax_h3_image",
        "tiers": ["minimax_h3_image", "minimax_h3"],
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 16. Wan 2.2 TI2V 5B (Kompaktes Hybrid Text- & Image-to-Video)
    "wan2.2_ti2v_5B_fp16.safetensors": {
        "name": "wan2.2_ti2v_5B_fp16.safetensors",
        "title": "Wan 2.2 TI2V 5B (Hybrid T2V/I2V, FP16)",
        "description": "Effizientes Wan 2.2 Hybrid-Modell für Text- & Bild-zu-Video (ideal für 8–12 GB GPUs)",
        "description_en": "Efficient Wan 2.2 hybrid model for text- and image-to-video (ideal for 8–12 GB GPUs)",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 9.31,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors",
        "tier": "wan_2.2",
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 17. Wan 2.2 Video VAE (5B)
    "wan2.2_vae.safetensors": {
        "name": "wan2.2_vae.safetensors",
        "title": "Wan 2.2 Video VAE (5B 16x16x4)",
        "description": "Spezialisierter High-Compression Video-VAE für Wan 2.2 5B",
        "description_en": "High-compression video VAE required for Wan 2.2 5B",
        "directory": "vae",
        "alt_directories": ["vae"],
        "comfy_category": "vaes",
        "size_gb": 1.31,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors",
        "tier": "wan_2.2",
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # 18. Wan 2.2 T2V 14B MoE (High/Low Noise FP8)
    "wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors": {
        "name": "wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors",
        "title": "Wan 2.2 T2V 14B High-Noise (FP8)",
        "description": "Wan 2.2 14B Mixture-of-Experts High-Noise Backbone für Text-to-Video",
        "description_en": "Wan 2.2 14B Mixture-of-Experts high-noise backbone for text-to-video",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 13.31,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },
    "wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors": {
        "name": "wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors",
        "title": "Wan 2.2 T2V 14B Low-Noise (FP8)",
        "description": "Wan 2.2 14B Mixture-of-Experts Low-Noise Backbone für Text-to-Video",
        "description_en": "Wan 2.2 14B Mixture-of-Experts low-noise backbone for text-to-video",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 13.31,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },

    # 19. Wan 2.2 I2V 14B MoE (High/Low Noise FP8)
    "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors": {
        "name": "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors",
        "title": "Wan 2.2 I2V 14B High-Noise (FP8)",
        "description": "Wan 2.2 14B Mixture-of-Experts High-Noise Backbone für Image-to-Video",
        "description_en": "Wan 2.2 14B Mixture-of-Experts high-noise backbone for image-to-video",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 13.31,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },
    "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors": {
        "name": "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors",
        "title": "Wan 2.2 I2V 14B Low-Noise (FP8)",
        "description": "Wan 2.2 14B Mixture-of-Experts Low-Noise Backbone für Image-to-Video",
        "description_en": "Wan 2.2 14B Mixture-of-Experts low-noise backbone for image-to-video",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 13.31,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },

    # 20. Wan 2.2 S2V 14B (Speech-to-Video / Audio-Driven)
    "wan2.2_s2v_14B_fp8_scaled.safetensors": {
        "name": "wan2.2_s2v_14B_fp8_scaled.safetensors",
        "title": "Wan 2.2 S2V 14B (Speech-to-Video, FP8)",
        "description": "Audio-gesteuerte Video- und Charakteranimation der Generation Wan 2.2",
        "description_en": "Audio-driven cinematic video and character synthesis for Wan 2.2",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 15.27,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_s2v_14B_fp8_scaled.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },

    # 21. Wan 2.2 LightX2V 4-Step Distillation LoRAs
    "wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors": {
        "name": "wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors",
        "title": "Wan 2.2 T2V LightX2V 4-Step LoRA (High-Noise)",
        "description": "4-Step Turbo-LoRA für extrem schnelles Wan 2.2 T2V Rendering",
        "description_en": "4-step turbo distillation LoRA for ultra-fast Wan 2.2 T2V rendering",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.14,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },
    "wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors": {
        "name": "wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors",
        "title": "Wan 2.2 T2V LightX2V 4-Step LoRA (Low-Noise)",
        "description": "4-Step Turbo-LoRA für extrem schnelles Wan 2.2 T2V Rendering",
        "description_en": "4-step turbo distillation LoRA for ultra-fast Wan 2.2 T2V rendering",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.14,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },
    "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors": {
        "name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
        "title": "Wan 2.2 I2V LightX2V 4-Step LoRA (High-Noise)",
        "description": "4-Step Turbo-LoRA für extrem schnelles Wan 2.2 I2V Rendering",
        "description_en": "4-step turbo distillation LoRA for ultra-fast Wan 2.2 I2V rendering",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.14,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },
    "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors": {
        "name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
        "title": "Wan 2.2 I2V LightX2V 4-Step LoRA (Low-Noise)",
        "description": "4-Step Turbo-LoRA für extrem schnelles Wan 2.2 I2V Rendering",
        "description_en": "4-step turbo distillation LoRA for ultra-fast Wan 2.2 I2V rendering",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.14,
        "url": "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
        "tier": "wan_2.2",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # --- Morph / Transformation Style LoRA ---
    "animatediff_style_h3.safetensors": {
        "name": "animatediff_style_h3.safetensors",
        "title": "AnimateDiff Style & Morph LoRA (MiniMax H3)",
        "description": "Erzeugt fließende, traumartige Morphing- und Transformations-Übergänge in MiniMax H3",
        "description_en": "Produces fluid, dreamlike morphing and transformation transitions in MiniMax H3",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 0.16,
        "url": "https://huggingface.co/Charlietooth/Animatediff_style_Minimax_H3/resolve/main/animatediff_style_h3.safetensors",
        "tier": "morph_lora",
        "optional": False,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # --- MiniMax H3 Optional OBVPM Timeline / Ref2V Turbo & Latent Upscaler ---
    "minimax_h3_ref2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors": {
        "name": "minimax_h3_ref2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors",
        "title": "MiniMax H3 Ref2V 4-Step Turbo LoRA v1.0 768p (BF16 • Optional)",
        "description": "Optionale neuere Full-Rank 768p v1.0 LoRA für OBVPM-Szenenketten (LightX2V; vorhandene 4-Step-LoRAs bleiben als Fallback aktiv)",
        "description_en": "Optional newer full-rank 768p v1.0 LoRA for OBVPM Timeline scene chains (LightX2V; existing 4-step LoRAs still work as fallback)",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.96,
        "url": "https://huggingface.co/lightx2v/Minimax-h3-Turbo/resolve/main/minimax_h3_ref2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_ref2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors",
        ],
    },
    "minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors": {
        "name": "minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors",
        "title": "MiniMax H3 3D Latent Upscaler (FP16 • Optional)",
        "description": "Optionale Gewichte für LBH-123-AI MinimaxH3LatentUpscaler3D (One-Pass Latent-Upscale)",
        "description_en": "Optional weights for LBH-123-AI MinimaxH3LatentUpscaler3D (one-pass latent upscale)",
        "directory": "latent_upscale_models",
        "alt_directories": ["latent_upscale_models"],
        "comfy_category": "latent_upscale_models",
        "size_gb": 0.9,
        "url": "https://huggingface.co/LBH-123-AI/Minimax_h3_latent_Upscaler/resolve/main/minimax_h3_latent_upscaler_3d_conv_v1/minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors",
            "minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors",
        ],
    },
    "minimax_h3_temporal_upscaler_4x_desmear_v2_bf16.safetensors": {
        "name": "minimax_h3_temporal_upscaler_4x_desmear_v2_bf16.safetensors",
        "title": "MiniMax H3 Temporal Upscaler v2 De-Smear (BF16 • Optional)",
        "description": "Optionale Gewichte für HyRo34 Temporal Latent Upscaler v2 (reduziert Motion Blur & Ghosting bei schnellen Bewegungen)",
        "description_en": "Optional weights for HyRo34 Temporal Latent Upscaler v2 (reduces motion blur & ghosting on fast motion)",
        "directory": "h3_temporal_models",
        "alt_directories": ["h3_temporal_models"],
        "comfy_category": "h3_temporal_models",
        "size_gb": 1.0,
        "url": "https://huggingface.co/BobMcoy/MinimaxH3_Temporal_Upscaler4x/resolve/main/minimax_h3_temporal_upscaler_4x_desmear_v2_bf16.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_temporal_upscaler_4x_desmear_v2_bf16.safetensors",
        ],
    },
    "MiniMax-H3-Ref2VA-Acc-8Step.safetensors": {
        "name": "MiniMax-H3-Ref2VA-Acc-8Step.safetensors",
        "title": "MiniMax H3 Ref2VA PDD-Acc 8-Step LoRA (Alibaba-PAI • Optional)",
        "description": "Optionale 8-Step PDD-Acc LoRA für Ref2VA & OBVPM Timeline (benötigt ComfyUI-MiniMax-H3-PDD-Acc; Ordner models/pdd_acc/)",
        "description_en": "Optional 8-step PDD-Acc LoRA for Ref2VA & OBVPM Timeline (requires ComfyUI-MiniMax-H3-PDD-Acc; folder models/pdd_acc/)",
        "directory": "pdd_acc",
        "alt_directories": ["pdd_acc"],
        "comfy_category": "pdd_acc",
        "size_gb": 1.3,
        "url": "https://huggingface.co/alibaba-pai/MiniMax-H3-Acc-LoRAs/resolve/main/MiniMax-H3-Ref2VA-Acc-8Step.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "MiniMax-H3-Ref2VA-Acc-8Step.safetensors",
            "minimax_h3_ref2va_pdd_acc_8step_comfyui.safetensors",
        ],
    },
    "MiniMax-H3-FL2VA-Acc-8Step.safetensors": {
        "name": "MiniMax-H3-FL2VA-Acc-8Step.safetensors",
        "title": "MiniMax H3 FL2VA PDD-Acc 8-Step LoRA (Alibaba-PAI • Optional)",
        "description": "Optionale 8-Step PDD-Acc LoRA für FL2VA Root-I2V (benötigt ComfyUI-MiniMax-H3-PDD-Acc; Ordner models/pdd_acc/)",
        "description_en": "Optional 8-step PDD-Acc LoRA for FL2VA Root-I2V (requires ComfyUI-MiniMax-H3-PDD-Acc; folder models/pdd_acc/)",
        "directory": "pdd_acc",
        "alt_directories": ["pdd_acc"],
        "comfy_category": "pdd_acc",
        "size_gb": 1.3,
        "url": "https://huggingface.co/alibaba-pai/MiniMax-H3-Acc-LoRAs/resolve/main/MiniMax-H3-FL2VA-Acc-8Step.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "MiniMax-H3-FL2VA-Acc-8Step.safetensors",
            "minimax_h3_fl2va_pdd_acc_8step_comfyui.safetensors",
        ],
    },

    # --- RelayVSR AI 2x Video Upscaler ---
    "relayvsr_x2_lightx2v_int8_convrot.safetensors": {
        "name": "relayvsr_x2_lightx2v_int8_convrot.safetensors",
        "title": "RelayVSR 2x Diffusion Upscaler (INT8)",
        "description": "Schnelles 2x KI-Video-Upscaling (ideal für 480p → 1080p ohne Flimmern)",
        "description_en": "Fast 2x AI video super-resolution backbone (ideal for 480p → 1080p without flicker)",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet"],
        "comfy_category": "unets",
        "size_gb": 5.16,
        "url": "https://huggingface.co/Comfy-Org/RelayVSR/resolve/main/diffusion_models/relayvsr_x2_lightx2v_int8_convrot.safetensors",
        "tier": "relayvsr",
        "optional": False,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },
    "relayvsr_flash_vae_x2_fp32.safetensors": {
        "name": "relayvsr_flash_vae_x2_fp32.safetensors",
        "title": "RelayVSR 2x Flash VAE (FP32)",
        "description": "Flash-Decoder-VAE für detailreiches RelayVSR 2x Video-Upscaling",
        "description_en": "Flash decoder VAE for crisp RelayVSR 2x video reconstruction",
        "directory": "vae",
        "alt_directories": ["vae"],
        "comfy_category": "vaes",
        "size_gb": 0.13,
        "url": "https://huggingface.co/Comfy-Org/RelayVSR/resolve/main/vae/relayvsr_flash_vae_x2_fp32.safetensors",
        "tier": "relayvsr",
        "optional": False,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # --- ReCaVSR 1-Step Streaming Video Upscaler (Wan2.2 TI2V-5B) ---
    "transformer_int8_convrot.safetensors": {
        "name": "transformer_int8_convrot.safetensors",
        "title": "ReCaVSR Streaming Upscaler (INT8 ConvRot + FlashDecoder + Prompt)",
        "description": "1-Step Streaming-Video-Upscaler mit KV-Cache (lädt transformer_int8_convrot.safetensors, flashdecoder.safetensors und prompt.safetensors nach models/recavsr/)",
        "description_en": "1-step streaming video super-resolution with KV cache (downloads transformer_int8_convrot.safetensors, flashdecoder.safetensors, and prompt.safetensors into models/recavsr/)",
        "directory": "recavsr",
        "alt_directories": ["recavsr"],
        "comfy_category": "",
        "size_gb": 6.50,
        "url": "https://huggingface.co/PedroMarinhoDev/ReCaVSR-ComfyUI/resolve/main/recavsr/transformer_int8_convrot.safetensors",
        "companion_files": [
            {
                "name": "flashdecoder.safetensors",
                "url": "https://huggingface.co/kopper/ReCaVSR/resolve/main/flashdecoder.safetensors",
            },
            {
                "name": "prompt.safetensors",
                "url": "https://huggingface.co/kopper/ReCaVSR/resolve/main/prompt.safetensors",
            },
        ],
        "tier": "recavsr",
        "optional": False,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
    },

    # --- MiniMax H3 D-Premium Upscaler & Refiner (2K Two-Pass) ---
    "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors": {
        "name": "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors",
        "title": "MiniMax H3 Open Regenerate 2K Refiner LoRA (Rank 16 BF16)",
        "description": "Pflicht-Refiner-LoRA für D-Premium Pass 2 (1920×1088 2K-Verfeinerung ohne Turbo-LoRA)",
        "description_en": "Required refiner LoRA for D-Premium Pass 2 (1920×1088 2K refinement without Turbo LoRA)",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 0.15,
        "url": "https://huggingface.co/Kijai/MiniMax-H3-experimental/resolve/main/loras/minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors",
        "tier": "h3_d_premium",
        "optional": False,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },
    "minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors": {
        "name": "minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors",
        "title": "MiniMax H3 3D Latent Upscaler (BF16 • D-Premium)",
        "description": "Räumlicher 3D-Latent-Upscaler in BF16 (RTX 3090 / Ampere+) für D-Premium Pass 2",
        "description_en": "Spatial 3D latent upscaler in BF16 (RTX 3090 / Ampere+) for D-Premium Pass 2",
        "directory": "latent_upscale_models",
        "alt_directories": ["latent_upscale_models"],
        "comfy_category": "latent_upscale_models",
        "size_gb": 0.64,
        "url": "https://huggingface.co/LBH-123-AI/Minimax_h3_latent_Upscaler/resolve/main/minimax_h3_latent_upscaler_3d_conv_v1/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors",
        "tier": "h3_d_premium",
        "optional": False,
        "recommended_for": ["12gb", "16gb", "24gb"],
        "alternatives": [
            "minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors",
            "minimax_h3_latent_upscaler_3d_bf16.safetensors",
        ],
    },
    "H3-Causal-Upsampler": {
        "name": "model.safetensors",
        "subdir": "H3-Causal-Upsampler",
        "title": "H3 Causal Upsampler (FP32 • HQ Pass 2 • Optional)",
        "description": "Kausaler, streamfähiger Latent-Upscaler (HQ-Option aus VRGDG-Workflows) für Pass 2. Lädt model.safetensors + config.json nach latent_upscale_models/H3-Causal-Upsampler/ (benötigt Node H3-Causal-Upsampler).",
        "description_en": "Causal streaming latent upscaler (HQ option from VRGDG workflows) for Pass 2. Downloads model.safetensors + config.json into latent_upscale_models/H3-Causal-Upsampler/ (requires H3-Causal-Upsampler node).",
        "directory": "latent_upscale_models",
        "alt_directories": ["latent_upscale_models"],
        "comfy_category": "latent_upscale_models",
        "size_gb": 0.73,
        "url": "https://huggingface.co/yunfengWu/H3_Causal_Upsampler/resolve/main/model.safetensors",
        "companion_files": [
            {
                "name": "config.json",
                "url": "https://huggingface.co/yunfengWu/H3_Causal_Upsampler/resolve/main/config.json",
            }
        ],
        "tier": "h3_d_premium",
        "tiers": ["h3_d_premium", "minimax_h3", "minimax_h3_hq"],
        "optional": True,
        "recommended_for": ["16gb", "24gb"],
    },
    "minimax_h3_ref2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors": {
        "name": "minimax_h3_ref2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors",
        "title": "MiniMax H3 Ref2V 8-Step Turbo LoRA (BF16 • D-Premium Pass 1)",
        "description": "Exakte 8-Step Ref2V Turbo-LoRA ausschließlich für D-Premium Pass 1",
        "description_en": "Exact 8-step Ref2V Turbo LoRA used exclusively for D-Premium Pass 1",
        "directory": "loras",
        "alt_directories": ["loras"],
        "comfy_category": "loras",
        "size_gb": 1.82,
        "url": "https://huggingface.co/lightx2v/Minimax-h3-Turbo/resolve/main/minimax_h3_ref2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors",
        "tier": "h3_d_premium",
        "optional": False,
        "recommended_for": ["12gb", "16gb", "24gb"],
    },
    "MelBandRoformer_fp16.safetensors": {
        "name": "MelBandRoformer_fp16.safetensors",
        "title": "MelBandRoFormer Vocals (FP16 • Lipsync Vocal-Isolation)",
        "description": "Isoliert saubere Vocals aus Musik-Tracks für präziseres H3-Scene-Continuation-Lipsync (benötigt Node ComfyUI-MelBandRoFormer)",
        "description_en": "Isolates clean vocals from music tracks for sharper H3 Scene Continuation lipsync (requires ComfyUI-MelBandRoFormer node)",
        "directory": "diffusion_models",
        "alt_directories": ["diffusion_models", "unet", "melbandroformer"],
        "comfy_category": "unets",
        "size_gb": 0.46,
        "url": "https://huggingface.co/Kijai/MelBandRoFormer_comfy/resolve/main/MelBandRoformer_fp16.safetensors",
        "tier": "minimax_h3",
        "optional": True,
        "recommended_for": ["8gb", "12gb", "16gb", "24gb"],
        "alternatives": [
            "MelBandRoformer_fp16.safetensors",
            "MelBandRoformer_fp32.safetensors",
            "mel_band_roformer_vocals_fp16.safetensors",
        ],
    },
}


def _wsl_to_win_path(p_str: str) -> str:
    """Convert a WSL Linux path (/home/..., /mnt/c/...) to a Windows-accessible path when running on Windows."""
    s = str(p_str or "").strip()
    if not s or sys.platform != "win32" or not s.startswith("/"):
        return s
    if s in _WSL_PATH_CACHE:
        return _WSL_PATH_CACHE[s]
    m = re.match(r"^/mnt/([a-zA-Z])/(.*)$", s)
    if m:
        win_p = f"{m.group(1).upper()}:\\{m.group(2).replace('/', os.sep)}"
        _WSL_PATH_CACHE[s] = win_p
        return win_p
    try:
        no_win = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        res = subprocess.run(
            ["wsl", "wslpath", "-w", s],
            capture_output=True, text=True, timeout=3, creationflags=no_win,
        )
        if res.returncode == 0 and res.stdout.strip():
            win_p = res.stdout.strip()
            _WSL_PATH_CACHE[s] = win_p
            return win_p
    except Exception:
        pass
    return s


def _extract_yaml_base_paths(yaml_text: str) -> List[str]:
    """Extract non-commented base_path values from ComfyUI extra_model_paths.yaml."""
    paths: List[str] = []
    for raw_line in (yaml_text or "").splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("base_path:"):
            pv = stripped.split(":", 1)[1].strip().strip("'\"")
            if pv:
                win_pv = _wsl_to_win_path(pv)
                if win_pv not in paths:
                    paths.append(win_pv)
    return paths


def _find_extra_model_paths_yaml(comfy_base_dir: Optional[str] = None) -> Optional[str]:
    """Locate ComfyUI's extra_model_paths.yaml on native Windows or WSL."""
    candidates: List[str] = []
    if comfy_base_dir:
        resolved = _wsl_to_win_path(comfy_base_dir)
        if resolved and os.path.isdir(resolved):
            parent = os.path.dirname(resolved.rstrip("\\/"))
            candidates.append(os.path.join(resolved, "extra_model_paths.yaml"))
            if parent and parent != resolved:
                candidates.append(os.path.join(parent, "extra_model_paths.yaml"))
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    if sys.platform == "win32":
        try:
            no_win = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
            res = subprocess.run(
                ["wsl", "find", "/home", "-maxdepth", "4", "-name", "extra_model_paths.yaml"],
                capture_output=True, text=True, timeout=5, creationflags=no_win,
            )
            if res.returncode == 0 and res.stdout:
                for line in res.stdout.splitlines():
                    win_yaml = _wsl_to_win_path(line.strip())
                    if win_yaml and os.path.isfile(win_yaml):
                        return win_yaml
        except Exception:
            pass
    return None


def ensure_extra_model_paths_entry(subdir: str, comfy_base_dir: Optional[str] = None) -> bool:
    """Ensure `subdir` is registered under the primary base_path section of extra_model_paths.yaml.

    Only updates an existing extra_model_paths.yaml; never creates one from scratch.
    Returns True if the entry already existed or was successfully added.
    """
    key = str(subdir or "").strip().strip("/\\")
    if not key or "/" in key or "\\" in key or ":" in key:
        return False

    yaml_path = _find_extra_model_paths_yaml(comfy_base_dir)
    if not yaml_path:
        return False

    try:
        with open(yaml_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except Exception:
        return False

    lines = raw.splitlines()
    sections: List[dict] = []
    cur: Optional[dict] = None

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" \t"))
        if indent == 0 and stripped.endswith(":"):
            if cur is not None:
                sections.append(cur)
            cur = {"base_path": "", "keys": set(), "last_idx": idx, "indent": "  "}
        elif cur is not None and ":" in stripped:
            k_name, k_val = stripped.split(":", 1)
            k_clean = k_name.strip().lower()
            cur["last_idx"] = idx
            if indent > 0:
                cur["indent"] = line[:indent]
            if k_clean == "base_path":
                cur["base_path"] = k_val.strip().strip("'\"")
            else:
                cur["keys"].add(k_clean)
    if cur is not None:
        sections.append(cur)

    active = next((s for s in sections if s["base_path"] and key.lower() in s["keys"]), None)
    if active is not None:
        return True

    active = next((s for s in sections if s["base_path"]), None)
    if active is None:
        return False

    insert_at = active["last_idx"] + 1
    indent_str = active.get("indent") or "  "
    lines.insert(insert_at, f"{indent_str}{key}: {key}")
    new_text = "\n".join(lines) + ("\n" if raw.endswith("\n") or not lines else "")

    try:
        with open(yaml_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)
        print(f"[VideoModels] Added '{key}: {key}' to {yaml_path}")
        return True
    except Exception as ex:
        print(f"[VideoModels] Failed to update {yaml_path}: {ex}")
        return False


def get_disk_free_gb(path: str) -> float:
    """Returns free space in GB on the drive/share where path is located."""
    try:
        abs_path = os.path.abspath(path)
        target = abs_path if os.path.exists(abs_path) else (os.path.splitdrive(abs_path)[0] or abs_path)
        total, used, free = shutil.disk_usage(target)
        return round(free / (1024 ** 3), 2)
    except Exception:
        return 0.0


def check_models_status(
    comfy_base_dir: Optional[str] = None,
    custom_target_dir: Optional[str] = None,
    tier: str = "minimax_h3",
    comfy_available: Optional[dict] = None,
    lang: str = "de",
    include_optional: bool = False,
) -> dict:
    raw_models = [
        m for m in KNOWN_VIDEO_MODELS.values()
        if (m.get("tier") == tier or tier in m.get("tiers", []))
        and (include_optional or not m.get("optional", False))
    ]
    models_to_check = []
    is_en = str(lang or "").lower().startswith("en")
    for m in raw_models:
        m_copy = dict(m)
        if is_en and m.get("description_en"):
            m_copy["description"] = m["description_en"]
        models_to_check.append(m_copy)

    search_dirs: List[str] = []

    def _add_search_dir(p: str) -> None:
        if p and p not in search_dirs:
            search_dirs.append(p)

    # 1. Custom user directory from Settings (supports native Windows & WSL paths)
    if custom_target_dir and custom_target_dir.strip():
        c_clean = _wsl_to_win_path(custom_target_dir.strip())
        c_models = os.path.join(c_clean, "models")
        has_direct_subdirs = any(
            os.path.isdir(os.path.join(c_clean, d))
            for d in ("checkpoints", "text_encoders", "diffusion_models", "vae", "loras")
        )
        if os.path.isdir(c_models) and not has_direct_subdirs:
            _add_search_dir(c_models)
            _add_search_dir(c_clean)
        else:
            _add_search_dir(c_clean)
            _add_search_dir(c_models)

    # 2. ComfyUI Base Directory & extra_model_paths.yaml (native Windows & WSL)
    resolved_comfy_base = _wsl_to_win_path(comfy_base_dir.strip()) if comfy_base_dir and comfy_base_dir.strip() else ""
    yaml_base_dirs: List[str] = []
    comfy_model_dirs: List[str] = []

    if resolved_comfy_base and os.path.isdir(resolved_comfy_base):
        if os.path.basename(resolved_comfy_base.rstrip("/\\")).lower() == "models":
            comfy_model_dirs.append(resolved_comfy_base)
        else:
            comfy_model_dirs.append(os.path.join(resolved_comfy_base, "models"))
            comfy_model_dirs.append(os.path.join(resolved_comfy_base, "ComfyUI", "models"))
            try:
                from comfy_client import _find_subfolder_recursive
                nested_models = _find_subfolder_recursive(resolved_comfy_base, "models", max_depth=4)
                if nested_models and nested_models not in comfy_model_dirs:
                    comfy_model_dirs.append(nested_models)
            except Exception:
                pass
            parent_dir = os.path.dirname(resolved_comfy_base)
            for yaml_f in [
                os.path.join(resolved_comfy_base, "extra_model_paths.yaml"),
                os.path.join(parent_dir, "extra_model_paths.yaml") if parent_dir else "",
            ]:
                if yaml_f and os.path.isfile(yaml_f):
                    try:
                        with open(yaml_f, "r", encoding="utf-8", errors="ignore") as yf:
                            for pv in _extract_yaml_base_paths(yf.read()):
                                if os.path.isdir(pv):
                                    yaml_base_dirs.append(pv)
                                    yaml_base_dirs.append(os.path.join(pv, "models"))
                    except Exception:
                        pass

    # Fallback: probe WSL ~/ComfyUI or ~/comfyui extra_model_paths.yaml on Windows if none found yet
    if sys.platform == "win32" and not yaml_base_dirs:
        global _WSL_YAML_CACHE
        now_ts = time.time()
        if (now_ts - _WSL_YAML_CACHE[0]) < 60.0:
            yaml_base_dirs.extend(_WSL_YAML_CACHE[1])
        else:
            found_wsl_yaml: List[str] = []
            try:
                no_win = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
                res = subprocess.run(
                    ["wsl", "find", "/home", "-maxdepth", "4", "-name", "extra_model_paths.yaml"],
                    capture_output=True, text=True, timeout=5, creationflags=no_win,
                )
                if res.returncode == 0 and res.stdout:
                    for line in res.stdout.splitlines():
                        yaml_win = _wsl_to_win_path(line.strip())
                        if yaml_win and os.path.isfile(yaml_win):
                            with open(yaml_win, "r", encoding="utf-8", errors="ignore") as yf:
                                for pv in _extract_yaml_base_paths(yf.read()):
                                    if os.path.isdir(pv):
                                        found_wsl_yaml.append(pv)
                                        found_wsl_yaml.append(os.path.join(pv, "models"))
                            if found_wsl_yaml:
                                break
            except Exception:
                pass
            _WSL_YAML_CACHE = (now_ts, found_wsl_yaml)
            yaml_base_dirs.extend(found_wsl_yaml)

    # Prefer explicit extra_model_paths.yaml base_path as primary target over comfy_base_dir/models
    for yd in yaml_base_dirs:
        _add_search_dir(yd)
    for cd in comfy_model_dirs:
        _add_search_dir(cd)

    # 3. Environment Variables
    for env_key in ("COMFYUI_PATH", "COMFY_HOME"):
        if os.environ.get(env_key) and os.path.isdir(os.environ[env_key]):
            _add_search_dir(os.path.join(os.environ[env_key], "models"))

    # 4. Local App models fallback (Permanent directory, never temp _MEIPASS!)
    if getattr(sys, "frozen", False):
        app_root = os.path.dirname(os.path.abspath(sys.executable))
    else:
        app_root = os.path.dirname(os.path.abspath(__file__))
    local_models_dir = os.path.abspath(os.path.join(app_root, "models"))
    _add_search_dir(local_models_dir)

    resolved_root = search_dirs[0] if search_dirs else local_models_dir
    try:
        os.makedirs(resolved_root, exist_ok=True)
    except Exception:
        pass

    present = []
    missing = []
    total_missing_size = 0.0

    subfolders_to_try = ["", "MINIMAX", "MINIMAX H3", "minimax_h3", "minimax"]

    def _find_model_entry(model: dict) -> Optional[dict]:
        fname = model["name"]
        subdir = str(model.get("subdir") or "").strip().strip("/\\")
        cat_dirs = model.get("alt_directories", [model["directory"]])
        alt_names = model.get("alternatives", [fname])
        alt_names_lower = {a.lower(): a for a in alt_names}

        if comfy_available and isinstance(comfy_available, dict):
            comfy_cat = model.get("comfy_category", "")
            avail_list = comfy_available.get(comfy_cat, [])
            for item in avail_list:
                item_norm = str(item).replace("\\", "/")
                base_lower = os.path.basename(item_norm).lower()
                if subdir and subdir.lower() not in item_norm.lower():
                    continue
                if base_lower in alt_names_lower:
                    return {**model, "name": item_norm, "local_path": f"ComfyUI ({item_norm})"}

        for s_root in search_dirs:
            if not os.path.isdir(s_root):
                continue
            for c_dir in cat_dirs + [""]:
                base_cat = os.path.join(s_root, c_dir) if c_dir else s_root
                if not os.path.isdir(base_cat):
                    continue
                if subdir:
                    folder = os.path.join(base_cat, subdir)
                    for candidate in alt_names:
                        cp = os.path.join(folder, candidate)
                        if os.path.isfile(cp) and os.path.getsize(cp) > 1024 * 1024:
                            return {**model, "name": f"{subdir}/{candidate}", "local_path": cp}
                    continue
                for sub in subfolders_to_try:
                    folder = os.path.join(base_cat, sub) if sub else base_cat
                    for candidate in alt_names:
                        cp = os.path.join(folder, candidate)
                        if os.path.isfile(cp) and os.path.getsize(cp) > 1024 * 1024:
                            return {**model, "name": candidate, "local_path": cp}
                try:
                    for root_w, dirs_w, files_w in os.walk(base_cat):
                        rel_w = os.path.relpath(root_w, base_cat)
                        rel_depth = 0 if rel_w == "." else rel_w.count(os.sep) + 1
                        if rel_depth > 4:
                            dirs_w[:] = []
                            continue
                        for f_name in files_w:
                            if f_name.lower() in alt_names_lower:
                                cp = os.path.join(root_w, f_name)
                                if os.path.isfile(cp) and os.path.getsize(cp) > 1024 * 1024:
                                    return {**model, "name": f_name, "local_path": cp}
                except Exception:
                    pass
        return None

    for model in models_to_check:
        found_entry = _find_model_entry(model)
        if found_entry:
            present.append(found_entry)
        else:
            missing.append(model)
            total_missing_size += model.get("size_gb", 0.0)

    optional_raw = [
        {**m, "model_key": k} for k, m in KNOWN_VIDEO_MODELS.items()
        if (m.get("tier") == tier or tier in m.get("tiers", []))
        and m.get("optional", False)
    ]
    optional_present = []
    optional_missing = []
    for m in optional_raw:
        m_copy = dict(m)
        if is_en and m.get("description_en"):
            m_copy["description"] = m["description_en"]
        found_opt = _find_model_entry(m_copy)
        if found_opt:
            optional_present.append(found_opt)
        else:
            optional_missing.append(m_copy)

    free_gb = get_disk_free_gb(resolved_root)
    has_space = free_gb >= (total_missing_size + 2.0) if missing else True

    return {
        "tier": tier,
        "is_ready": len(missing) == 0,
        "total_models": len(models_to_check),
        "present_count": len(present),
        "missing_count": len(missing),
        "present_models": present,
        "missing_models": missing,
        "optional_present_models": optional_present,
        "optional_missing_models": optional_missing,
        "total_download_size_gb": round(total_missing_size, 2),
        "target_dir": resolved_root,
        "free_space_gb": free_gb,
        "has_sufficient_space": has_space,
    }
