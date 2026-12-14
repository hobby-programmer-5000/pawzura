"""Explicit setup and original-artwork flow, independent of vector trait controls."""
import time
import threading
from PySide6.QtCore import QThread, Signal, Qt, QUrl, QTimer
from PySide6.QtGui import QDesktopServices, QPainter, QColor, QPen
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel,
                               QPlainTextEdit, QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget, QLayout, QProgressBar, QSizePolicy)
from .art_client import TIERS, catalog, generate_artwork, prepare_artwork, source_dir
from .artwork import store_artwork, validate_png
from .characters import GenerationError, MAX_PROMPT
from .art_policy import review_error_info
from .config import default_character, safe_character
from .pet import CharacterPreview
from .theme import apply_theme, make_card, make_collapsible, make_helper_label, make_section_title, set_status_kind, style_rich_links

TEXT = {
    "en": {
        "title": "Creative artwork · optional GPU mode",
        "motion_cleanup_failed": "Worker release could not be verified. Restart Pawzura before preparing another model. Your previous character is retained.",
        "motion_missing": "The saved 3D motion pack is missing or corrupt; the original 2D artwork is shown. Prepare motion again or return to the original.",
        "motion_mouth": "3D frames contain their own mouth anchors. To adjust the original bite point, return to 2D, click the mouth, then prepare again.",
        "motion_3d": "Prepare 3D motion · 8 GB · pose-assisted",
        "motion_quality_label": "3D snapshots and staged refinement",
        "motion_quality_standard": "Standard · 24 multi-elevation snapshots + 128³ mesh + geodesic/DQS rig",
        "motion_quality_high": "High detail · 36 multi-elevation snapshots + 128³ mesh (slower)",
        "motion_quality_sdxl": "Staged SDXL multi-view · TripoSR → sequential SDXL side/back polish (slowest)",
        "motion_extra_label": "Optional angle snapshots (leave blank to auto-build from the front view; attach extra PNGs only if you have them)",
        "motion_extra_left": "Add left view…",
        "motion_extra_right": "Add right view…",
        "motion_extra_back": "Add back view…",
        "motion_extra_clear": "Clear extra views",
        "motion_extra_status": "Extra angle views attached: {views}",
        "motion_extra_invalid": "Could not attach image: select a valid PNG up to 1024×1024 px and 8 MB.",
        "motion_refining": "Refining side/back snapshots sequentially with SDXL · {completed}/{total}",
        "motion_help": "Experimental: first use downloads ~1.7 GB of MIT TripoSR weights and small runtime libraries. Multi-elevation snapshots + crisp source projection build a 128³ mesh, then VRAM-matched ViTPose (base / large / huge) + mesh-graph geodesic bone heat + Dual Quaternion Skinning animate a 22+ bone articulated rig with spring secondary motion. Each heavy worker exits before the next.",
        "motion_view": "Preview motion", "motion_original": "Return to original 2D artwork",
        "motion_cancel": "Cancel preparation", "motion_stopping": "Stopping this preparation worker… your previous character is retained.",
        "motion_done": "Pose-assisted 3D clips prepared. Inspect each preview, then Use this character → Save settings. Facial corrections are procedural; quality is not guaranteed.",
        "motion_downloading": "Preparing pinned 3D/pose models · {completed}/{total}",
        "motion_reconstructing": "Reconstructing one 3D scene locally…",
        "motion_views": "Rendering consistent reference views · {completed}/{total}",
        "motion_rigging": "Previous GPU worker exited. Estimating joints and skin weights on CPU…",
        "motion_baking": "Rig worker exited. Baking transparent motion frames · {completed}/{total}",
        "motion_validating": "Checking source identity, frame checksums and mouth anchors…",
        "motion_cached": "Reusing a verified completed stage…",
        "motion_gpu_required": "This experimental path requires an NVIDIA CUDA GPU with at least 8 GB VRAM. The prior character is retained.",
        "motion_not_prepared": "The optional 3D runtime/source is missing or corrupt. Run preparation again; verified stages and your character are retained.",
        "motion_download_failed": "A pinned model/source download failed verification. Check internet/disk space and retry preparation. No character was replaced.",
        "motion_reconstruction_failed": "A usable 3D scene could not be reconstructed. Try a clear single full-body character with separated limbs.",
        "motion_pose_uncertain": "Humanoid joints or skin weights could not be fitted reliably. Use the original 2D artwork or try a clearer front-facing design. This path does not support arbitrary anatomy.",
        "motion_runtime_failed": "3D preparation failed. Your previous character is retained. Check available memory/runtime setup and retry; verified stages are reused.",
        "motion_source_missing": "The approved source image is missing or changed. Restore it or generate a new character.",
        "art_model_busy": "Another model preparation is still running or releasing its worker. Wait for it to finish, then retry.",
        "art_cancelled": "Preparation cancelled. Your previous character and verified stages are retained.",
        "intro": "Generate an actual image with a different silhouette, hair, clothes and materials. This is separate from the Qwen trait designer. NVIDIA CUDA is required; capacity is a guide, not a guarantee.",
        "tier": "GPU VRAM guide",
        "license": "Model: {repo}\n{license} · image download {download}, plus ~3.9 GB review/motion models and ~4 GB runtime. Allow 25 GB disk space; system RAM 16 GB minimum / 32 GB recommended for SDXL.\n{size} px · CPU offload: {offload}. 2/6 GB guides are especially slow. Other running models also use VRAM.",
        "read": 'Before using this advanced model, read its <a href="{url}">original license and use restrictions</a>. App code is MIT; model weights are not MIT or OSI-approved open source. No weights are bundled. Commercial use remains subject to the model license; this is not legal clearance for an output.',
        "agree": "I have reviewed the selected model's license and will request only original, family-friendly characters.",
        "prepare": "1. Prepare runtime and selected models (large download)",
        "setup": "Install/start Ollama first. Preparation installs an isolated Python 3.12/CUDA runtime and downloads the selected image model, CPU safety/cutout models, a VRAM-matched ViTPose joint helper (base on <8 GB / CPU, large on 8 GB+, huge on 12 GB+), Qwen2.5 1.5B and Qwen3-VL 2B. Internet is needed for setup; descriptions and images stay local. No administrator rights or global PATH change needed. Retry Preparation after a failed download.",
        "prompt": "2. Describe an original character (required, at most 2,000 characters)",
        "example": "Solo single chibi astronomer, upright full-body front view centered on plain white background. Short turquoise hair, smiling face, cream long sleeves, cropped navy vest with crescent brooch, slate pants, copper boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "examples": "Motion-friendly drawing examples",
        "example_astronomer": "Chibi astronomer",
        "example_courier": "Woodland courier",
        "example_gardener": "Clockwork gardener",
        "example_mechanic": "Cloud mechanic",
        "example_otter": "Forest otter explorer",
        "example_hunter": "Status-window shadow hunter (LitRPG)",
        "example_villainess": "Strategic villainess noble (Otome Isekai)",
        "example_artisan": "Isekai bookshop artisan (Reincarnation)",
        "example_supporter": "Banished herbalist supporter (Slow-life)",
        "example_mastermind": "Quiet mastermind scholar (Misunderstanding)",
        "example_cyberpunk": "Cyberpunk netrunner hacker (Cyberpunk)",
        "example_solarpunk": "Solarpunk eco-tinker (Solarpunk)",
        "example_cozy": "Retired adventurer barista (Cozy Fantasy)",
        "example_occult": "Night-watch occult detective (Urban Fantasy)",
        "example_conductor": "Galactic train conductor (Classic Fantasy)",
        "mechanic_prompt": "Solo single chibi cloud mechanic, upright full-body front view centered on plain white background. Short fluffy ivory curls, lavender brows, smiling face, cream long sleeves, saffron vest, plum pants, turquoise boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "courier_prompt": "Solo single chibi woodland courier, upright full-body front view centered on plain white background. Short chestnut hair, smiling face, cream sleeves, short apricot coat with leaf pin, dark teal pants, brown boots. Arms held apart with visible empty hands, separated legs, wide margins.",
        "gardener_prompt": "Solo single chibi clockwork gardener, upright full-body front view centered on plain white background. Short copper hair, smiling face, cream sleeves, cropped moss-green overalls with flower pin, olive pants, russet boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "otter_prompt": "Solo single chibi otter explorer, upright full-body front view standing on two feet on plain white background. Round ears, cream muzzle, smiling face, light brown fur, mint vest, short cream sleeves, dark brown empty paws apart, separated legs in teal boots, short tail, wide margins.",
        "hunter_prompt": "Solo single chibi shadow hunter, upright full-body front view centered on plain white background. Short silver hair, ruby eyes, calm expression, fitted charcoal sleeves, cropped midnight-blue hunter vest with glowing cyan rune emblem, dark slate pants, black tactical boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "villainess_prompt": "Solo single chibi villainess noble lady, upright full-body front view centered on plain white background. Short lavender twin drill curls, confident smile, cream ruffled sleeves, cropped crimson velvet waistcoat with gold rose brooch, tailored dark plum breeches, ivory ankle boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "artisan_prompt": "Solo single chibi bookshop artisan, upright full-body front view centered on plain white background. Short deep-blue hair with gold hairpin, cheerful face, rolled cream sleeves, cropped amber leather apron vest with quill badge, navy trousers, warm brown boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "supporter_prompt": "Solo single chibi herbalist supporter, upright full-body front view centered on plain white background. Short sage-green hair, gentle smile, cream linen sleeves, cropped chestnut utility vest with herb pouch belt, olive cargo pants, russet leather boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "mastermind_prompt": "Solo single chibi mastermind scholar, upright full-body front view centered on plain white background. Short jet-black tousled hair, gold and violet heterochromia eyes, composed smile, fitted silver-trimmed black tunic, antique chess knight lapel pin, charcoal pants, crimson boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "cyberpunk_prompt": "Solo single chibi cyberpunk netrunner, upright full-body front view centered on plain white background. Short neon-pink bob hair, cyan visor goggles on forehead, confident grin, cropped matte-black tech jacket with glowing teal circuit trim, dark gray slim pants, yellow high-top boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "solarpunk_prompt": "Solo single chibi solarpunk tinker, upright full-body front view centered on plain white background. Short warm-bronze wavy hair, bright eyes, friendly smile, cream rolled sleeves, cropped moss-green work vest with stained-glass sunleaf brooch, terracotta pants, brass-buckled brown boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "cozy_prompt": "Solo single chibi tavern barista, upright full-body front view centered on plain white background. Short silver-braided hair, tiny horn buds, warm gentle smile, cream shirt sleeves, cropped cinnamon-brown waist apron with coffee cup pin, slate trousers, sturdy cocoa boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "occult_prompt": "Solo single chibi occult detective, upright full-body front view centered on plain white background. Short tousled ash-blond hair, amber eyes, calm smile, cream shirt sleeves, cropped charcoal detective bolero jacket with silver compass badge, navy slacks, burgundy boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "conductor_prompt": "Solo single chibi galactic train conductor, upright full-body front view centered on plain white background. Short indigo hair, starry golden eyes, gentle smile, fitted cobalt-blue conductor jacket with brass ticket-punch emblem and gold buttons, cream trousers, polished russet boots. Arms held apart with visible empty hands, separated legs, wide white margins.",
        "example_help": "Choose an example, then Insert example. Visible, separated hands and feet help 2D motion and experimental pose-assisted 3D preparation. You can edit the text; generated results vary.",
        "sample": "Insert example", "generate": "Generate artwork", "use": "Use this character", "close": "Close", "guide": "Open detailed setup/license guide",
        "limits": "NSFW and recognizable character/logo replication requests are prohibited. Local prompt review, an image classifier and vision review must all pass. Checks can miss content or reject safe requests; they do not guarantee copyright clearance. Inspect the result before using or publishing it. The 2D editor moves cutout limbs. Optional pose-assisted 3D preparation below infers hidden geometry; inspect its directional clips. Neither route is learned AI video. Trait options cannot repaint this bitmap.",
        "ready": "Ready. Enter an original description and generate. Review may take several minutes; SDXL generation can take much longer on a laptop.",
        "done": "Artwork passed local checks. Inspect it, then Use this character → Save settings in the main window.",
        "mouth": "Click the mouth in the preview to adjust the bite point (cross). The automatic estimate can be inaccurate.",
        "motion": "Edit hand/foot motion…",
        "done_no_motion": "Artwork passed content checks. A reliable limb rig was not found. Open Edit hand/foot motion to prepare the helper or adjust the four areas manually before applying.",
        "art_rigging": "Estimating editable hand/foot motion…",
        "art_pose_downloading": "Downloading the VRAM-matched ViTPose model…",
        "art_pose_unavailable": "The CPU motion helper is unavailable or uncertain. Prepare it in the motion editor or adjust the limb areas manually.",
        "art_installing": "Preparing isolated image runtime… first setup can take tens of minutes.",
        "art_downloading": "Downloading selected image, safety and cutout models… keep this window open.",
        "art_review_models": "Downloading local Ollama review models… keep Ollama running.",
        "art_reviewing": "Reviewing your description locally…",
        "art_summarizing": "Summarizing the approved visual description in English…",
        "art_drawing": "Drawing artwork locally… keep this window open. CPU offload may be slow.",
        "art_loading": "Loading image libraries and model weights…",
        "art_sampling": "Drawing image · step {completed}/{total}",
        "art_decoding": "Decoding the image…",
        "art_scanning": "Checking image safety on the CPU…",
        "art_cutting": "Removing the background on the CPU…",
        "progress_download": "Downloading model groups · {completed}/{total} complete",
        "progress_download_step": "Downloading model groups [{current}/{total}: {name}]…",
        "progress_review_download": "Downloading Ollama review models · {completed}/{total} complete",
        "progress_review_step": "Downloading Ollama review models [{current}/{total}: {name}] · {done} / {total_bytes} ({pct}%) · {status}",
        "progress_review_step_nostat": "Downloading Ollama review models [{current}/{total}: {name}] · {done} / {total_bytes} ({pct}%)",
        "progress_review_step_prep": "Downloading Ollama review models [{current}/{total}: {name}] · {status}",
        "ollama_status_pulling_manifest": "verifying manifest…",
        "ollama_status_downloading": "downloading…",
        "ollama_status_verifying": "verifying checksum…",
        "ollama_status_writing": "writing manifest…",
        "ollama_status_success": "complete",
        "ollama_status_connecting": "connecting…",
        "art_runtime_tool": "Preparing the runtime bootstrap tool…",
        "art_runtime_python": "Preparing isolated Python…",
        "art_runtime_torch": "Downloading/installing PyTorch and CUDA…",
        "art_runtime_packages": "Downloading/installing image libraries…",
        "art_runtime_notices": "Recording installed library licenses…",
        "progress_time": "Elapsed {elapsed} · this stage {stage} · last progress report {quiet} ago",
        "progress_wait": "Still waiting; no progress report for {quiet}. Loading, CPU offload or review can be slow. This alone does not confirm a hang; remaining time is unknown.",
        "progress_complete": "Completed", "progress_stopped": "Stopped",
        "art_timed_out": "Stopped waiting after the time limit. Your previous character is retained. A local review or installer child may still finish in the background. Check Ollama, memory and your connection before retrying.",
        "art_checking": "Reviewing image content locally before saving or displaying it…",
        "busy": "Wait for the current operation to finish before closing. Your current character is retained.",
        "art_description_required": "Enter a description of 1–2,000 characters.",
        "art_prompt_blocked": "The description was rejected by the originality/content check. Use a generic original design without existing characters, logos or sexual/violent details. Avoid restricted terms even in negative instructions.",
        "art_policy_unavailable": "The local review failed or returned invalid data. Keep Ollama running and run Preparation to install both review models. No unchecked artwork was applied.",
        "review_prompt": "Description review", "review_image": "Image review",
        "review_missing": "This exact review model is missing. Run Preparation, or run {command} in PowerShell and wait for success. Your previous character is retained.",
        "review_unreachable": "Cannot reach local Ollama. Start Ollama and retry. Reinstalling the image runtime is unnecessary for a connection failure.",
        "review_timeout": "Ollama did not complete this review in time. Wait for other model work to finish, free memory or shorten the description, then retry. Your previous character is retained.",
        "review_memory": "Ollama reported insufficient memory for this review model. Close other model/GPU workloads and retry. Image-model VRAM selection does not change the review model.",
        "review_service": "Ollama rejected this review request. Update Ollama and check the named model with ollama list, then retry. No unchecked artwork was applied.",
        "review_invalid": "The review returned an invalid structured answer. Retry with the core visual features; update Ollama if it repeats. Do not edit JSON. Your previous character is retained.",
        "review_incomplete": "The review response was cut short before completion. Retry with a shorter description containing the main visual features. This is a response-limit error, not proof that a model is missing. Your previous character is retained.",
        "art_output_blocked": "The image did not pass local safety/originality review. Try a clearer original, family-friendly design. Your previous character is retained.",
        "art_multiple_characters": "The picture appears to contain multiple figures or large separate shapes. It was not applied. Request one centered full-body character standing alone on white, then generate again. Your previous character is retained.",
        "art_not_prepared": "Run Preparation first. The optional image runtime is missing.",
        "art_download_failed": "A model download failed after a bounded retry. Check internet and disk space, then run Preparation again; completed files are reused. No character was replaced.",
        "art_gpu_required": "A supported NVIDIA CUDA GPU is required for this optional mode. Update its driver or use the lightweight trait designer.",
        "art_cutout_failed": "The character could not be separated from its background. Request one full-body character on a plain white background and retry.",
        "art_runtime_failed": "Image runtime/setup failed or timed out. Check your connection, disk space, NVIDIA driver and Ollama installation, then retry Preparation. Use the smaller 2/4 GB guide if needed; see the Creative artwork guide for diagnosis.",
        "model_memory_error": "Not enough memory. Close other GPU workloads or choose a lower guide. SDXL also needs substantial system RAM. Your previous character is retained.",
    },
    "ko": {
        "title": "창작 그림 · 선택형 GPU 모드",
        "motion_cleanup_failed": "실행 프로세스 종료를 확인하지 못했습니다. 다른 모델을 준비하기 전에 Pawzura를 다시 시작하세요. 이전 캐릭터는 유지됩니다.",
        "motion_missing": "저장한 3D 동작 파일이 없거나 손상되어 원본 2D 그림을 표시합니다. 동작을 다시 준비하거나 원본으로 돌아가세요.",
        "motion_mouth": "3D 프레임에는 자체 입 좌표가 있습니다. 원본 깨물기 위치는 2D로 돌아가 입을 클릭한 뒤 다시 준비해 변경하세요.",
        "motion_3d": "3D 움직임 준비 · 8GB · 포즈 추정 보조",
        "motion_quality_label": "3D 스냅샷 · 분할 보정 단계",
        "motion_quality_standard": "표준 · 다각도 스냅샷 24장 + 128³ 메시 + 지오데식/DQS 리깅",
        "motion_quality_high": "고정밀 · 다각도 스냅샷 36장 + 128³ 메시 (더 느림)",
        "motion_quality_sdxl": "분할 SDXL 멀티뷰 · TripoSR → 순차 SDXL 측면/후면 보정 (가장 느림)",
        "motion_extra_label": "선택 각도 스냅샷 (비워도 정면 1장만으로 자동 진행 · 좌/우/후면 PNG가 있을 때만 추가)",
        "motion_extra_left": "왼쪽 시점 추가…",
        "motion_extra_right": "오른쪽 시점 추가…",
        "motion_extra_back": "뒷모습 추가…",
        "motion_extra_clear": "추가 시점 비우기",
        "motion_extra_status": "추가된 각도 스냅샷: {views}",
        "motion_extra_invalid": "PNG 이미지를 불러오지 못했습니다 (1024×1024 이하, 8MB 이하 PNG만 가능).",
        "motion_refining": "SDXL로 측면·후면 스냅샷을 순차 보정 중 · {completed}/{total}",
        "motion_help": "실험 기능: 처음 사용할 때 MIT TripoSR 가중치 약 1.7GB와 작은 실행 라이브러리를 받습니다. 다각도 스냅샷과 원본 고해상도 투영으로 128³ 메시를 만들고, VRAM 사양에 맞춘 ViTPose(base / large / huge) + 메시 지오데식 본 히트 + 듀얼 쿼터니언 스키닝(DQS)으로 22개 이상 관절과 보조 스프링 본을 움직입니다. 각 무거운 작업 프로세스는 종료 후 다음 단계를 시작합니다.",
        "motion_view": "움직임 미리보기", "motion_original": "원래 2D 그림으로 돌아가기",
        "motion_cancel": "준비 취소", "motion_stopping": "이 준비 작업을 종료하고 있습니다… 이전 캐릭터는 유지됩니다.",
        "motion_done": "포즈 추정 보조 3D 클립을 준비했습니다. 각 미리보기 확인 → 이 캐릭터 사용 → 설정 저장을 누르세요. 표정은 절차적 보정이며 품질을 보장하지 않습니다.",
        "motion_downloading": "고정된 3D·포즈 모델 준비 · {completed}/{total}",
        "motion_reconstructing": "로컬에서 하나의 3D 장면을 복원하고 있습니다…",
        "motion_views": "일관된 참고 시점 렌더링 · {completed}/{total}",
        "motion_rigging": "이전 GPU 작업을 종료했습니다. CPU에서 관절·스킨 가중치를 추정합니다…",
        "motion_baking": "리깅 작업을 종료했습니다. 투명 동작 프레임 저장 · {completed}/{total}",
        "motion_validating": "원본 일치·프레임 체크섬·입 접촉점을 검사하고 있습니다…",
        "motion_cached": "검증한 완료 단계를 재사용하고 있습니다…",
        "motion_gpu_required": "이 실험 경로는 VRAM 8GB 이상 NVIDIA CUDA GPU가 필요합니다. 이전 캐릭터는 유지됩니다.",
        "motion_not_prepared": "선택형 3D 실행환경·소스가 없거나 손상됐습니다. 준비를 다시 실행하세요. 검증한 단계와 기존 캐릭터는 유지됩니다.",
        "motion_download_failed": "고정 모델·소스 다운로드 검증에 실패했습니다. 인터넷·디스크를 확인하고 다시 준비하세요. 캐릭터는 교체하지 않았습니다.",
        "motion_reconstruction_failed": "사용할 3D 장면을 복원하지 못했습니다. 손발이 분리된 명확한 전신 캐릭터 하나로 다시 시도하세요.",
        "motion_pose_uncertain": "사람형 관절·스킨 가중치를 확실하게 맞추지 못했습니다. 원래 2D 그림을 사용하거나 더 명확한 정면 디자인으로 시도하세요. 임의의 신체 구조를 지원하는 경로는 아닙니다.",
        "motion_runtime_failed": "3D 준비에 실패했습니다. 이전 캐릭터는 유지됩니다. 가용 메모리·실행환경을 확인해 재시도하면 검증한 단계는 재사용합니다.",
        "motion_source_missing": "승인한 원본 그림이 없거나 변경됐습니다. 복구하거나 캐릭터를 다시 생성하세요.",
        "art_model_busy": "다른 모델 준비가 실행 중이거나 작업을 정리하고 있습니다. 완료된 뒤 다시 시도하세요.",
        "art_cancelled": "준비를 취소했습니다. 이전 캐릭터와 검증한 단계는 유지됩니다.",
        "intro": "실루엣·머리카락·의상·재질이 다른 실제 그림을 생성합니다. Qwen 도형 설계와는 별도입니다. NVIDIA CUDA GPU가 필요하며 VRAM 기준은 실행 보장이 아닙니다.",
        "tier": "GPU VRAM 기준",
        "license": "모델: {repo}\n{license} · 그림 모델 {download}, 별도 검사·움직임용 약 3.9 GB, 실행환경 약 4 GB 다운로드. 디스크 25 GB 여유 권장. 시스템 RAM 최소 16 GB / SDXL은 32 GB 권장.\n{size} px · CPU 분산: {offload}. 2/6 GB 기준은 특히 느립니다. 다른 모델이 점유한 VRAM도 고려하세요.",
        "read": '고급 모델 사용 전 <a href="{url}">원본 라이선스와 이용 제한</a>을 확인하세요. 앱 코드는 MIT이며 모델은 MIT·OSI 승인 오픈소스가 아닙니다. 가중치는 배포본에 포함하지 않습니다. 상업적 이용도 모델의 조건을 따라야 하며 결과물의 권리 확보를 보증하지 않습니다.',
        "agree": "선택한 모델의 라이선스를 확인했으며 독창적이고 전연령에 적합한 캐릭터만 요청하겠습니다.",
        "prepare": "1. 실행환경·선택 모델 준비 (대용량 다운로드)",
        "setup": "먼저 Ollama를 설치하고 실행하세요. 준비 버튼은 격리된 Python 3.12/CUDA 환경, 선택 그림 모델, CPU 안전 검사·배경 제거, GPU VRAM 용량에 맞춘 ViTPose 관절 모델(8GB 미만 base · 8GB+ large · 12GB+ huge), Qwen2.5 1.5B·Qwen3-VL 2B를 설치합니다. 설치에는 인터넷이 필요하며 설명·그림은 로컬에서 처리합니다. 관리자 권한이나 전역 PATH 변경은 필요 없습니다. 다운로드 실패 시 준비를 다시 누르세요.",
        "prompt": "2. 독창적인 캐릭터 설명 (필수 · 최대 2,000자)",
        "example": "독창적인 작은 SD 천문학자 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 청록색 머리, 웃는 얼굴, 크림색 긴 소매, 짧은 남색 조끼, 초승달 브로치, 슬레이트 바지, 구리색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "examples": "움직임에 적합한 그림 예시",
        "example_astronomer": "작은 SD 천문학자",
        "example_courier": "숲속 배달부",
        "example_gardener": "태엽 정원사",
        "example_mechanic": "구름 정비사",
        "example_otter": "숲 탐험가 수달",
        "example_hunter": "상태창 그림자 헌터 (헌터물·LitRPG)",
        "example_villainess": "전략가 악역 영애 (로맨스 판타지)",
        "example_artisan": "이세계 책공방 장인 (이세계 전생물)",
        "example_supporter": "추방된 만능 약초사 (추방·슬로우라이프)",
        "example_mastermind": "착각계 흑막 마도학도 (착각계)",
        "example_cyberpunk": "사이버펑크 넷러너 해커 (사이버펑크)",
        "example_solarpunk": "솔라펑크 태양광 수리공 (솔라펑크)",
        "example_cozy": "은퇴 모험가 카페 바리스타 (코지 판타지)",
        "example_occult": "야경 오컬트 탐정 (어번 판타지)",
        "example_conductor": "은하철도 별빛 차장 (고전 환상문학)",
        "mechanic_prompt": "독창적인 작은 SD 구름 정비사 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧고 풍성한 상아색 곱슬머리, 연보라 눈썹, 웃는 얼굴, 크림색 긴 소매, 짧은 샛노란 조끼, 자주색 바지, 청록색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "courier_prompt": "독창적인 작은 SD 숲속 배달부 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 밤색 머리, 웃는 얼굴, 크림색 긴 소매, 짧은 살구색 코트, 나뭇잎 핀, 진한 청록색 바지, 갈색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "gardener_prompt": "독창적인 작은 SD 태엽 정원사 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 구릿빛 머리, 웃는 얼굴, 크림색 긴 소매, 짧은 이끼색 멜빵바지, 꽃 장식, 올리브 바지, 적갈색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "otter_prompt": "독창적인 작은 SD 수달 탐험가 한 마리. 단순한 흰 배경 중앙에 두 발로 똑바로 선 정면 전신. 둥근 귀, 크림색 주둥이, 웃는 얼굴, 연한 갈색 털, 민트색 조끼, 크림색 짧은 소매, 짙은 갈색 빈 양손, 청록색 둥근 부츠, 옆으로 살짝 보이는 짧은 꼬리. 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "hunter_prompt": "독창적인 작은 SD 상태창 그림자 헌터 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 은빛 머리, 붉은 눈동자, 침착한 표정, 차콜색 긴 소매, 청록색 룬 문장 배지가 달린 짧은 남색 헌터 조끼, 슬레이트 바지, 검정색 전술 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "villainess_prompt": "독창적인 작은 SD 전략가 악역 영애 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 연보라 트윈 드릴 롤머리, 당당한 미소, 크림색 프릴 긴 소매, 금색 장미 브로치가 달린 짧은 진홍색 벨벳 조끼, 단정한 자주색 승마 바지, 상아색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "artisan_prompt": "독창적인 작은 SD 이세계 책공방 장인 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 금색 머리핀을 꽂은 짧은 남색 머리, 밝게 웃는 얼굴, 걷어 올린 크림색 소매, 깃펜 배지가 달린 짧은 호박색 가죽 앞치마 조끼, 남색 바지, 갈색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "supporter_prompt": "독창적인 작은 SD 추방된 만능 약초사 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 초록색 머리, 온화한 미소, 크림색 린넨 긴 소매, 작은 약초 주머니 벨트와 짧은 밤색 다용도 조끼, 올리브 바지, 적갈색 가죽 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "mastermind_prompt": "독창적인 작은 SD 착각계 흑막 마도학도 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 검정색 머리, 금색과 보라색 오드아이, 여유로운 미소, 은색 테두리의 단정한 검정색 튜닉 상의, 체스 나이트 옷깃 핀, 차콜색 바지, 진홍색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "cyberpunk_prompt": "독창적인 작은 SD 사이버펑크 넷러너 해커 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 분홍색 단발머리, 이마에 올린 청록색 바이저 고글, 자신감 있는 미소, 청록색 회로 선이 빛나는 짧은 검정색 테크 재킷, 회색 바지, 노란색 하이탑 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "solarpunk_prompt": "독창적인 작은 SD 솔라펑크 태양광 수리공 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 구릿빛 웨이브 머리, 밝게 웃는 얼굴, 걷어 올린 크림색 소매, 스테인드글라스 태양 잎사귀 브로치가 달린 짧은 이끼색 작업 조끼, 테라코타 바지, 황동 버클 갈색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "cozy_prompt": "독창적인 작은 SD 은퇴 모험가 카페 바리스타 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 은색 땋은 머리, 작고 둥근 뿔, 다정한 미소, 크림색 셔츠 소매, 커피잔 배지가 달린 짧은 계피색 앞치마 조끼, 슬레이트 바지, 튼튼한 갈색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "occult_prompt": "독창적인 작은 SD 야경 오컬트 탐정 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 금빛 머리, 호박색 눈동자, 차분한 미소, 크림색 셔츠 소매, 은색 나침반 배지가 달린 짧은 차콜색 탐정 재킷, 남색 바지, 진홍색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "conductor_prompt": "독창적인 작은 SD 은하철도 별빛 차장 한 명. 단순한 흰 배경 중앙에 똑바로 선 정면 전신. 짧은 남색 머리, 금빛 눈동자, 다정한 미소, 황동 검표 배지와 금색 단추가 달린 파란색 차장 제복 상의, 크림색 바지, 적갈색 부츠. 양팔을 벌려 빈 두 손이 보이고 두 다리 사이가 떨어진 넉넉한 여백의 깔끔한 일러스트.",
        "example_help": "예시 선택 후 ‘예시 넣기’를 누르세요. 손발이 가려지지 않고 떨어져 있으면 2D 움직임과 실험용 포즈 추정 보조 3D 준비에 도움이 됩니다. 설명은 자유롭게 고칠 수 있으며 생성 결과는 달라질 수 있습니다.",
        "sample": "예시 넣기", "generate": "그림 생성", "use": "이 캐릭터 사용", "close": "닫기", "guide": "자세한 설치·라이선스 안내 열기",
        "limits": "NSFW 및 식별 가능한 기존 캐릭터·로고 복제 요청은 금지합니다. 로컬 요청 검사·이미지 분류·비전 검사를 모두 통과해야 합니다. 검사 누락이나 정상 요청의 오차단이 있을 수 있으며 저작권 검증을 보장하지 않습니다. 사용·공개 전에 직접 확인하세요. 2D 편집기는 손발 그림 조각을 움직입니다. 아래 선택형 포즈 추정 보조 3D 준비는 가려진 형상을 추정하므로 방향별 클립을 확인하세요. 두 방식 모두 학습된 AI 영상은 아니며 도형 옵션으로 그림을 다시 칠할 수는 없습니다.",
        "ready": "준비됐습니다. 설명을 입력하고 생성하세요. 검사는 수 분, 노트북의 SDXL 그림 생성은 훨씬 오래 걸릴 수 있습니다.",
        "done": "로컬 검사를 통과했습니다. 결과 확인 → 이 캐릭터 사용 → 본창의 설정 저장을 누르세요.",
        "mouth": "미리보기의 입을 클릭하면 깨물기 위치(십자)를 조정합니다. 자동 추정에는 오차가 있을 수 있습니다.",
        "motion": "그림 손발 움직임 설정…",
        "done_no_motion": "그림 검사는 통과했지만 손발 영역을 확실히 추정하지 못했습니다. 손발 움직임 설정에서 도우미를 준비하거나 네 영역을 직접 조정한 뒤 사용하세요.",
        "art_rigging": "조정 가능한 손발 움직임 추정 중…",
        "art_pose_downloading": "VRAM 사양에 맞는 ViTPose 관절 모델 다운로드 중…",
        "art_pose_unavailable": "CPU 움직임 도우미가 없거나 추정이 불확실합니다. 움직임 설정에서 준비하거나 손발 영역을 직접 조정하세요.",
        "art_installing": "격리된 그림 실행환경 준비 중… 최초 설치는 수십 분 걸릴 수 있습니다.",
        "art_downloading": "선택한 그림·안전 검사·배경 제거 모델 다운로드 중… 창을 열어 두세요.",
        "art_review_models": "Ollama 검사용 모델 다운로드 중… Ollama를 실행해 두세요.",
        "art_reviewing": "로컬에서 설명 검사 중…",
        "art_summarizing": "승인된 외형 설명을 영어로 요약 중…",
        "art_drawing": "로컬에서 그림 생성 중… 창을 열어 두세요. CPU 분산 시 오래 걸릴 수 있습니다.",
        "art_loading": "그림 라이브러리·모델 가중치 불러오는 중…",
        "art_sampling": "그림 생성 · {completed}/{total}단계",
        "art_decoding": "이미지로 변환 중…",
        "art_scanning": "CPU에서 그림 안전성 검사 중…",
        "art_cutting": "CPU에서 배경 제거 중…",
        "progress_download": "모델 그룹 다운로드 · {completed}/{total}개 완료",
        "progress_download_step": "모델 그룹 다운로드 [{current}/{total}: {name}]…",
        "progress_review_download": "Ollama 검사 모델 다운로드 · {completed}/{total}개 완료",
        "progress_review_step": "Ollama 검사 모델 다운로드 [{current}/{total}: {name}] · {done} / {total_bytes} ({pct}%) · {status}",
        "progress_review_step_nostat": "Ollama 검사 모델 다운로드 [{current}/{total}: {name}] · {done} / {total_bytes} ({pct}%)",
        "progress_review_step_prep": "Ollama 검사 모델 다운로드 [{current}/{total}: {name}] · {status}",
        "ollama_status_pulling_manifest": "매니페스트 확인 중…",
        "ollama_status_downloading": "다운로드 중…",
        "ollama_status_verifying": "체크섬 검증 중…",
        "ollama_status_writing": "매니페스트 저장 중…",
        "ollama_status_success": "완료",
        "ollama_status_connecting": "연결 중…",
        "art_runtime_tool": "실행환경 준비 도구 설치 중…",
        "art_runtime_python": "격리된 Python 준비 중…",
        "art_runtime_torch": "PyTorch·CUDA 다운로드·설치 중…",
        "art_runtime_packages": "그림 라이브러리 다운로드·설치 중…",
        "art_runtime_notices": "설치한 라이브러리 라이선스 기록 중…",
        "progress_time": "전체 {elapsed} · 현재 단계 {stage} · 마지막 진행 보고 {quiet} 전",
        "progress_wait": "진행 보고 없이 {quiet}째 대기 중입니다. 로딩·CPU 분산·검사가 오래 걸릴 수 있어 이것만으로 멈춤을 확정할 수는 없습니다. 남은 시간은 알 수 없습니다.",
        "progress_complete": "완료", "progress_stopped": "중단됨",
        "art_timed_out": "제한 시간을 초과해 대기를 중단했습니다. 기존 캐릭터는 유지됩니다. 로컬 검사·설치의 하위 작업은 백그라운드에서 끝날 수 있습니다. 재시도 전 Ollama·메모리·네트워크를 확인하세요.",
        "art_checking": "저장·표시 전에 로컬에서 그림 내용 검사 중…",
        "busy": "현재 작업이 끝난 뒤 닫으세요. 기존 캐릭터는 유지됩니다.",
        "art_description_required": "1~2,000자의 설명을 입력하세요.",
        "art_prompt_blocked": "독창성·콘텐츠 검사에서 설명을 거부했습니다. 기존 캐릭터·로고·선정적이거나 잔혹한 묘사 없이 독창적인 설정을 적으세요. 금지 표현은 부정 지시에도 쓰지 마세요.",
        "art_policy_unavailable": "로컬 검사가 실패했거나 잘못된 응답입니다. Ollama를 실행하고 준비 버튼으로 검사용 모델을 설치하세요. 검사하지 않은 그림은 적용하지 않습니다.",
        "review_prompt": "설명 검사", "review_image": "그림 검사",
        "review_missing": "이 정확한 검사 모델이 없습니다. 준비 버튼을 누르거나 PowerShell에서 {command} 실행 후 success까지 기다리세요. 기존 캐릭터는 유지됩니다.",
        "review_unreachable": "로컬 Ollama에 연결할 수 없습니다. Ollama를 실행하고 다시 시도하세요. 연결 오류 때문에 그림 실행환경을 재설치할 필요는 없습니다.",
        "review_timeout": "Ollama가 제한 시간 안에 검사를 끝내지 못했습니다. 다른 모델 작업이 끝나길 기다리거나 메모리를 확보하고 설명을 줄여 재시도하세요. 기존 캐릭터는 유지됩니다.",
        "review_memory": "Ollama가 검사 모델의 메모리 부족을 보고했습니다. 다른 모델·GPU 작업을 종료하고 다시 시도하세요. 그림 모델의 VRAM 선택이 검사 모델을 바꾸지는 않습니다.",
        "review_service": "Ollama가 검사 요청을 처리하지 못했습니다. Ollama를 업데이트하고 ollama list에서 표시된 모델의 정확한 이름을 확인한 뒤 재시도하세요. 미검사 그림은 적용하지 않습니다.",
        "review_invalid": "검사 모델의 구조화된 응답이 잘못됐습니다. 핵심 외형 특징으로 다시 시도하고 반복되면 Ollama를 업데이트하세요. JSON을 직접 수정할 필요는 없습니다. 기존 캐릭터는 유지됩니다.",
        "review_incomplete": "검사 응답이 끝나기 전에 잘렸습니다. 주요 외형 특징을 남겨 설명을 줄이고 다시 시도하세요. 응답 한도 오류이며 모델이 없다는 뜻은 아닙니다. 기존 캐릭터는 유지됩니다.",
        "art_output_blocked": "그림이 안전성·독창성 검사를 통과하지 못했습니다. 전연령에 적합한 독창적인 묘사로 다시 시도하세요. 기존 캐릭터는 유지됩니다.",
        "art_multiple_characters": "그림이 여러 인물 또는 큰 분리 영역을 포함한 것으로 판정되어 적용하지 않았습니다. 흰 배경 중앙에 전신 캐릭터 한 명만 서 있도록 요청해 다시 생성하세요. 이전 캐릭터는 유지됩니다.",
        "art_not_prepared": "선택형 그림 실행환경이 없습니다. 먼저 준비 버튼을 누르세요.",
        "art_download_failed": "한 차례 재개 후에도 모델 다운로드가 실패했습니다. 인터넷·디스크 여유를 확인하고 준비를 다시 누르세요. 완료한 파일은 재사용하며 기존 캐릭터는 유지됩니다.",
        "art_gpu_required": "이 모드는 지원되는 NVIDIA CUDA GPU가 필요합니다. 드라이버를 업데이트하거나 가벼운 도형 설계를 이용하세요.",
        "art_cutout_failed": "배경과 캐릭터를 분리하지 못했습니다. 흰색 단색 배경에 전신 캐릭터 하나만 요청해서 다시 시도하세요.",
        "art_runtime_failed": "그림 실행·설치 실패 또는 시간 초과입니다. 네트워크·디스크·NVIDIA 드라이버·Ollama 설치를 확인하고 준비를 다시 누르세요. 필요하면 2/4 GB 기준을 사용하고 창작 그림 안내의 진단 절차를 확인하세요.",
        "model_memory_error": "메모리가 부족합니다. 다른 GPU 작업을 종료하거나 낮은 기준을 선택하세요. SDXL은 시스템 RAM도 많이 필요합니다. 기존 캐릭터는 유지됩니다.",
    },
}


def format_bytes(num_bytes):
    if num_bytes is None or num_bytes < 0:
        return ""
    if num_bytes >= 1024 ** 3:
        return f"{num_bytes / (1024 ** 3):.2f} GB"
    if num_bytes >= 1024 ** 2:
        return f"{num_bytes / (1024 ** 2):.1f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.0f} KB"
    return f"{num_bytes} B"


def friendly_ollama_status(status_raw, text_dict):
    if not status_raw:
        return ""
    s = status_raw.lower()
    if "manifest" in s and ("pull" in s or "read" in s or "check" in s):
        return text_dict.get("ollama_status_pulling_manifest", "매니페스트 확인 중…")
    if "verif" in s:
        return text_dict.get("ollama_status_verifying", "체크섬 검증 중…")
    if "writing" in s:
        return text_dict.get("ollama_status_writing", "매니페스트 저장 중…")
    if "success" in s or "complete" in s:
        return text_dict.get("ollama_status_success", "완료")
    if "connect" in s:
        return text_dict.get("ollama_status_connecting", "연결 중…")
    if "pull" in s or "download" in s:
        return text_dict.get("ollama_status_downloading", "다운로드 중…")
    return status_raw


class ArtworkWorker(QThread):
    progress = Signal(object)
    succeeded = Signal(dict)
    failed = Signal(str)

    def __init__(self, tier, description=None, parent=None):
        super().__init__(parent)
        self.tier, self.description = tier, description

    def run(self):
        try:
            if self.description is None:
                prepare_artwork(self.tier, self.progress.emit)
                result = {"ready": True}
            else:
                result = generate_artwork(self.description, self.tier, self.progress.emit)
            self.succeeded.emit(result)
        except Exception as error:
            self.failed.emit(str(error) if isinstance(error, GenerationError) else "art_runtime_failed")
        finally:
            self.description = None


class MotionWorker(QThread):
    progress = Signal(object)
    succeeded = Signal(dict)
    failed = Signal(str)

    def __init__(self, spec, parent=None, quality_mode="standard", extra_views=None):
        super().__init__(parent)
        self.spec = safe_character(spec)
        self.quality_mode = quality_mode
        self.extra_views = dict(extra_views or {})
        self.cancel_event = threading.Event()

    def run(self):
        from .motion_client import prepare_animation
        try:
            result = prepare_animation(
                self.spec,
                self.progress.emit,
                self.cancel_event,
                quality_mode=self.quality_mode,
                extra_views=self.extra_views,
            )
            if self.cancel_event.is_set():
                raise GenerationError("art_cancelled")
            self.succeeded.emit(result)
        except Exception as error:
            self.failed.emit(str(error) if isinstance(error, GenerationError) else "motion_runtime_failed")


class BitePreview(CharacterPreview):
    mouth_changed = Signal(float, float)

    def mousePressEvent(self, event):
        if self.spec.get("kind") != "artwork" or self.spec.get("animation_id") or event.button() != Qt.MouseButton.LeftButton:
            return
        scale = min(self.width() / 180, self.height() / 180)
        x = (event.position().x() - (self.width() - 144 * scale) / 2) / (144 * scale)
        y = (event.position().y() - (self.height() - 144 * scale) / 2) / (144 * scale)
        if .05 <= x <= .95 and .05 <= y <= .95:
            self.spec = {**self.spec, "mouth_x": x, "mouth_y": y}
            self.mouth_changed.emit(x, y)
            self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.spec.get("kind") == "artwork" and not self.spec.get("animation_id"):
            scale = min(self.width() / 180, self.height() / 180)
            x = (self.width() - 144 * scale) / 2 + self.spec["mouth_x"] * 144 * scale
            y = (self.height() - 144 * scale) / 2 + self.spec["mouth_y"] * 144 * scale
            painter = QPainter(self)
            painter.setPen(QPen(QColor("#de4389"), 2))
            painter.drawLine(round(x - 5), round(y), round(x + 5), round(y))
            painter.drawLine(round(x), round(y - 5), round(x), round(y + 5))


class ArtworkDialog(QDialog):
    chosen = Signal(dict)

    def __init__(self, language="en", tier=8, parent=None, initial_spec=None):
        super().__init__(parent)
        self.t = TEXT.get(language, TEXT["en"])
        self.language = "ko" if language == "ko" else "en"
        self.theme_name = parent.theme.currentData() if parent is not None and hasattr(parent, "theme") else "dark"
        self.worker = None
        from .character_library import root as library_root
        self.library_root = getattr(parent, "library_root", library_root())
        self.result_spec = None
        self.setWindowTitle(self.t["title"])
        self.resize(1020, 720)
        self.setMinimumSize(880, 600)
        apply_theme(self, self.theme_name)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 14, 18, 14)
        outer.setSpacing(10)

        header = QLabel(self.t["title"])
        header.setObjectName("setupTitle")
        outer.addWidget(header)

        workspace = QHBoxLayout()
        workspace.setSpacing(14)

        # Left pane: Prompt-First 2-Tab Studio (verbose license/setup tucked into collapsible disclosure)
        self.workflow_tabs = QTabWidget()

        # Tab 1: Prompt-First Artwork Generation
        gen_page = QWidget()
        gen_layout = QVBoxLayout(gen_page)
        gen_layout.setContentsMargins(12, 12, 12, 12)
        gen_layout.setSpacing(10)

        # Compact 1-card Setup Bar (VRAM + License agree + Prepare)
        setup_card, setup_layout = make_card()
        tier_row = QHBoxLayout()
        tier_row.setSpacing(8)
        tier_row.addWidget(make_section_title(self.t["tier"]))
        self.tier = QComboBox()
        for value in TIERS:
            self.tier.addItem(f"{value} GB · {'SD 1.5' if value <= 4 else 'SDXL 1.0'}", value)
        self.tier.setCurrentIndex(max(0, self.tier.findData(tier)))
        tier_row.addWidget(self.tier, 1)
        setup_layout.addLayout(tier_row)
        self.agree = QCheckBox(self.t["agree"])
        self.agree.setObjectName("emphasisCheck")
        setup_layout.addWidget(self.agree)
        self.prepare = QPushButton(self.t["prepare"])
        self.prepare.setObjectName("accentOutline")
        self.prepare.clicked.connect(lambda: self.start(False))
        setup_layout.addWidget(self.prepare)
        gen_layout.addWidget(setup_card)

        # Main Prompt Card (Front & Center, immediately above the fold!)
        prompt_card, prompt_layout = make_card()
        prompt_layout.addWidget(make_section_title(self.t["prompt"]))
        self.example_choice = QComboBox()
        for label, key in (("example_astronomer", "example"),
                           ("example_courier", "courier_prompt"),
                           ("example_gardener", "gardener_prompt"),
                           ("example_mechanic", "mechanic_prompt"),
                           ("example_otter", "otter_prompt"),
                           ("example_hunter", "hunter_prompt"),
                           ("example_villainess", "villainess_prompt"),
                           ("example_artisan", "artisan_prompt"),
                           ("example_supporter", "supporter_prompt"),
                           ("example_mastermind", "mastermind_prompt"),
                           ("example_cyberpunk", "cyberpunk_prompt"),
                           ("example_solarpunk", "solarpunk_prompt"),
                           ("example_cozy", "cozy_prompt"),
                           ("example_occult", "occult_prompt"),
                           ("example_conductor", "conductor_prompt")):
            self.example_choice.addItem(self.t[label], key)
        example_row = QHBoxLayout()
        example_row.setSpacing(8)
        example_row.addWidget(self.example_choice, 1)
        self.sample = QPushButton(self.t["sample"])
        self.sample.clicked.connect(self.insert_example)
        example_row.addWidget(self.sample)
        prompt_layout.addLayout(example_row)
        self.description = QPlainTextEdit()
        self.description.setPlaceholderText(self.t["example"])
        self.description.setFixedHeight(112)
        prompt_layout.addWidget(self.description)
        self.generate = QPushButton(self.t["generate"])
        self.generate.setObjectName("primary")
        self.generate.clicked.connect(lambda: self.start(True))
        prompt_layout.addWidget(self.generate)
        gen_layout.addWidget(prompt_card)

        # Collapsible Disclosure: full model/license/setup/limits fine print
        info_box, info_layout = make_collapsible(
            "모델 라이선스 · 설치 · 제한 안내" if self.language == "ko" else "Model license, setup & limits",
            expanded=False,
        )
        info_layout.addWidget(make_helper_label(self.t["intro"]))
        self.model_info = make_helper_label("")
        info_layout.addWidget(self.model_info)
        self.license_info = make_helper_label("", rich=True)
        info_layout.addWidget(self.license_info)
        guide = QPushButton(self.t["guide"])
        guide.clicked.connect(self.open_guide)
        info_layout.addWidget(guide, alignment=Qt.AlignmentFlag.AlignLeft)
        info_layout.addWidget(make_helper_label(self.t["setup"]))
        info_layout.addWidget(make_helper_label(self.t["example_help"]))
        info_layout.addWidget(make_helper_label(self.t["limits"]))
        gen_layout.addWidget(info_box)
        gen_layout.addStretch()

        gen_scroll = QScrollArea()
        gen_scroll.setWidgetResizable(True)
        gen_scroll.setFrameShape(QFrame.Shape.NoFrame)
        gen_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        gen_scroll.setWidget(gen_page)
        self.workflow_tabs.addTab(gen_scroll, "1. 그림 만들기" if self.language == "ko" else "1. Generate artwork")

        # Tab 2: Clean 2D & 3D Motion Studio
        motion_page = QWidget()
        motion_layout = QVBoxLayout(motion_page)
        motion_layout.setContentsMargins(12, 12, 12, 12)
        motion_layout.setSpacing(10)

        m2d_card, m2d_layout = make_card()
        m2d_head = QHBoxLayout()
        m2d_head.addWidget(make_section_title("2D 손발 움직임" if self.language == "ko" else "2D hand & foot motion"))
        m2d_head.addStretch()
        self.motion_button = QPushButton(self.t["motion"])
        self.motion_button.setObjectName("accentOutline")
        self.motion_button.clicked.connect(self.open_motion)
        m2d_head.addWidget(self.motion_button)
        m2d_layout.addLayout(m2d_head)
        motion_layout.addWidget(m2d_card)

        m3d_card, m3d_layout = make_card()
        m3d_layout.addWidget(make_section_title("3D 움직임 · 8 GB CUDA" if self.language == "ko" else "3D motion · 8 GB CUDA"))
        self.extra_views = {}
        self.motion_quality = QComboBox()
        self.motion_quality.addItem(self.t["motion_quality_standard"], "standard")
        self.motion_quality.addItem(self.t["motion_quality_high"], "high_multiview")
        self.motion_quality.addItem(self.t["motion_quality_sdxl"], "sdxl_multiview")
        m3d_layout.addWidget(self.motion_quality)
        m3d_actions = QHBoxLayout()
        m3d_actions.setSpacing(8)
        self.motion_3d = QPushButton(self.t["motion_3d"])
        self.motion_3d.setObjectName("primary")
        self.motion_3d.clicked.connect(self.start_motion)
        m3d_actions.addWidget(self.motion_3d, 1)
        self.motion_original = QPushButton(self.t["motion_original"])
        self.motion_original.clicked.connect(self.restore_original)
        m3d_actions.addWidget(self.motion_original)
        m3d_layout.addLayout(m3d_actions)
        motion_layout.addWidget(m3d_card)

        extra_box, extra_layout = make_collapsible(
            "추가 시점 PNG 및 상세 안내" if self.language == "ko" else "Extra angle PNGs & technical notes",
            expanded=False,
        )
        extra_layout.addWidget(make_helper_label(self.t["motion_extra_label"]))
        extra_row = QHBoxLayout()
        extra_row.setSpacing(6)
        self.extra_buttons = {}
        for angle_key, text_key in (("facing_left", "motion_extra_left"), ("facing_right", "motion_extra_right"), ("back", "motion_extra_back")):
            btn = QPushButton(self.t[text_key])
            btn.clicked.connect(lambda _=False, k=angle_key: self.attach_extra_view(k))
            extra_row.addWidget(btn)
            self.extra_buttons[angle_key] = btn
        self.extra_clear = QPushButton(self.t["motion_extra_clear"])
        self.extra_clear.clicked.connect(self.clear_extra_views)
        extra_row.addWidget(self.extra_clear)
        extra_layout.addLayout(extra_row)
        self.extra_status = make_helper_label("")
        extra_layout.addWidget(self.extra_status)
        extra_layout.addWidget(make_helper_label(self.t["motion_help"]))
        motion_layout.addWidget(extra_box)
        motion_layout.addStretch()

        motion_scroll = QScrollArea()
        motion_scroll.setWidgetResizable(True)
        motion_scroll.setFrameShape(QFrame.Shape.NoFrame)
        motion_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        motion_scroll.setWidget(motion_page)
        self.workflow_tabs.addTab(motion_scroll, "2. 2D·3D 움직임" if self.language == "ko" else "2. 2D / 3D motion")
        workspace.addWidget(self.workflow_tabs, 1)

        # Right sticky rail: Live Preview + Clip Selector + Library Actions (clean, zero overlap)
        rail_card, rail_layout = make_card(object_name="previewFrame", margins=(14, 14, 14, 14), spacing=10)
        rail_card.setFixedWidth(266)
        rail_layout.addWidget(make_section_title("미리보기 및 보관함" if self.language == "ko" else "Live preview & library"))
        self.preview = BitePreview(default_character())
        self.preview.theme = self.theme_name
        self.preview.setFixedSize(218, 218)
        self.preview.mouth_changed.connect(self.adjust_mouth)
        rail_layout.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignHCenter)
        self.motion_view = QComboBox()
        for en, ko, clip in (("Front idle", "정면 대기", "idle_front"), ("Walk right", "오른쪽 걷기", "walk_right"),
                             ("Walk left", "왼쪽 걷기", "walk_left"), ("Turn right", "오른쪽 돌기", "turn_right"),
                             ("Wave", "손 흔들기", "wave"), ("Hop", "뛰기", "hop"), ("Cheer", "응원", "cheer"),
                             ("Bite right", "오른쪽 깨물기", "bite_right"), ("Bite left", "왼쪽 깨물기", "bite_left")):
            self.motion_view.addItem(ko if self.language == "ko" else en, clip)
        self.motion_view.setAccessibleName(self.t["motion_view"])
        self.motion_view.currentIndexChanged.connect(self.preview_motion)
        rail_layout.addWidget(self.motion_view)
        self.mouth_note = make_helper_label(self.t["mouth"])
        rail_layout.addWidget(self.mouth_note)
        from .library_ui import TEXT as LIBRARY_TEXT
        lt = LIBRARY_TEXT[self.language]
        self.save_character_button = QPushButton(lt["save"])
        self.save_character_button.clicked.connect(self.save_character_locally)
        rail_layout.addWidget(self.save_character_button)
        self.library_button = QPushButton(lt["open"])
        self.library_button.clicked.connect(self.open_character_library)
        rail_layout.addWidget(self.library_button)
        rail_layout.addStretch()
        workspace.addWidget(rail_card, 0)
        outer.addLayout(workspace, 1)

        self.progress_panel = QWidget()
        self.progress_panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        progress_layout = QVBoxLayout(self.progress_panel)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(4)
        self.stage_label = self.label("")
        self.progress_bar = QProgressBar()
        self.timing_label = make_helper_label("")
        self.timing_label.setObjectName("monoHint")
        self.wait_label = make_helper_label("")
        for control in (self.stage_label, self.progress_bar, self.timing_label, self.wait_label):
            progress_layout.addWidget(control)
        outer.addWidget(self.progress_panel)
        self.progress_panel.hide()
        self.cancel_motion = QPushButton(self.t["motion_cancel"])
        self.cancel_motion.setObjectName("danger")
        self.cancel_motion.clicked.connect(self.cancel_preparation)
        self.cancel_motion.hide()
        outer.addWidget(self.cancel_motion)
        self.progress_timer = QTimer(self)
        self.progress_timer.setInterval(1000)
        self.progress_timer.timeout.connect(self.update_timing)
        self.started_at = self.stage_started_at = self.last_report_at = None
        self.current_stage = None
        self.status = QLabel("")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        set_status_kind(self.status, "neutral")
        outer.addWidget(self.status)
        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addStretch()
        close = QPushButton(self.t["close"])
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        self.use = QPushButton(self.t["use"])
        self.use.setObjectName("primary")
        self.use.setEnabled(False)
        self.use.clicked.connect(self.choose)
        footer.addWidget(self.use)
        outer.addLayout(footer)
        self.tier.currentIndexChanged.connect(self.refresh)
        self.agree.toggled.connect(self.controls)
        self.refresh()
        if isinstance(initial_spec, dict) and initial_spec.get("kind") == "artwork":
            self.result_spec = safe_character(initial_spec)
            self.preview.spec = self.result_spec
            self.preview_motion()
            self.controls()

    @staticmethod
    def label(text):
        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        return label

    def open_guide(self):
        path = source_dir().parent / "doc" / self.language / "CREATIVE-ART.md"
        url = QUrl.fromLocalFile(str(path)) if path.is_file() else QUrl(
            "https://github.com/hobby-programmer-5000/pawzura/blob/codex/pawzura/doc/" + self.language + "/CREATIVE-ART.md")
        QDesktopServices.openUrl(url)

    def refresh(self):
        name, size, offload = TIERS[self.tier.currentData()]
        model = catalog()[name]
        self.model_info.setText(self.t["license"].format(**model, size=size, offload=offload))
        self.license_info.setText(style_rich_links(self.t["read"].format(url=model["license_url"]), self.theme_name))
        self.agree.setChecked(False)
        self.controls()

    def controls(self):
        busy = self.worker is not None
        self.prepare.setEnabled(not busy and self.agree.isChecked())
        self.generate.setEnabled(not busy and self.agree.isChecked())
        for control in (self.tier, self.agree, self.description, self.example_choice, self.sample):
            control.setEnabled(not busy)
        self.preview.setEnabled(not busy)
        self.save_character_button.setEnabled(not busy and self.result_spec is not None)
        self.library_button.setEnabled(not busy)
        self.use.setEnabled(not busy and self.result_spec is not None)
        self.motion_button.setEnabled(not busy and self.result_spec is not None and not self.result_spec.get("animation_id"))
        self.motion_quality.setEnabled(not busy)
        for btn in self.extra_buttons.values():
            btn.setEnabled(not busy)
        self.extra_clear.setEnabled(not busy and bool(self.extra_views))
        self.motion_3d.setEnabled(not busy and self.result_spec is not None and self.agree.isChecked())
        animated = bool(self.result_spec and self.result_spec.get("animation_id"))
        from .motion_pack import load_pack
        valid = bool(animated and load_pack(self.result_spec["animation_id"], self.result_spec["art_id"]))
        self.mouth_note.setText(self.t["motion_mouth"] if valid else self.t["motion_missing"] if animated else self.t["mouth"])
        self.motion_view.setEnabled(not busy and valid)
        self.motion_original.setEnabled(not busy and animated)

    def save_character_locally(self):
        if self.worker is not None or self.result_spec is None:
            return
        from .library_ui import save_named
        message = save_named(self.result_spec, self.language, self, self.library_root)
        if message:
            self.status.setText(message)

    def library_references(self):
        parent = self.parent()
        refs = parent.library_references() if parent is not None and hasattr(parent, "library_references") else {"active": [], "history": []}
        return {"active": [*refs["active"], *([self.result_spec] if self.result_spec else [])],
                "history": refs["history"], "busy": self.worker is not None or refs.get("busy", False)}

    def open_character_library(self):
        if self.worker is not None:
            return
        from .library_ui import LibraryDialog
        dialog = LibraryDialog(self.language, self.preview.theme, self, self.library_root, artwork_only=True, current_spec=self.result_spec, reference_provider=self.library_references)
        dialog.chosen.connect(self.library_chosen)
        dialog.exec()
        dialog.preview.timer.stop()
        dialog.deleteLater()

    def library_chosen(self, spec):
        self.result_spec = safe_character(spec)
        self.preview.spec = self.result_spec
        self.preview.pose = "walk"
        self.preview.phase = 0
        self.preview.timer.start(40)
        self.preview.update()
        self.controls()

    def auto_save_character(self):
        from .character_library import try_save
        from .library_ui import TEXT as LIBRARY_TEXT
        if self.result_spec is not None:
            saved = try_save(self.result_spec, self.library_root)
            self.status.setText(self.status.text() + "\n" + LIBRARY_TEXT[self.language]["auto_saved" if saved else "auto_failed"])

    def attach_extra_view(self, angle_key):
        if self.worker is not None:
            return
        path, _ = QFileDialog.getOpenFileName(self, self.t[f"motion_extra_{'left' if angle_key == 'facing_left' else 'right' if angle_key == 'facing_right' else 'back'}"], "", "PNG (*.png)")
        if not path:
            return
        try:
            with open(path, "rb") as stream:
                data = stream.read(8 * 1024 * 1024 + 1)
            validate_png(data)
            digest = store_artwork(data)
            self.extra_views[angle_key] = digest
            self.extra_status.setText(self.t["motion_extra_status"].format(views=", ".join(sorted(self.extra_views))))
            self.controls()
        except Exception:
            self.status.setText(self.t["motion_extra_invalid"])

    def clear_extra_views(self):
        if self.worker is not None:
            return
        self.extra_views.clear()
        self.extra_status.clear()
        self.controls()

    def start_motion(self):
        if self.worker is not None or self.result_spec is None or not self.agree.isChecked():
            return
        self.started_at = self.stage_started_at = self.last_report_at = time.monotonic()
        self.current_stage = None
        self.progress_panel.show()
        self.wait_label.clear()
        self.status.clear()
        self.progress_timer.start()
        self.set_progress("motion_reconstructing")
        self.worker = MotionWorker(
            self.result_spec,
            self,
            quality_mode=self.motion_quality.currentData(),
            extra_views=self.extra_views,
        )
        if self.parent():
            self.parent().worker = self.worker
        self.worker.progress.connect(self.set_progress)
        self.worker.succeeded.connect(self.motion_succeeded)
        self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self.finished_work)
        self.cancel_motion.show()
        self.cancel_motion.setEnabled(True)
        self.controls()
        self.worker.start()

    def cancel_preparation(self):
        if isinstance(self.worker, MotionWorker):
            self.worker.cancel_event.set()
            self.cancel_motion.setEnabled(False)
            self.status.setText(self.t["motion_stopping"])

    def motion_succeeded(self, spec):
        if not isinstance(self.worker, MotionWorker) or self.worker.cancel_event.is_set():
            return
        if self.result_spec is None or spec.get("art_id") != self.result_spec["art_id"]:
            return
        self.result_spec = safe_character(spec)
        self.preview.spec = self.result_spec
        self.preview_motion()
        self.stop_progress(True)
        self.status.setText(self.t["motion_done"])
        self.auto_save_character()

    def preview_motion(self):
        if self.result_spec and self.result_spec.get("animation_id"):
            self.preview.pose = self.motion_view.currentData()
            self.preview.phase = 0
            self.preview.timer.start(40)
            self.preview.update()

    def restore_original(self):
        if self.worker is None and self.result_spec:
            self.result_spec = {key: value for key, value in self.result_spec.items() if key != "animation_id"}
            self.preview.spec = self.result_spec
            self.preview.pose = "walk"
            self.preview.update()
            self.controls()

    def insert_example(self):
        if self.worker is None:
            self.description.setPlainText(self.t[self.example_choice.currentData()])

    def start(self, generate):
        if self.worker is not None or not self.agree.isChecked():
            return
        description = self.description.toPlainText() if generate else None
        if generate and (not description.strip() or len(description) > MAX_PROMPT):
            self.status.setText(self.t["art_description_required"])
            return
        self.started_at = self.stage_started_at = self.last_report_at = time.monotonic()
        self.current_stage = None
        self.progress_panel.show()
        self.wait_label.clear()
        self.status.clear()
        self.progress_timer.start()
        self.set_progress("art_reviewing" if generate else "art_installing")
        self.worker = ArtworkWorker(self.tier.currentData(), description, self)
        if self.parent():
            self.parent().worker = self.worker  # App's quit/language-change guard.
        self.worker.progress.connect(self.set_progress)
        self.worker.succeeded.connect(self.succeeded)
        self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self.finished_work)
        self.controls()
        self.worker.start()

    @staticmethod
    def duration(seconds):
        seconds = max(0, int(seconds))
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"

    def set_progress(self, event):
        if self.started_at is None or not self.progress_timer.isActive():
            return
        event = {"stage": event} if isinstance(event, str) else event
        stage = event.get("stage")
        if stage not in self.t:
            return
        now = time.monotonic()
        if stage != self.current_stage:
            self.stage_started_at = now
            self.current_stage = stage
        self.last_report_at = now

        bytes_done = event.get("bytes_completed")
        bytes_tot = event.get("bytes_total")
        model_name = event.get("model_name")
        item_name = event.get("item_name")
        status_raw = event.get("status_text")

        if stage == "art_review_models" and "completed" in event:
            completed, total = event["completed"], event["total"]
            current_idx = min(completed + 1, total)

            if bytes_tot and bytes_done is not None and bytes_tot > 0:
                pct = min(100, max(0, int(bytes_done * 100 / bytes_tot)))
                overall_pct = min(100, max(0, int(((completed + (bytes_done / bytes_tot)) / total) * 100)))
                self.progress_bar.setRange(0, 100)
                self.progress_bar.setValue(overall_pct)
                self.progress_bar.setFormat(f"{overall_pct}%")

                name = model_name or f"Model {current_idx}"
                done_str = format_bytes(bytes_done)
                tot_str = format_bytes(bytes_tot)
                status_str = friendly_ollama_status(status_raw, self.t)
                if status_str:
                    msg = self.t.get("progress_review_step", "{name} · {done}/{total_bytes}").format(
                        current=current_idx, total=total, name=name, done=done_str, total_bytes=tot_str, pct=pct, status=status_str)
                else:
                    msg = self.t.get("progress_review_step_nostat", "{name} · {done}/{total_bytes}").format(
                        current=current_idx, total=total, name=name, done=done_str, total_bytes=tot_str, pct=pct)
                self.stage_label.setText(msg)
            elif model_name and status_raw:
                self.progress_bar.setRange(0, 100)
                overall_pct = int((completed / total) * 100)
                self.progress_bar.setValue(overall_pct)
                self.progress_bar.setFormat(f"{overall_pct}%")
                status_str = friendly_ollama_status(status_raw, self.t)
                msg = self.t.get("progress_review_step_prep", "{name} · {status}").format(
                    current=current_idx, total=total, name=model_name, status=status_str)
                self.stage_label.setText(msg)
            else:
                self.progress_bar.setRange(0, total)
                self.progress_bar.setValue(completed)
                self.progress_bar.setFormat("%p%")
                self.stage_label.setText(self.t["progress_review_download"].format(completed=completed, total=total))

        elif stage == "art_downloading" and "completed" in event:
            completed, total = event["completed"], event["total"]
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(completed)
            self.progress_bar.setFormat("%p%")
            if item_name and completed < total:
                msg = self.t.get("progress_download_step", "Downloading {name}…").format(
                    current=completed + 1, total=total, name=item_name)
                self.stage_label.setText(msg)
            else:
                self.stage_label.setText(self.t["progress_download"].format(completed=completed, total=total))
        elif "completed" in event:
            completed, total = event["completed"], event["total"]
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(completed)
            self.progress_bar.setFormat("%p%")
            key = {"art_downloading": "progress_download", "art_review_models": "progress_review_download"}.get(stage, stage)
            self.stage_label.setText(self.t[key].format(completed=completed, total=total))
        else:
            self.progress_bar.setRange(0, 0)
            self.stage_label.setText(self.t[stage])
        self.update_timing()

    def update_timing(self):
        if self.started_at is None:
            return
        now = time.monotonic()
        quiet = self.duration(now - self.last_report_at)
        self.timing_label.setText(self.t["progress_time"].format(
            elapsed=self.duration(now - self.started_at), stage=self.duration(now - self.stage_started_at), quiet=quiet))
        self.wait_label.setText(self.t["progress_wait"].format(quiet=quiet)
                                if self.progress_timer.isActive() and now - self.last_report_at >= 60 else "")

    def stop_progress(self, success):
        self.update_timing()
        self.progress_timer.stop()
        self.wait_label.clear()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(1 if success else 0)
        self.progress_bar.setFormat(self.t["progress_complete" if success else "progress_stopped"])

    def failed(self, code):
        self.stop_progress(False)
        info = review_error_info(code)
        if info is not None:
            stage, reason, model = info
            self.status.setText(self.t["review_" + stage] + " · " + model + "\n" +
                                self.t["review_" + reason].format(command="ollama pull " + model))
        else:
            self.status.setText(self.t.get(code, self.t["art_runtime_failed"]))

    def succeeded(self, result):
        self.stop_progress(True)
        if result.get("ready"):
            self.status.setText(self.t["ready"])
        else:
            self.result_spec = result
            self.preview.spec = safe_character(result)
            self.preview.pose = "walk"
            if self.preview.spec.get("rig"):
                self.preview.timer.start(40)
            else:
                self.preview.timer.stop()
            self.preview.phase = 0
            self.preview.update()
            self.status.setText(self.t["done"] if self.preview.spec.get("rig") else self.t["done_no_motion"])
            self.auto_save_character()

    def open_motion(self):
        if self.worker is not None or self.result_spec is None or self.result_spec.get("animation_id"):
            return
        from .motion_ui import MotionDialog
        dialog = MotionDialog(self.result_spec, self.language, self.preview.theme, self, self.parent())
        dialog.chosen.connect(self.motion_chosen)
        dialog.exec()
        dialog.preview.timer.stop()
        dialog.deleteLater()

    def motion_chosen(self, spec):
        self.result_spec = safe_character(spec)
        self.preview.spec = self.result_spec
        if self.result_spec.get("rig"):
            self.preview.timer.start(40)
        else:
            self.preview.timer.stop()
        self.preview.update()

    def adjust_mouth(self, x, y):
        if self.result_spec is not None and self.worker is None:
            self.result_spec.update(mouth_x=x, mouth_y=y)

    def finished_work(self):
        self.worker.deleteLater()
        self.worker = None
        self.cancel_motion.hide()
        if self.parent():
            self.parent().worker = None
        self.controls()

    def choose(self):
        if self.result_spec is not None and self.worker is None:
            self.chosen.emit(self.result_spec)
            self.accept()

    def reject(self):
        if self.worker is not None:
            self.status.setText(self.t["busy"])
            return
        super().reject()

    def closeEvent(self, event):
        if self.worker is not None:
            self.status.setText(self.t["busy"])
            event.ignore()
        else:
            super().closeEvent(event)
