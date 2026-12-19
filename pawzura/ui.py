from __future__ import annotations

import copy
import json
import re
from pathlib import Path
import sys
from PySide6.QtCore import QThread, Signal, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QMenu, QMessageBox, QPushButton,
    QPlainTextEdit, QTabWidget, QVBoxLayout, QWidget, QInputDialog, QGridLayout,
    QScrollArea, QFrame, QColorDialog, QLayout, QGroupBox, QSizePolicy,
)
from . import __version__, windows
from .characters import COLORS, DETAIL_MODEL, FEATURES, GPU_MODELS, MAX_PROMPT, MODEL, custom_options, generate_character, models_for_vram, random_character
from .config import BROWSERS, default_character, profile_lists, safe_character
from .pet import CharacterPreview
from .browser_setup import BrowserSetupDialog
from .policy import BROWSER_SETTINGS_PAGES, SiteRuleError, address_rules, normalize_app, site_rule
from .theme import (
    apply_theme,
    build_stylesheet,
    make_card,
    make_collapsible,
    make_color_swatch,
    make_divider,
    make_helper_label,
    make_section_title,
    set_status_kind,
)

TEXT = {
    "ko": {
        "subtitle": "작은 발걸음으로 지키는 나만의 집중 시간",
        "general": "일반", "apps": "프로그램", "web": "브라우저", "character": "캐릭터", "about": "정보",
        "guard": "집중 지킴이 켜기", "preview": "미리보기 모드 · 애니메이션만 표시하고 닫지 않기",
        "application_control": "프로그램 제어 켜기",
        "application_control_help": "브라우저 탭만 제어하려면 집중 지킴이를 켜고 프로그램 제어를 해제한 뒤 저장하세요. 사이트 제어는 브라우저 탭에서 설정할 수 있습니다.",
        "visible": "바탕화면에 캐릭터 표시", "startup": "Windows 로그인 시 자동 실행", "language": "언어",
        "theme": "화면 테마", "theme_dark": "다크", "theme_light": "라이트 (화이트)",
        "walk_direction": "걷기 방향", "walk_right": "오른쪽", "walk_left": "왼쪽",
        "pin": "현재 위치에 캐릭터 고정",
        "pin_help": "저장하면 걷기를 멈춥니다. 좌클릭으로 끌어 놓으면 이동·고정 위치를 즉시 저장합니다. 고정을 해제하고 저장하면 작업표시줄 위를 다시 걷습니다. 차단 동작 후에는 고정 위치로 돌아옵니다.",
        "walk_behind_windows": "걸을 때 프로그램 뒤로 이동 (커서 방해 방지)",
        "walk_behind_windows_help": "걷는 동안 캐릭터가 실행 중인 프로그램 뒤편으로 움직이고 마우스 클릭이 그대로 통과합니다. 깨물기 동작 중에만 잠시 앞으로 나타나며, 위치를 고정하거나 이 옵션을 끄면 직접 클릭·드래그할 수 있습니다. 트레이 메뉴에서도 바로 켜고 끌 수 있습니다.",
        "walk_help": "설정 저장 후 모든 캐릭터에 적용됩니다. 고정하지 않은 경우 깨물기가 끝나면 작업표시줄 위에서 선택한 방향으로 다시 걷습니다.",
        "theme_help": "선택하면 바로 미리 봅니다. 다음 실행에도 유지하려면 설정 저장을 누르세요.",
        "advanced": "고급", "advanced_models": "큰 도형 해석 모델 사용 (외형 틀은 동일)",
        "creative_art": "창작 그림 만들기… (GPU · 별도 모델)",
        "motion": "그림 손발 움직임 설정…",
        "art_missing": "그림 파일이 없거나 손상됐습니다. 이전 외형을 복원하거나 그림을 다시 생성하세요.",
        "art_traits": "현재는 생성된 그림입니다. 아래 도형 옵션은 그림에 적용되지 않습니다. 변경하려면 ‘창작 그림 만들기’를 다시 이용하세요. 임의 캐릭터·기본 외형으로 도형 설계에 돌아갈 수 있습니다.",
        "vram_tier": "GPU VRAM 용량 (직접 선택)", "vram_unknown": "CPU / 모름",
        "advanced_help": "2·4·6·8 GB는 모델 선택을 돕는 기준이며 GPU 감지나 실행 보장이 아닙니다. 실제 남은 VRAM과 시스템 RAM이 충분해야 합니다. GPU 지원과 CPU 분산은 Ollama가 결정합니다.",
        "advanced_scope": "큰 모델은 설명 해석을 개선할 수 있지만, 캐릭터는 같은 도형으로 그립니다. 새로운 그림·의상 생성 모델은 아닙니다. 고급 설정은 허용 목록 프로필과 별도로 저장됩니다.",
        "model_memory": "모델 파일 약 {size}. 실행에는 추가 메모리가 필요합니다. Ollama를 실행하고 아래 모델을 먼저 내려받으세요.",
        "model_download": "다운로드 약 {size} · 추가 가용 RAM/VRAM 필요 · Ollama 실행 필수",
        "model_setup": "모델 준비 안내", "copy_model_command": "명령 복사", "command_copied": "복사됨",
        "model_command_copied": "다운로드 명령을 복사했습니다. PowerShell에 붙여넣고 Enter → success 표시까지 대기 → 앱에서 다시 생성하세요.",
        "model_setup_steps": "1. Ollama를 설치하고 실행해 두세요 (ollama.com).\n2. 고급에서 GPU VRAM 기준을 고른 뒤 캐릭터에서 모델을 선택하세요. 시스템 RAM 8GB와 GPU VRAM 8GB는 다릅니다.\n3. 선택 모델의 명령 복사 → Win+X에서 PowerShell/터미널 열기 → 붙여넣기 → Enter.\n4. 다운로드의 success 표시까지 기다리세요. ollama list에 정확한 모델 이름이 있어야 합니다. 다른 이름·양자화는 별도 모델입니다.\n5. 앱에서 Qwen으로 생성 → 미리보기 확인 → 설정 저장. 이미 설치했으면 재다운로드할 필요 없습니다. 앱이 자동 설치하지는 않습니다.",
        "model_setup_limits": "용량은 파일 크기이며 실행 메모리는 더 필요합니다. VRAM 기준은 실행 보장이 아닙니다. CPU/모름은 0.5B 또는 1.5B로 시작하세요. 부족하면 작은 모델로 변경하세요. 프롬프트나 허용 목록은 이 안내에서 변경하지 않습니다.",
        "model_missing_detail": "Ollama가 선택 모델을 찾지 못했거나 지원하지 않습니다:\n{model}\nPowerShell에서 {command}\nsuccess 표시 후 다시 생성하세요. 이미 설치했다면 Ollama를 업데이트하고 정확한 이름을 확인하세요.",
        "model_guide_close": "닫기", "model_selected": "현재 선택: {model}",
        "model_small_memory": "0.5B 약 0.5 GB / 1.5B 약 1.12 GB의 모델 파일과 추가 실행 메모리가 필요합니다. Ollama를 실행해 두세요.",
        "model_missing": "선택한 모델이 없거나 Ollama가 지원하지 않습니다. 표시된 ollama pull 명령을 실행하고 Ollama를 업데이트한 뒤 다시 시도하세요.",
        "model_memory_error": "모델을 실행할 메모리가 부족합니다. 더 작은 모델을 선택하거나 다른 모델·GPU 작업을 종료하고 다시 시도하세요. 기존 캐릭터는 유지됩니다.",
        "model_service_error": "Ollama가 모델 실행에 실패했습니다. Ollama 상태·지원 버전·가용 메모리를 확인하고 다시 시도하세요.",
        "ollama_unavailable": "Ollama에 연결할 수 없거나 생성 시간이 초과되었습니다. Ollama를 실행하고, 느리면 더 작은 모델로 다시 시도하세요.",
        "save": "설정 저장", "close": "트레이로 돌아가기", "saved": "설정을 저장했습니다.",
        "intro": "사용할 제어 기능의 허용 목록을 먼저 미리보기로 확인하세요.",
        "apps_help": "허용할 실행 파일 이름을 한 줄에 하나씩 입력하세요. 경로를 붙여넣으면 파일명만 사용합니다.\nWindows·그래픽/오버레이 보조 창과 이 앱은 항상 보호합니다. 같은 이름의 실행 파일은 모두 허용됩니다.",
        "browse": "실행 파일 추가…", "running": "열려 있는 프로그램 추가…", "startup_scan": "시작프로그램 다시 탐색",
        "browser_help": "브라우저마다 확장을 설치하고 연결해야 합니다. 새 탭·기본 홈·설정 페이지를 기본 허용합니다.\n도메인은 사이트 전체를, 경로를 넣은 주소는 해당 구역만 허용합니다. http://와 https:// 모두 입력할 수 있습니다.",
        "settings_pages_title": "브라우저 내부 설정 페이지",
        "allow_settings_pages": "이 브라우저의 설정 페이지 허용",
        "settings_pages_help": "선택한 브라우저의 설정 주소와 하위 설정을 허용합니다. 이 프로필에 적용하려면 설정 저장을 누르세요. 일반 웹사이트는 아래 목록에 입력하세요.",
        "browser_on": "이 브라우저에 사이트 허용·차단 목록 적용", "pair": "연결 코드 복사", "extension": "확장 폴더 열기",
        "website_control": "사이트 제어 ON/OFF — 변경 즉시 적용",
        "website_help": "OFF이면 프로그램만 제어하고 브라우저 탭은 건드리지 않습니다. 사이트 제어에는 별도 확장이 필수입니다.",
        "setup": "확장 설치·연결…", "connected": "확장 연결됨", "not_connected": "확장 미연결 — 설치·연결 버튼을 누르세요",
        "website_saved": "사이트 제어를 즉시 저장했습니다. 프로그램 감시 설정은 유지됩니다.",
        "connection_code": "연결 코드", "port": "포트", "startup_list": "시작프로그램",
        "rules": "허용 주소를 한 줄에 하나씩 입력하세요. HTTP와 HTTPS는 따로 허용해야 합니다. 포트를 생략하면 HTTP는 80, HTTPS는 443만 일치합니다. 다른 포트를 허용하려면 http://127.0.0.1:3000처럼 포트까지 입력하세요.\n127.0.0.1만 입력하면 이 IP의 모든 HTTP·HTTPS 포트를 허용합니다.",
        "site_line": "허용 주소 {line}번째 줄: {message}",
        "invalid_url": "도메인 또는 호스트가 포함된 완전한 http://·https:// 주소를 넣으세요.",
        "invalid_port": "포트는 1부터 65535 사이여야 합니다.",
        "invalid_path": "경로에서 .·.. 구역, 역슬래시와 인코딩된 구분자를 제거하세요.",
        "invalid_wildcard": "*는 하위 도메인 앞의 *. 또는 경로 끝의 /*로만 사용하세요.",
        "invalid_subdomain": "하위 도메인을 포함하려면 example.com 같은 도메인을 입력하세요. IP 주소·localhost는 개별 주소로 추가하세요.",
        "add_site": "주소 추가", "include_subdomains": "이 주소의 하위 도메인도 포함",
        "subdomain_help": "console.example.com도 그대로 등록할 수 있습니다. 체크하면 입력한 호스트와 그 아래 하위 도메인을 함께 추가합니다. 예: example.com + *.example.com. 경로·쿼리·HTTP(S)·포트 조건은 유지합니다.",
        "site_added": "목록에 반영했습니다. ‘설정 저장’을 눌러 적용하세요.",
        "profile": "허용 목록 프로필", "profile_new": "다른 이름으로 저장…", "profile_rename": "이름 변경…", "profile_delete": "삭제",
        "profile_name": "프로필 이름 (1–64자)", "profile_error": "중복되지 않는 이름을 입력하세요. 프로필은 최대 32개이며 마지막 프로필은 삭제할 수 없습니다.",
        "profile_help": "프로그램과 브라우저별 사이트 목록을 함께 보관합니다. 선택·편집 후 ‘설정 저장’을 눌러 적용하세요. 감시·미리보기·시작프로그램은 공통 설정입니다.",
        "profile_confirm": "‘{name}’ 프로필을 삭제할까요? 설정 저장을 눌러야 삭제가 적용됩니다.",
        "recover": "캐릭터 화면 복구", "reset_default": "기본 외형으로 초기화",
        "recover_help": "안 보이거나 깨지면 ‘화면 복구’로 현재 외형을 다시 표시하세요. ‘기본 외형’은 설정 저장 후 적용됩니다.",
        "recovered": "캐릭터를 주 모니터로 복구했습니다. 허용 목록은 유지됩니다.",
        "random": "임의 캐릭터", "generate": "Qwen으로 생성", "restore": "이전 캐릭터로 변경",
        "model_help": "Qwen이 외형 설계값을 만들고 앱이 직접 그립니다. 애니메이션 모델은 필요 없습니다.\n모델 선택 옆 ‘명령 복사’와 ‘모델 준비 안내’를 이용하세요. 모델별로 최초 1회 다운로드가 필요합니다.",
        "generating": "로컬 모델로 생성 중…", "generated": "새 캐릭터를 만들었습니다. 설정 저장을 눌러 적용하세요.",
        "description": "원하는 캐릭터 설명 (최대 2,000자 · 선택 입력)",
        "description_help": "색·귀·눈 표정·장식·얼굴 무늬·꼬리·날개를 자세히 적으세요. Qwen이 지원되는 도형 중 가까운 특징을 고릅니다. 임의의 그림·의상·머리카락 생성은 지원하지 않습니다. 설명은 로컬 Ollama로만 보내며 설정에 저장하지 않습니다.",
        "description_example": "민트색 몸, 보라색 포인트, 여우 귀와 꼬리, 파란 눈, 행복한 표정, 주근깨, 리본, 요정 날개가 있는 독창적인 숲속 친구",
        "example": "예시 넣기", "clear_description": "설명 지우기", "custom_options": "직접 고르는 외형 옵션",
        "custom_help": "‘자동’ 또는 빈 색상은 Qwen이 정합니다. 직접 고른 값은 설명과 Qwen 결과보다 우선합니다. ‘옵션 적용’은 모델 없이 현재 외형에 선택값만 반영합니다. 미리보기 확인 후 ‘설정 저장’을 누르세요.",
        "auto": "자동", "apply_custom": "옵션 적용 (모델 불필요)", "choose_color": "색 선택…",
        "custom_error": "옵션을 확인하세요: 색상은 #RRGGBB, 설명은 최대 2,000자입니다.",
        "designer_model": "외형 설계 모델", "model_detail": "Qwen2.5 1.5B · 상세 설명 권장",
        "model_fast": "Qwen2.5 0.5B · 가벼움, 특징을 놓칠 수 있음",
        "credit": "기획·요구사항·관리: hobby-programmer-5000\n리깅 고도화·문학 캐릭터 설계·엔지니어링: Antigravity (Google DeepMind)\n구현·문서·검증 지원: ChatGPT (Codex, OpenAI)\n\n앱 코드: MIT · Qt/Python/모델: 각각의 라이선스 적용",
        "status": "감시가 꺼져 있습니다. 캐릭터와 설정만 동작합니다.",
        "demo": "깨물기 애니메이션 미리보기", "pair_help": "코드를 복사했습니다. 확장 설정에서 같은 브라우저와 포트를 선택하고 ‘연결 코드’에 붙여넣은 뒤 ‘연결하고 확인’을 누르세요.",
        "connection_help": "위 ‘확장 설치·연결’을 누르면 도우미가 설치·연결 화면을 엽니다. 마지막 확인창에서 ‘예’를 누르세요.",
        "manual_connection": "수동 연결 — 고급 설정",
        "pair_question": "{browser} 확장을 연결할까요?\n\n설치·연결 도우미 또는 확장에서 연결을 시작했다면 예를 선택하세요.\n{origin}\n\n허용 사이트와 감시 설정은 바뀌지 않습니다.",
        "quit_wait": "캐릭터 생성이 끝난 뒤 종료하세요.", "bridge_error": "브라우저 연결을 시작할 수 없습니다: ",
        "bad_exe": "실행 파일 이름은 .exe로 끝나야 합니다.", "exe_filter": "Windows 실행 파일 (*.exe)",
        "sec_guardian": "집중 지킴이", "sec_appearance": "언어 및 화면", "sec_movement": "캐릭터 이동 및 위치",
        "sec_apps_allowlist": "허용 프로그램 목록", "sec_startup": "감지된 시작프로그램",
        "sec_browser_control": "사이트 제어 및 확장 연결", "sec_browser_sites": "허용 사이트 목록",
        "sec_char_studio": "캐릭터 스튜디오", "sec_char_ai": "로컬 Qwen으로 외형 생성",
        "sec_char_traits": "색상·외형 직접 선택", "sec_adv_art": "GPU 창작 그림 스튜디오",
        "sec_adv_vram": "큰 도형 해석 모델", "sec_about_credits": "프로젝트 및 기여",
        "sec_about_licenses": "모델 및 오픈소스 라이선스",
        "pill_off": "감시 OFF", "pill_preview": "미리보기 ON · 안전", "pill_live": "집중 지킴이 ON",
        "apps_count": "{count}개 허용", "sites_count": "{count}개 규칙", "quick_actions": "빠른 동작",
        "details_general": "동작·제어 상세 안내", "details_rules": "주소 입력 규칙 안내",
        "details_model": "모델 선택 및 Ollama 명령", "details_advanced": "지원 모델 목록 및 주의사항",
        "apps_short": "한 줄에 .exe 파일명 하나씩 입력 (Windows·시스템 창은 항상 보호)",
        "tab_traits": "직접 꾸미기", "tab_ai": "AI 설명 생성 (Qwen)",
        "guard_mode": "감시 모드", "mode_whitelist": "화이트리스트 — 등록한 프로그램만 허용",
        "mode_blacklist": "블랙리스트 (권장) — 등록한 프로그램만 차단",
        "mode_mixed": "혼합 — 허용·차단 모두 지정, 나머지 차단 (가장 엄격)",
        "guard_mode_help": "블랙리스트는 작업 중 중요한 프로세스가 꺼지지 않아 가장 안전합니다. 화이트리스트는 등록한 프로그램만 허용합니다. 혼합은 차단 목록을 무조건 차단하고 허용 목록만 허용하며 등록되지 않은 프로그램도 차단합니다.",
        "sec_blocked_apps": "차단 프로그램 목록", "sec_allowed_apps": "허용 프로그램 목록",
        "blocked_apps_short": "차단할 .exe 파일명을 한 줄에 하나씩 입력",
        "sec_blocked_sites": "차단 사이트 목록", "sec_allowed_sites": "허용 사이트 목록",
        "blocked_sites_placeholder": "차단할 주소를 한 줄에 하나씩 입력",
    },
    "en": {
        "subtitle": "A little companion for a more focused desktop",
        "general": "General", "apps": "Applications", "web": "Browsers", "character": "Character", "about": "About",
        "guard": "Enable focus guardian", "preview": "Preview mode · animate without closing anything",
        "application_control": "Enable application control",
        "application_control_help": "For tab-only control, keep the focus guardian enabled, clear application control and save. Set up website control on the Browsers tab.",
        "visible": "Show desktop companion", "startup": "Run when I sign in to Windows", "language": "Language",
        "theme": "Theme", "theme_dark": "Dark", "theme_light": "Light (white)",
        "walk_direction": "Walking direction", "walk_right": "Right", "walk_left": "Left",
        "pin": "Pin companion at its current position",
        "pin_help": "Save to stop roaming. Left-drag and release to move, pin and save immediately. Uncheck and save to resume walking above the taskbar. Guardian actions return to the pinned position.",
        "walk_behind_windows": "Walk behind windows without blocking the cursor",
        "walk_behind_windows_help": "While walking, the companion moves behind open application windows and lets mouse clicks pass through. It rises briefly only during bite animations; pin it or turn this option off (here or from the tray menu) to click or drag it directly.",
        "walk_help": "Save settings to apply to every character type. When unpinned, bites return to the taskbar and resume your chosen walking direction.",
        "theme_help": "Preview immediately. Save settings to keep your choice for next launch.",
        "advanced": "Advanced", "advanced_models": "Enable larger trait interpreters (same shapes)",
        "creative_art": "Create original artwork… (GPU · separate models)",
        "motion": "Edit hand/foot motion…",
        "art_missing": "The artwork file is missing or corrupt. Restore a previous appearance or generate it again.",
        "art_traits": "This character is generated artwork. Trait options below cannot edit its pixels. Use Create original artwork again to change it. Random/default returns to vector design.",
        "vram_tier": "GPU VRAM capacity (manual)", "vram_unknown": "CPU / unknown",
        "advanced_help": "2/4/6/8 GB are model-selection guides, not GPU detection or a guarantee of fit. You need sufficient free VRAM and system RAM. Ollama determines GPU support and CPU offloading.",
        "advanced_scope": "Larger models may interpret descriptions better; the same vector shapes draw the character. They do not generate new artwork or clothing. Advanced preferences are saved separately from allowlist profiles.",
        "model_memory": "About {size} of model files; inference needs extra memory. Keep Ollama running and download the selected model below first.",
        "model_download": "Download ~{size} · extra free RAM/VRAM needed · keep Ollama running",
        "model_setup": "Model setup guide", "copy_model_command": "Copy command", "command_copied": "Copied",
        "model_command_copied": "Download command copied. Paste into PowerShell, press Enter, wait for success, then generate again in the app.",
        "model_setup_steps": "1. Install and start Ollama (ollama.com).\n2. Choose a GPU VRAM guide in Advanced, then a model in Character. 8 GB system RAM is different from 8 GB GPU VRAM.\n3. Copy that model's command, open PowerShell/Terminal from Win+X, paste and press Enter.\n4. Wait for success. ollama list must show the exact model name. Different names/quantizations are separate models.\n5. Generate with Qwen, inspect the preview and Save settings. Already installed models need no new download. The app does not install automatically.",
        "model_setup_limits": "Sizes are downloads; inference needs extra memory. VRAM guides do not guarantee fit. Start with 0.5B or 1.5B for CPU/unknown. Choose a smaller model if memory is insufficient. This guide does not change prompts or allowlists.",
        "model_missing_detail": "Ollama could not find or support the selected model:\n{model}\nRun in PowerShell: {command}\nWait for success, then generate again. If already installed, update Ollama and verify the exact name.",
        "model_guide_close": "Close", "model_selected": "Selected: {model}",
        "model_small_memory": "Model files: about 0.5 GB for 0.5B / 1.12 GB for 1.5B, plus inference memory. Keep Ollama running.",
        "model_missing": "The selected model is missing or unsupported by Ollama. Run the displayed ollama pull command, update Ollama, then try again.",
        "model_memory_error": "Not enough memory to run this model. Choose a smaller model or close other models/GPU tasks, then retry. Your current character is retained.",
        "model_service_error": "Ollama could not run the model. Check Ollama status, supported version and available memory, then retry.",
        "ollama_unavailable": "Ollama is unreachable or generation timed out. Start Ollama; if generation is slow, try a smaller model.",
        "save": "Save settings", "close": "Back to tray", "saved": "Settings saved.",
        "intro": "Use preview mode to check the allowlists for the controls you enable.",
        "apps_help": "Enter one executable filename per line. Pasted paths are reduced to filenames.\nWindows, graphics/overlay helpers and this app are always protected. All files with the same name are allowed.",
        "browse": "Add executable…", "running": "Add open application…", "startup_scan": "Rescan startup apps",
        "browser_help": "Install and pair the extension in each browser. Built-in new-tab/home and settings pages are allowed initially.\nDomains allow whole sites; a URL path limits access to that section. Both http:// and https:// URLs work.",
        "settings_pages_title": "Browser settings pages",
        "allow_settings_pages": "Allow this browser's settings pages",
        "settings_pages_help": "Allows the selected browser's settings addresses and subpages. Save settings to apply in this profile. Add ordinary websites to the list below.",
        "browser_on": "Apply website allow and block lists to this browser", "pair": "Copy connection code", "extension": "Open extension folder",
        "website_control": "Website control ON/OFF — applies immediately",
        "website_help": "OFF controls applications only and leaves browser tabs alone. Website control requires the separate extension.",
        "setup": "Install/connect extension…", "connected": "Extension connected", "not_connected": "Extension not connected — use Install/connect",
        "website_saved": "Website control saved immediately. Application guardian settings are unchanged.",
        "connection_code": "Connection code", "port": "Port", "startup_list": "Startup applications",
        "rules": "Enter one allowed address per line. HTTP and HTTPS match separately. Without a port, HTTP matches port 80 and HTTPS matches port 443. To allow another port, include it as in http://127.0.0.1:3000.\nEnter just 127.0.0.1 to allow all HTTP and HTTPS ports on that IP.",
        "site_line": "Allowed address, line {line}: {message}",
        "invalid_url": "Enter a domain or a complete http:// or https:// URL including its hostname.",
        "invalid_port": "Enter a port between 1 and 65535.",
        "invalid_path": "Remove dot segments, backslashes and encoded separators from the path.",
        "invalid_wildcard": "Use * only as a subdomain prefix (*.host) or a final /* path suffix.",
        "invalid_subdomain": "Use a domain such as example.com to include subdomains. Add IP addresses and localhost individually.",
        "add_site": "Add address", "include_subdomains": "Include subdomains of this address",
        "subdomain_help": "You can enter console.example.com directly. Check to add the entered host and its subdomains together: example.com + *.example.com. Path, query, HTTP(S) and port constraints are retained.",
        "site_added": "Updated the list. Save settings to apply it.",
        "profile": "Allowlist profile", "profile_new": "Save as…", "profile_rename": "Rename…", "profile_delete": "Delete",
        "profile_name": "Profile name (1–64 characters)", "profile_error": "Use a unique name. Keep 1–32 profiles; the last profile cannot be deleted.",
        "profile_help": "Stores applications and per-browser sites together. Select or edit a profile, then Save settings to apply. Guardian, preview and startup apps are shared.",
        "profile_confirm": "Delete profile ‘{name}’? Save settings to apply the deletion.",
        "recover": "Recover companion on screen", "reset_default": "Reset default appearance",
        "recover_help": "If missing or broken, recover the current appearance on screen. Resetting the default appearance takes effect after Save settings.",
        "recovered": "Companion recovered on the primary monitor. Allowlists are unchanged.",
        "random": "Random character", "generate": "Generate with Qwen", "restore": "Use previous character",
        "model_help": "Qwen designs appearance parameters; the app draws and animates them. No motion model is required.\nUse Copy command and Model setup guide beside the selector. Each model needs its own first download.",
        "generating": "Generating with local model…", "generated": "Character created. Save settings to apply it.",
        "description": "Describe your character (optional · up to 2,000 characters)",
        "description_help": "Describe colors, ears, eye expression, accessory, face markings, tail and wings. Qwen picks the closest supported shapes. Arbitrary artwork, clothing and hairstyles are not supported. The description goes only to local Ollama and is not saved in settings.",
        "description_example": "An original woodland friend with a mint body, purple accents, fox ears and tail, blue eyes, a happy expression, freckles, a bow and fairy wings",
        "example": "Insert example", "clear_description": "Clear description", "custom_options": "Choose appearance options",
        "custom_help": "Auto or blank colors let Qwen choose. Explicit choices override the description and model output. Apply options changes only the selected traits of the current appearance, without a model. Check the preview, then Save settings.",
        "auto": "Auto", "apply_custom": "Apply options (no model needed)", "choose_color": "Choose color…",
        "custom_error": "Check options: colors must be #RRGGBB and the description at most 2,000 characters.",
        "designer_model": "Appearance model", "model_detail": "Qwen2.5 1.5B · recommended for descriptions",
        "model_fast": "Qwen2.5 0.5B · lighter, may miss requested traits",
        "credit": "Product direction, requirements, maintenance: hobby-programmer-5000\nRigging advancement, literary character design & engineering: Antigravity (Google DeepMind)\nImplementation, documentation, validation assistance: ChatGPT (Codex, OpenAI)\n\nApp code: MIT · Qt, Python and model retain their own licenses",
        "status": "Guardian is off. Only the companion and settings are active.",
        "demo": "Preview bite animation", "pair_help": "Code copied. In extension settings, choose this browser and port, paste into Connection code, then click Connect and test.",
        "connection_help": "Use Install/connect extension above. Its helper opens installation and connection pages; approve the final request in this app.",
        "manual_connection": "Manual connection — advanced",
        "pair_question": "Connect this {browser} extension?\n\nChoose Yes if you started connection in the setup helper or the extension.\n{origin}\n\nAllowlist and guardian settings will stay as configured.",
        "quit_wait": "Wait for character generation to finish before quitting.", "bridge_error": "Browser connection unavailable: ",
        "bad_exe": "Executable names must end with .exe.", "exe_filter": "Windows application (*.exe)",
        "sec_guardian": "Focus guardian", "sec_appearance": "Language & display", "sec_movement": "Companion movement & window layer",
        "sec_apps_allowlist": "Allowed applications", "sec_startup": "Detected startup applications",
        "sec_browser_control": "Website control & extension", "sec_browser_sites": "Allowed websites",
        "sec_char_studio": "Character studio", "sec_char_ai": "Describe with local Qwen",
        "sec_char_traits": "Direct colors & traits", "sec_adv_art": "GPU artwork studio",
        "sec_adv_vram": "Larger trait interpreters", "sec_about_credits": "Project & credits",
        "sec_about_licenses": "Models & open-source notices",
        "pill_off": "Guardian OFF", "pill_preview": "Preview ON · Safe", "pill_live": "Guardian LIVE",
        "apps_count": "{count} allowed", "sites_count": "{count} rules", "quick_actions": "Quick actions",
        "details_general": "Behavior & control details", "details_rules": "Address rule guide",
        "details_model": "Model selector & Ollama command", "details_advanced": "Supported tiers & notes",
        "apps_short": "One .exe filename per line (Windows & system windows are always protected)",
        "tab_traits": "Direct traits", "tab_ai": "AI description (Qwen)",
        "guard_mode": "Guard mode", "mode_whitelist": "Whitelist — allow only listed apps",
        "mode_blacklist": "Blacklist (recommended) — block only listed apps",
        "mode_mixed": "Mixed — allow and block lists, rest blocked (strictest)",
        "guard_mode_help": "Blacklist is safest for work: only listed apps are blocked, everything else runs freely. Whitelist allows only listed apps. Mixed always blocks blocklisted items, allows only allowlisted items, and blocks everything else.",
        "sec_blocked_apps": "Blocked applications", "sec_allowed_apps": "Allowed applications",
        "blocked_apps_short": "One .exe filename per line to block",
        "sec_blocked_sites": "Blocked websites", "sec_allowed_sites": "Allowed websites",
        "blocked_sites_placeholder": "Enter one blocked address per line",
    },
}

STYLE = build_stylesheet("dark")


def theme_style(theme):
    return build_stylesheet("light" if theme == "light" else "dark")


CHARACTER_LABELS = {
    "en": {
        "body": "Body color", "accent": "Accent color", "eye_color": "Eye color", "ears": "Ears",
        "accessory": "Accessory", "eyes": "Eye expression", "markings": "Face markings", "tail": "Tail", "wings": "Wings",
        "rabbit": "Rabbit", "cat": "Cat", "bear": "Bear", "fox": "Fox", "none": "None", "scarf": "Scarf",
        "star": "Star", "leaf": "Leaf", "bow": "Bow", "bell": "Bell", "round": "Round", "sleepy": "Sleepy",
        "happy": "Happy", "freckles": "Freckles", "stripes": "Stripes", "spots": "Spots", "puff": "Puff",
        "fairy": "Fairy", "bat": "Bat",
    },
    "ko": {
        "body": "몸 색상", "accent": "포인트 색상", "eye_color": "눈 색상", "ears": "귀",
        "accessory": "장식", "eyes": "눈 표정", "markings": "얼굴 무늬", "tail": "꼬리", "wings": "날개",
        "rabbit": "토끼", "cat": "고양이", "bear": "곰", "fox": "여우", "none": "없음", "scarf": "목도리",
        "star": "별", "leaf": "나뭇잎", "bow": "리본", "bell": "방울", "round": "동그란 눈", "sleepy": "졸린 눈",
        "happy": "웃는 눈", "freckles": "주근깨", "stripes": "줄무늬", "spots": "반점", "puff": "방울 꼬리",
        "fairy": "요정", "bat": "박쥐",
    },
}


class GenerationWorker(QThread):
    succeeded = Signal(dict)
    failed = Signal(str)

    def __init__(self, description="", overrides=None, model=MODEL, parent=None):
        super().__init__(parent)
        self.description = description
        self.overrides = dict(overrides or {})
        self.model = model

    def run(self):
        try:
            self.succeeded.emit(generate_character(self.description, self.overrides, self.model))
        except Exception as error:
            self.failed.emit(str(error))
        finally:
            self.description = ""


def model_setup_rows():
    return (("CPU", MODEL, "0.49 GB"), ("2 GB / CPU", DETAIL_MODEL, "1.12 GB"),
            *((f"{info[0]} GB", model, info[2]) for model, info in GPU_MODELS.items()))


class ModelSetupDialog(QDialog):
    """Local help only: no model download, inference, or settings mutation."""
    def __init__(self, selected_model, language="en", parent=None):
        super().__init__(parent)
        self.t = TEXT["ko" if language == "ko" else "en"]
        self.setWindowTitle(self.t["model_setup"])
        self.resize(780, 640)
        self.setMinimumSize(650, 520)
        theme_name = parent.theme.currentData() if parent is not None and hasattr(parent, "theme") else "dark"
        apply_theme(self, theme_name)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(10)
        title = QLabel(self.t["model_setup"])
        title.setObjectName("setupTitle")
        outer.addWidget(title)
        selected = QLabel(self.t["model_selected"].format(model=selected_model))
        selected.setObjectName("pill")
        selected.setWordWrap(True)
        selected.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        outer.addWidget(selected, alignment=Qt.AlignmentFlag.AlignLeft)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(6, 6, 10, 6)
        layout.setSpacing(10)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetMinAndMaxSize)
        steps = make_helper_label(self.t["model_setup_steps"])
        layout.addWidget(steps)
        self.command_fields = {}
        self.copy_buttons = {}
        for tier, model, size in model_setup_rows():
            heading = make_section_title(f"{tier} · {model[6:]} · {size}")
            layout.addWidget(heading)
            row = QHBoxLayout()
            row.setSpacing(8)
            command = QLineEdit("ollama pull " + model)
            command.setObjectName("monoField")
            command.setReadOnly(True)
            self.command_fields[model] = command
            row.addWidget(command, 1)
            copy_btn = QPushButton(self.t["copy_model_command"])
            copy_btn.clicked.connect(lambda _, model=model: self.copy_command(model))
            self.copy_buttons[model] = copy_btn
            row.addWidget(copy_btn)
            layout.addLayout(row)
        limits = QLabel(self.t["model_setup_limits"])
        limits.setObjectName("modelSetupLimits")
        limits.setWordWrap(True)
        layout.addWidget(limits)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        footer = QHBoxLayout()
        footer.addStretch()
        close = QPushButton(self.t["model_guide_close"])
        close.setObjectName("primary")
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        outer.addLayout(footer)

    def copy_command(self, model):
        QApplication.clipboard().setText(self.command_fields[model].text())
        self.copy_buttons[model].setText(self.t["command_copied"])


class SettingsDialog(QDialog):
    applied = Signal()
    language_changed = Signal()
    demo_requested = Signal()
    recovery_requested = Signal()

    def __init__(self, settings, parent=None, connection_check=None, position_provider=None):
        super().__init__(parent)
        self.settings = settings
        self.library_root = settings.path.parent / "character-library"
        self.config = settings.snapshot()
        self.t = TEXT.get(self.config["language"], TEXT["en"])
        self.worker = None
        self.connection_check = connection_check or (lambda _: False)
        self.position_provider = position_provider
        self.setup_dialog = None
        self.setWindowTitle("Pawzura")
        self.resize(960, 680)
        self.setMinimumSize(820, 600)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Left Navigation Sidebar (Windows 11 / Raycast / Obsidian pattern)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(202)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 18, 14, 14)
        side_layout.setSpacing(6)
        brand = QLabel("Pawzura")
        brand.setObjectName("brand")
        side_layout.addWidget(brand)
        self.guard_pill = QLabel()
        self.guard_pill.setObjectName("pill")
        side_layout.addWidget(self.guard_pill, 0, Qt.AlignmentFlag.AlignLeft)
        side_layout.addSpacing(8)
        self.nav_buttons = []
        self.nav_layout = QVBoxLayout()
        self.nav_layout.setSpacing(3)
        side_layout.addLayout(self.nav_layout)
        side_layout.addStretch()
        side_layout.addWidget(make_divider())
        side_layout.addSpacing(4)
        self.build_profiles(side_layout)
        ver = QLabel(f"v{__version__}")
        ver.setObjectName("helper")
        side_layout.addWidget(ver)
        root.addWidget(sidebar)

        # Right Focused Content Column
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(20, 14, 20, 14)
        right_layout.setSpacing(10)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("contentTabs")
        self.tabs.tabBar().hide()
        self.tabs.currentChanged.connect(self.sync_nav)
        right_layout.addWidget(self.tabs, 1)
        self.build_general()
        self.build_apps()
        self.build_browsers()
        self.build_character()
        self.build_advanced()
        self.build_about()
        self.sync_nav(0)
        self.walk_direction.currentIndexChanged.connect(self.preview_walk_direction)
        self.preview_walk_direction()
        self.preview_theme(self.config.get("theme", "dark"))
        self.refresh_guard_pill()

        # Compact bottom bar: subtle status + actions
        self.message = QLabel(self.t["status"] if not self.config["guard_enabled"] else self.t["preview"] if self.config["preview_only"] else self.t["guard"])
        self.message.setObjectName("status")
        self.message.setWordWrap(True)
        self.message.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        set_status_kind(self.message, "neutral" if not self.config["guard_enabled"] else "safe" if self.config["preview_only"] else "warn")
        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addWidget(self.message, 1)
        close = QPushButton(self.t["close"])
        close.clicked.connect(self.hide)
        save = QPushButton(self.t["save"])
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        footer.addWidget(close)
        footer.addWidget(save)
        right_layout.addLayout(footer)
        root.addWidget(right, 1)

        self.save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self.save_shortcut.activated.connect(self.save)
        self.connection_timer = QTimer(self)
        self.connection_timer.timeout.connect(self.refresh_connection)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_connection()
        if not self.connection_timer.isActive():
            self.connection_timer.start(1000)

    def hideEvent(self, event):
        super().hideEvent(event)
        if self.connection_timer.isActive():
            self.connection_timer.stop()

    def sync_nav(self, index):
        for idx, btn in enumerate(self.nav_buttons):
            active = "true" if idx == index else "false"
            if btn.property("activeNav") != active:
                btn.setProperty("activeNav", active)
                style = btn.style()
                if style is not None:
                    style.unpolish(btn)
                    style.polish(btn)

    def refresh_guard_pill(self):
        if not self.guard.isChecked():
            self.guard_pill.setText(self.t["pill_off"])
            set_status_kind(self.guard_pill, "neutral")
        elif self.preview.isChecked():
            self.guard_pill.setText(self.t["pill_preview"])
            set_status_kind(self.guard_pill, "safe")
        else:
            self.guard_pill.setText(self.t["pill_live"])
            set_status_kind(self.guard_pill, "warn")

    def build_profiles(self, outer):
        profile_label = QLabel(self.t["profile"])
        profile_label.setObjectName("helper")
        profile_label.setToolTip(self.t["profile_help"])
        outer.addWidget(profile_label)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.profile_select = QComboBox()
        self.profile_select.setObjectName("sidebarCombo")
        self.profile_select.addItems(self.config["profiles"])
        self.profile_select.setCurrentText(self.config["active_profile"])
        self.profile_select.setToolTip(self.t["profile_help"])
        self.profile_select.setAccessibleDescription(self.t["profile_help"])
        self.profile_select.currentTextChanged.connect(self.switch_profile)
        row.addWidget(self.profile_select, 1)
        menu_btn = QPushButton("...")
        menu_btn.setObjectName("iconBtn")
        menu_btn.setToolTip(self.t["profile"])
        menu_btn.setAccessibleName(self.t["profile"])
        menu = QMenu(menu_btn)
        menu.addAction(self.t["profile_new"], self.new_profile)
        menu.addAction(self.t["profile_rename"], self.rename_profile)
        menu.addSeparator()
        menu.addAction(self.t["profile_delete"], self.delete_profile)
        menu_btn.setMenu(menu)
        self.profile_menu_button = menu_btn
        row.addWidget(menu_btn)
        outer.addLayout(row)

    def store_profile(self):
        self.store_browser()
        apps = sorted({normalize_app(line) for line in self.apps.toPlainText().splitlines() if line.strip()})
        if any(not app.endswith(".exe") for app in apps):
            raise ValueError(self.t["bad_exe"])
        blocked = sorted({normalize_app(line) for line in self.blocked_apps.toPlainText().splitlines() if line.strip()})
        if any(not app.endswith(".exe") for app in blocked):
            raise ValueError(self.t["bad_exe"])
        self.config["allowed_apps"] = apps
        self.config["blocked_apps"] = blocked
        self.config["profiles"][self.config["active_profile"]] = profile_lists(self.config)

    def refresh_profiles(self):
        self.profile_select.blockSignals(True)
        self.profile_select.clear()
        self.profile_select.addItems(self.config["profiles"])
        self.profile_select.setCurrentText(self.config["active_profile"])
        self.profile_select.blockSignals(False)

    def load_profile(self, name):
        self.config.update(copy.deepcopy(self.config["profiles"][name]))
        self.config["active_profile"] = name
        self.apps.setPlainText("\n".join(self.config["allowed_apps"]))
        self.blocked_apps.setPlainText("\n".join(self.config.get("blocked_apps", [])))
        self.load_browser()
        self.refresh_profiles()

    def switch_profile(self, name):
        if not name or name == self.config["active_profile"]:
            return
        try:
            self.store_profile()
            self.load_profile(name)
            self.message.setText(self.t["profile_help"])
        except ValueError as error:
            self.message.setText(str(error))
            self.refresh_profiles()

    def request_profile_name(self, current=""):
        name, ok = QInputDialog.getText(self, "Pawzura", self.t["profile_name"], text=current)
        if not ok:
            return None
        name = name.strip()
        if not name or len(name) > 64 or any(existing.casefold() == name.casefold() for existing in self.config["profiles"] if existing != current):
            raise ValueError(self.t["profile_error"])
        return name

    def new_profile(self):
        try:
            self.store_profile()
            if len(self.config["profiles"]) >= 32:
                raise ValueError(self.t["profile_error"])
            name = self.request_profile_name()
            if name:
                self.config["profiles"][name] = profile_lists(self.config)
                self.load_profile(name)
                self.message.setText(self.t["profile_help"])
        except ValueError as error:
            self.message.setText(str(error))

    def rename_profile(self):
        try:
            self.store_profile()
            current = self.config["active_profile"]
            name = self.request_profile_name(current)
            if name and name != current:
                self.config["profiles"][name] = self.config["profiles"].pop(current)
                self.config["active_profile"] = name
                self.refresh_profiles()
        except ValueError as error:
            self.message.setText(str(error))

    def delete_profile(self):
        if len(self.config["profiles"]) <= 1:
            self.message.setText(self.t["profile_error"])
            return
        name = self.config["active_profile"]
        if QMessageBox.question(self, "Pawzura", self.t["profile_confirm"].format(name=name), QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            del self.config["profiles"][name]
            self.load_profile(next(iter(self.config["profiles"])))

    def page(self, title):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(2, 2, 8, 6)
        layout.setSpacing(12)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        idx = self.tabs.addTab(scroll, self.t[title])
        nav = QPushButton(self.t[title])
        nav.setObjectName("navBtn")
        nav.clicked.connect(lambda _=False, i=idx: self.tabs.setCurrentIndex(i))
        self.nav_buttons.append(nav)
        self.nav_layout.addWidget(nav)
        return layout

    def label(self, text):
        return make_helper_label(text)

    def build_general(self):
        layout = self.page("general")
        page_title = QLabel(self.t["general"])
        page_title.setObjectName("pageTitle")
        layout.addWidget(page_title)
        layout.addWidget(make_helper_label(self.t["subtitle"]))

        # Card 1: Focus Guardian (concise, zero prose walls)
        guard_card, guard_layout = make_card()
        guard_head = QHBoxLayout()
        guard_head.addWidget(make_section_title(self.t["sec_guardian"]))
        guard_head.addStretch()
        demo = QPushButton(self.t["demo"])
        demo.setObjectName("accentOutline")
        demo.clicked.connect(self.demo_requested.emit)
        guard_head.addWidget(demo)
        guard_layout.addLayout(guard_head)
        self.guard = QCheckBox(self.t["guard"])
        self.guard.setObjectName("emphasisCheck")
        self.preview = QCheckBox(self.t["preview"])
        self.application_control = QCheckBox(self.t["application_control"])
        self.application_control.setToolTip(self.t["application_control_help"])
        for widget, key in (
            (self.guard, "guard_enabled"),
            (self.preview, "preview_only"),
            (self.application_control, "application_control_enabled"),
        ):
            widget.setChecked(self.config[key])
            guard_layout.addWidget(widget)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        mode_label = QLabel(self.t["guard_mode"])
        mode_label.setObjectName("helper")
        mode_row.addWidget(mode_label)
        self.guard_mode = QComboBox()
        self.guard_mode.addItem(self.t["mode_blacklist"], "blacklist")
        self.guard_mode.addItem(self.t["mode_whitelist"], "whitelist")
        self.guard_mode.addItem(self.t["mode_mixed"], "mixed")
        self.guard_mode.setCurrentIndex(max(0, self.guard_mode.findData(self.config.get("guard_mode", "whitelist"))))
        self.guard_mode.setToolTip(self.t["guard_mode_help"])
        self.guard_mode.currentIndexChanged.connect(self.on_guard_mode_changed)
        mode_row.addWidget(self.guard_mode, 1)
        guard_layout.addLayout(mode_row)
        self.guard.toggled.connect(self.refresh_guard_pill)
        self.preview.toggled.connect(self.refresh_guard_pill)
        layout.addWidget(guard_card)

        # Card 2: Language, Theme & Walking Direction (compact 3-column bar, always above fold)
        display_card, display_layout = make_card()
        display_layout.addWidget(make_section_title(self.t["sec_appearance"]))
        combo_grid = QGridLayout()
        combo_grid.setSpacing(10)
        self.language = QComboBox()
        self.language.addItem("English", "en")
        self.language.addItem("한국어", "ko")
        self.language.setCurrentIndex(self.language.findData(self.config["language"]))
        self.theme = QComboBox()
        self.theme.addItem(self.t["theme_dark"], "dark")
        self.theme.addItem(self.t["theme_light"], "light")
        self.theme.setCurrentIndex(max(0, self.theme.findData(self.config.get("theme", "dark"))))
        self.theme.setToolTip(self.t["theme_help"])
        self.theme.currentIndexChanged.connect(lambda: self.preview_theme(self.theme.currentData()))
        self.walk_direction = QComboBox()
        self.walk_direction.addItem(self.t["walk_right"], "right")
        self.walk_direction.addItem(self.t["walk_left"], "left")
        self.walk_direction.setCurrentIndex(self.walk_direction.findData(self.config["walk_direction"]))
        self.walk_direction.setToolTip(self.t["walk_help"])
        for col, (lbl_key, combo) in enumerate((("language", self.language), ("theme", self.theme), ("walk_direction", self.walk_direction))):
            lbl = QLabel(self.t[lbl_key])
            lbl.setObjectName("helper")
            combo_grid.addWidget(lbl, 0, col)
            combo_grid.addWidget(combo, 1, col)
        display_layout.addLayout(combo_grid)
        layout.addWidget(display_card)

        # Card 3: Companion Behavior (clean 2x2 toggle grid)
        move_card, move_layout = make_card()
        move_layout.addWidget(make_section_title(self.t["sec_movement"]))
        checks_grid = QGridLayout()
        checks_grid.setSpacing(8)
        self.visible = QCheckBox(self.t["visible"])
        self.visible.setChecked(self.config["pet_visible"])
        self.walk_behind_windows = QCheckBox(self.t["walk_behind_windows"])
        self.walk_behind_windows.setChecked(self.config["walk_behind_windows"])
        self.walk_behind_windows.setToolTip(self.t["walk_behind_windows_help"])
        self.pin = QCheckBox(self.t["pin"])
        self.pin.setChecked(self.config["pet_pinned"])
        self.pin.setToolTip(self.t["pin_help"])
        self.startup = QCheckBox(self.t["startup"])
        self.startup.setChecked(self.config["start_at_login"])
        checks_grid.addWidget(self.visible, 0, 0)
        checks_grid.addWidget(self.startup, 0, 1)
        checks_grid.addWidget(self.walk_behind_windows, 1, 0)
        checks_grid.addWidget(self.pin, 1, 1)
        move_layout.addLayout(checks_grid)
        layout.addWidget(move_card)

        # Progressive Disclosure: full explanatory notes tucked cleanly away
        details, details_layout = make_collapsible(self.t["details_general"], expanded=False)
        for key in ("intro", "application_control_help", "walk_behind_windows_help", "pin_help", "walk_help", "theme_help"):
            details_layout.addWidget(make_helper_label("• " + self.t[key]))
        layout.addWidget(details)
        layout.addStretch()

    def preview_walk_direction(self):
        self.character_preview.facing = -1 if self.walk_direction.currentData() == "left" else 1
        self.character_preview.update()

    def preview_theme(self, theme):
        apply_theme(self, theme)
        if hasattr(self, "character_preview"):
            self.character_preview.theme = theme
            self.character_preview.update()
        if hasattr(self, "color_swatches"):
            for key in self.color_swatches:
                self.update_color_swatch(key)

    def on_guard_mode_changed(self):
        self.refresh_mode_visibility()

    def refresh_mode_visibility(self):
        mode = self.guard_mode.currentData() if hasattr(self, "guard_mode") else "whitelist"
        if hasattr(self, "apps"):
            show_allowed = mode in ("whitelist", "mixed")
            self.apps.setVisible(show_allowed)
            if hasattr(self, "apps_section_title"):
                self.apps_section_title.setVisible(show_allowed)
            if hasattr(self, "apps_short_label"):
                self.apps_short_label.setVisible(show_allowed)
        if hasattr(self, "blocked_apps"):
            show_blocked = mode in ("blacklist", "mixed")
            self.blocked_apps.setVisible(show_blocked)
            if hasattr(self, "blocked_apps_section_title"):
                self.blocked_apps_section_title.setVisible(show_blocked)
            if hasattr(self, "blocked_apps_short_label"):
                self.blocked_apps_short_label.setVisible(show_blocked)
        if hasattr(self, "sites"):
            show_allowed_sites = mode in ("whitelist", "mixed")
            self.sites.setVisible(show_allowed_sites)
            if hasattr(self, "sites_card"):
                self.sites_card.setVisible(show_allowed_sites)
        if hasattr(self, "blocked_sites"):
            show_blocked_sites = mode in ("blacklist", "mixed")
            self.blocked_sites.setVisible(show_blocked_sites)
            if hasattr(self, "blocked_sites_card"):
                self.blocked_sites_card.setVisible(show_blocked_sites)

    def refresh_apps_count(self):
        if hasattr(self, "apps_count_pill"):
            count = sum(1 for line in self.apps.toPlainText().splitlines() if line.strip())
            self.apps_count_pill.setText(self.t["apps_count"].format(count=count))

    def build_apps(self):
        layout = self.page("apps")
        head = QHBoxLayout()
        page_title = QLabel(self.t["apps"])
        page_title.setObjectName("pageTitle")
        head.addWidget(page_title)
        self.apps_count_pill = QLabel()
        self.apps_count_pill.setObjectName("pill")
        head.addWidget(self.apps_count_pill)
        head.addStretch()
        browse = QPushButton(self.t["browse"])
        browse.setObjectName("accentOutline")
        browse.clicked.connect(self.browse_app)
        running = QPushButton(self.t["running"])
        running.clicked.connect(self.add_running)
        head.addWidget(browse)
        head.addWidget(running)
        layout.addLayout(head)

        self.apps_section_title = make_section_title(self.t["sec_allowed_apps"])
        layout.addWidget(self.apps_section_title)
        self.apps_short_label = make_helper_label(self.t["apps_short"])
        layout.addWidget(self.apps_short_label)

        self.apps = QPlainTextEdit("\n".join(self.config["allowed_apps"]))
        self.apps.setObjectName("monoField")
        self.apps.setMinimumHeight(180)
        self.apps.textChanged.connect(self.refresh_apps_count)
        layout.addWidget(self.apps, 1)

        self.blocked_apps_section_title = make_section_title(self.t["sec_blocked_apps"])
        layout.addWidget(self.blocked_apps_section_title)
        self.blocked_apps_short_label = make_helper_label(self.t["blocked_apps_short"])
        layout.addWidget(self.blocked_apps_short_label)

        self.blocked_apps = QPlainTextEdit("\n".join(self.config.get("blocked_apps", [])))
        self.blocked_apps.setObjectName("monoField")
        self.blocked_apps.setMinimumHeight(180)
        layout.addWidget(self.blocked_apps, 1)

        self.refresh_mode_visibility()

        startup_box, startup_layout = make_collapsible(self.t["sec_startup"], expanded=False)
        scan = QPushButton(self.t["startup_scan"])
        scan.clicked.connect(self.rescan_startup)
        startup_layout.addWidget(scan, alignment=Qt.AlignmentFlag.AlignLeft)
        self.startup_label = make_helper_label(self.t["startup_list"] + ": " + ", ".join(self.config["startup_apps"]))
        startup_layout.addWidget(self.startup_label)
        layout.addWidget(startup_box)
        self.refresh_apps_count()

    def browse_app(self):
        filename, _ = QFileDialog.getOpenFileName(self, self.t["browse"], "", self.t["exe_filter"])
        if filename:
            self.apps.appendPlainText(normalize_app(filename))

    def add_running(self):
        names = sorted({normalize_app(w.executable) for w in windows.list_windows()})
        item, ok = QInputDialog.getItem(self, "Pawzura", self.t["running"], names, 0, False)
        if ok and item:
            self.apps.appendPlainText(item)

    def rescan_startup(self):
        self.config["startup_apps"] = windows.startup_apps()
        self.startup_label.setText(self.t["startup_list"] + ": " + ", ".join(self.config["startup_apps"]))

    def refresh_sites_count(self):
        if hasattr(self, "sites_count_pill"):
            count = sum(1 for line in self.sites.toPlainText().splitlines() if line.strip())
            self.sites_count_pill.setText(self.t["sites_count"].format(count=count))

    def build_browsers(self):
        layout = self.page("web")
        page_head = QHBoxLayout()
        page_title = QLabel(self.t["web"])
        page_title.setObjectName("pageTitle")
        page_head.addWidget(page_title)
        page_head.addStretch()
        self.connection_status = QLabel(self.t["not_connected"])
        self.connection_status.setObjectName("pill")
        set_status_kind(self.connection_status, "neutral")
        page_head.addWidget(self.connection_status)
        layout.addLayout(page_head)

        # Compact Master Control Card (zero prose walls)
        control_card, control_layout = make_card()
        self.website_control = QCheckBox(self.t["website_control"].replace("ON/OFF", "ON" if self.config["browser_control_enabled"] else "OFF"))
        self.website_control.setObjectName("emphasisCheck")
        self.website_control.setToolTip(self.t["website_help"])
        self.website_control.setChecked(self.config["browser_control_enabled"])
        self.website_control.toggled.connect(self.toggle_website_control)
        control_layout.addWidget(self.website_control)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.browser_select = QComboBox()
        self.browser_select.addItems(BROWSERS)
        self.browser_select.setMaximumWidth(140)
        row.addWidget(self.browser_select)
        self.setup_button = QPushButton(self.t["setup"])
        self.setup_button.setObjectName("primary")
        self.setup_button.clicked.connect(self.open_setup)
        row.addWidget(self.setup_button)
        self.browser_on = QCheckBox(self.t["browser_on"])
        row.addWidget(self.browser_on, 1)
        control_layout.addLayout(row)
        layout.addWidget(control_card)

        # Allowed Websites Card
        self.sites_card, sites_layout = make_card()
        sites_head = QHBoxLayout()
        sites_head.addWidget(make_section_title(self.t["sec_allowed_sites"]))
        sites_head.addStretch()
        self.sites_count_pill = QLabel()
        self.sites_count_pill.setObjectName("pill")
        sites_head.addWidget(self.sites_count_pill)
        sites_layout.addLayout(sites_head)
        add_row = QHBoxLayout()
        add_row.setSpacing(8)
        self.site_entry = QLineEdit()
        self.site_entry.setPlaceholderText("https://console.example.com")
        self.site_entry.setAccessibleName(self.t["add_site"])
        self.site_entry.returnPressed.connect(self.add_site)
        add_row.addWidget(self.site_entry, 1)
        add = QPushButton(self.t["add_site"])
        add.setObjectName("accentOutline")
        add.clicked.connect(self.add_site)
        add_row.addWidget(add)
        sites_layout.addLayout(add_row)
        self.include_subdomains = QCheckBox(self.t["include_subdomains"])
        self.include_subdomains.setToolTip(self.t["subdomain_help"])
        self.include_subdomains.setAccessibleDescription(self.t["subdomain_help"])
        sites_layout.addWidget(self.include_subdomains)
        self.sites = QPlainTextEdit()
        self.sites.setObjectName("monoField")
        self.sites.setMinimumHeight(140)
        self.sites.setPlaceholderText("https://console.example.com\nexample.com/*\n*.example.com\n127.0.0.1")
        self.sites.textChanged.connect(self.refresh_sites_count)
        sites_layout.addWidget(self.sites, 1)
        layout.addWidget(self.sites_card, 1)

        # Blocked Websites Card
        self.blocked_sites_card, blocked_sites_layout = make_card()
        blocked_sites_layout.addWidget(make_section_title(self.t["sec_blocked_sites"]))
        self.blocked_sites = QPlainTextEdit()
        self.blocked_sites.setObjectName("monoField")
        self.blocked_sites.setMinimumHeight(140)
        self.blocked_sites.setPlaceholderText(self.t["blocked_sites_placeholder"])
        blocked_sites_layout.addWidget(self.blocked_sites, 1)
        layout.addWidget(self.blocked_sites_card, 1)

        # Collapsed Progressive Disclosures (Internal Settings Pages, Rule Guide, Manual Connection)
        sp_box, sp_layout = make_collapsible(self.t["settings_pages_title"], expanded=False)
        self.settings_pages_group = QGroupBox(self.t["settings_pages_title"])
        self.settings_pages_group.setToolTip(self.t["settings_pages_help"])
        settings_pages_layout = QVBoxLayout(self.settings_pages_group)
        settings_pages_layout.setSpacing(6)
        self.allow_settings_pages = QCheckBox(self.t["allow_settings_pages"])
        self.allow_settings_pages.setToolTip(self.t["settings_pages_help"])
        self.allow_settings_pages.setAccessibleDescription(self.t["settings_pages_help"])
        settings_pages_layout.addWidget(self.allow_settings_pages)
        self.settings_pages_addresses = QLineEdit()
        self.settings_pages_addresses.setObjectName("monoField")
        self.settings_pages_addresses.setReadOnly(True)
        self.settings_pages_addresses.setAccessibleName(self.t["settings_pages_title"])
        settings_pages_layout.addWidget(self.settings_pages_addresses)
        sp_layout.addWidget(self.settings_pages_group)
        layout.addWidget(sp_box)

        rules_box, rules_layout = make_collapsible(self.t["details_rules"], expanded=False)
        rules_layout.addWidget(make_helper_label(self.t["website_help"]))
        rules_layout.addWidget(make_helper_label(self.t["rules"]))
        rules_layout.addWidget(make_helper_label(self.t["connection_help"]))
        layout.addWidget(rules_box)

        manual_box, manual_layout = make_collapsible(self.t["manual_connection"], expanded=False)
        connection = QFormLayout()
        connection.setSpacing(8)
        self.connection_code = QLineEdit(self.config["bridge_token"])
        self.connection_code.setObjectName("monoField")
        self.connection_code.setReadOnly(True)
        self.connection_code.setEchoMode(QLineEdit.EchoMode.Password)
        connection.addRow(self.t["connection_code"], self.connection_code)
        port_label = QLabel(str(self.config["bridge_port"]))
        port_label.setObjectName("monoHint")
        connection.addRow(self.t["port"], port_label)
        pair = QPushButton(self.t["pair"])
        pair.clicked.connect(self.copy_pairing)
        connection.addRow(pair)
        manual_layout.addLayout(connection)
        layout.addWidget(manual_box)

        self.current_browser = BROWSERS[0]
        self.load_browser()
        self.browser_select.currentTextChanged.connect(self.switch_browser)
        self.refresh_mode_visibility()

    def toggle_website_control(self, enabled):
        try:
            self.settings.save({"browser_control_enabled": enabled})
            self.config["browser_control_enabled"] = enabled
            self.website_control.setText(self.t["website_control"].replace("ON/OFF", "ON" if enabled else "OFF"))
            self.applied.emit()
            self.message.setText(self.t["website_saved"])
            set_status_kind(self.message, "safe")
        except (ValueError, OSError) as error:
            self.website_control.blockSignals(True)
            self.website_control.setChecked(self.settings.snapshot()["browser_control_enabled"])
            self.website_control.blockSignals(False)
            QMessageBox.warning(self, "Pawzura", str(error))

    def refresh_connection(self):
        if self.isVisible():
            desired_web = self.t["website_control"].replace("ON/OFF", "ON" if self.website_control.isChecked() else "OFF")
            if self.website_control.text() != desired_web:
                self.website_control.setText(desired_web)
            connected = bool(self.connection_check(self.current_browser))
            desired_status = self.t["connected"] if connected else self.t["not_connected"]
            if self.connection_status.text() != desired_status:
                self.connection_status.setText(desired_status)
            set_status_kind(self.connection_status, "safe" if connected else "neutral")

    def open_setup(self):
        if self.setup_dialog:
            self.setup_dialog.hide()
            self.setup_dialog.deleteLater()
        self.setup_dialog = BrowserSetupDialog(self.current_browser, self.config["bridge_port"], self.config["language"], self.connection_check, self)
        self.setup_dialog.show()
        self.setup_dialog.raise_()

    def store_browser(self):
        rules = []
        for number, line in enumerate(self.sites.toPlainText().splitlines(), 1):
            if not line.strip():
                continue
            try:
                rules.append(site_rule(line))
            except SiteRuleError as error:
                raise ValueError(self.t["site_line"].format(line=number, message=self.t[error.code])) from error
        blocked_rules = []
        for number, line in enumerate(self.blocked_sites.toPlainText().splitlines(), 1):
            if not line.strip():
                continue
            try:
                blocked_rules.append(site_rule(line))
            except SiteRuleError as error:
                raise ValueError(self.t["site_line"].format(line=number, message=self.t[error.code])) from error
        self.config["browsers"][self.current_browser] = {"enabled": self.browser_on.isChecked(), "allowed_sites": sorted(set(rules)),
                                                        "blocked_sites": sorted(set(blocked_rules)),
                                                        "allow_settings_pages": self.allow_settings_pages.isChecked()}
        self.sites.setPlainText("\n".join(sorted(set(rules))))
        self.blocked_sites.setPlainText("\n".join(sorted(set(blocked_rules))))

    def add_site(self):
        try:
            additions = address_rules(self.site_entry.text(), self.include_subdomains.isChecked())
        except SiteRuleError as error:
            self.message.setText(self.t[error.code])
            return
        known = set()
        for line in self.sites.toPlainText().splitlines():
            if line.strip():
                try:
                    known.add(site_rule(line))
                except SiteRuleError:
                    pass  # Preserve an invalid unsaved draft for the user's correction.
        for rule in additions:
            if rule not in known:
                self.sites.appendPlainText(rule)
                known.add(rule)
        self.site_entry.clear()
        self.message.setText(self.t["site_added"])

    def load_browser(self):
        entry = self.config["browsers"][self.current_browser]
        self.browser_on.setChecked(entry["enabled"])
        self.allow_settings_pages.setChecked(entry.get("allow_settings_pages", True))
        self.settings_pages_addresses.setText(" · ".join(BROWSER_SETTINGS_PAGES[self.current_browser]))
        self.blocked_sites.setPlainText("\n".join(entry.get("blocked_sites", [])))
        self.sites.setPlainText("\n".join(entry["allowed_sites"]))
        self.site_entry.clear()
        self.include_subdomains.setChecked(False)
        self.refresh_sites_count()

    def switch_browser(self, name):
        try:
            self.store_browser()
        except ValueError as error:
            self.message.setText(str(error))
            self.browser_select.blockSignals(True)
            self.browser_select.setCurrentText(self.current_browser)
            self.browser_select.blockSignals(False)
            return
        self.current_browser = name
        self.load_browser()

    def copy_pairing(self):
        config = self.settings.snapshot()
        QApplication.clipboard().setText(config["bridge_token"])
        self.message.setText(self.t["pair_help"])

    def open_extension(self):
        from .browser_setup import prepare_extension
        folder = prepare_extension(self.current_browser)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def update_color_swatch(self, key):
        swatch = self.color_swatches.get(key)
        if swatch is None:
            return
        text = self.character_colors[key].text().strip()
        color = QColor(text) if re.fullmatch(r"#[0-9a-fA-F]{6}", text) else QColor(self.config["character"].get(key, "#888888"))
        swatch.set_color(color.name(), self.theme.currentData() if hasattr(self, "theme") else "dark")

    def build_character(self):
        layout = self.page("character")
        from .library_ui import TEXT as LIBRARY_TEXT
        lt = LIBRARY_TEXT.get(self.config["language"], LIBRARY_TEXT["en"])

        # Compact Top Studio Strip: Live Preview + Essential Actions (zero scroll needed)
        studio_card, studio_outer = make_card(object_name="previewFrame", margins=(14, 12, 14, 12), spacing=10)
        studio_row = QHBoxLayout()
        studio_row.setSpacing(14)
        self.character_preview = CharacterPreview(self.config["character"])
        self.character_preview.setFixedSize(148, 156)
        studio_row.addWidget(self.character_preview, 0, Qt.AlignmentFlag.AlignVCenter)

        actions_col = QVBoxLayout()
        actions_col.setSpacing(8)
        artwork_row = QHBoxLayout()
        artwork_row.setSpacing(8)
        self.art_button = QPushButton(self.t["creative_art"])
        self.art_button.setObjectName("accentOutline")
        self.art_button.clicked.connect(self.open_artwork)
        artwork_row.addWidget(self.art_button, 1)
        self.motion_button = QPushButton(self.t["motion"])
        self.motion_button.clicked.connect(self.open_motion)
        artwork_row.addWidget(self.motion_button)
        actions_col.addLayout(artwork_row)

        library_row = QHBoxLayout()
        library_row.setSpacing(8)
        self.save_character_button = QPushButton(lt["save"])
        self.save_character_button.clicked.connect(self.save_character_locally)
        self.library_button = QPushButton(lt["open"])
        self.library_button.clicked.connect(self.open_character_library)
        library_row.addWidget(self.save_character_button, 1)
        library_row.addWidget(self.library_button, 1)
        actions_col.addLayout(library_row)

        quick_grid = QGridLayout()
        quick_grid.setSpacing(6)
        self.random_button = QPushButton(self.t["random"])
        self.random_button.clicked.connect(lambda: self.apply_character(random_character()))
        previous = QPushButton(self.t["restore"])
        self.previous_button = previous
        previous.clicked.connect(self.restore_character)
        recover = QPushButton(self.t["recover"])
        recover.setToolTip(self.t["recover_help"])
        recover.clicked.connect(self.recovery_requested.emit)
        self.reset_button = QPushButton(self.t["reset_default"])
        self.reset_button.clicked.connect(lambda: self.apply_character(default_character()))
        quick_grid.addWidget(self.random_button, 0, 0)
        quick_grid.addWidget(previous, 0, 1)
        quick_grid.addWidget(recover, 1, 0)
        quick_grid.addWidget(self.reset_button, 1, 1)
        actions_col.addLayout(quick_grid)
        studio_row.addLayout(actions_col, 1)
        studio_outer.addLayout(studio_row)
        layout.addWidget(studio_card)

        # Clean 2-Mode Sub-Tabs: Direct Traits (instant) | Local Qwen AI
        self.char_mode_tabs = QTabWidget()

        # Sub-tab 1: Direct Traits & Color Swatches
        traits_page = QWidget()
        traits_layout = QVBoxLayout(traits_page)
        traits_layout.setContentsMargins(14, 12, 14, 12)
        traits_layout.setSpacing(10)
        self.art_trait_note = QLabel(self.t["art_traits"])
        self.art_trait_note.setObjectName("status")
        self.art_trait_note.setWordWrap(True)
        set_status_kind(self.art_trait_note, "warn")
        traits_layout.addWidget(self.art_trait_note)

        self.custom_panel = QWidget()
        custom = QGridLayout(self.custom_panel)
        custom.setContentsMargins(0, 0, 0, 0)
        custom.setSpacing(8)
        labels = CHARACTER_LABELS[self.config["language"] if self.config["language"] == "ko" else "en"]
        self.character_colors, self.character_choices, self.color_swatches = {}, {}, {}
        for row_number, key in enumerate(COLORS):
            swatch = make_color_swatch(self.config["character"].get(key, "#888888"), self.config.get("theme", "dark"))
            self.color_swatches[key] = swatch
            field = QLineEdit()
            field.setObjectName("monoField")
            field.setPlaceholderText("#RRGGBB · " + self.t["auto"])
            field.textChanged.connect(lambda _text, k=key: self.update_color_swatch(k))
            self.character_colors[key] = field
            choose = QPushButton(self.t["choose_color"])
            choose.clicked.connect(lambda _, key=key: self.choose_character_color(key))
            color_box = QHBoxLayout()
            color_box.setSpacing(6)
            color_box.addWidget(swatch)
            color_box.addWidget(field, 1)
            color_box.addWidget(choose)
            custom.addWidget(QLabel(labels[key]), row_number, 0)
            custom.addLayout(color_box, row_number, 1, 1, 3)
            self.update_color_swatch(key)
        for number, (key, values) in enumerate(FEATURES.items()):
            field = QComboBox()
            field.addItem(self.t["auto"], None)
            for value in values:
                field.addItem(labels[value], value)
            self.character_choices[key] = field
            row_number, column = len(COLORS) + number // 2, (number % 2) * 2
            custom.addWidget(QLabel(labels[key]), row_number, column)
            custom.addWidget(field, row_number, column + 1)
        traits_layout.addWidget(self.custom_panel)
        apply_row = QHBoxLayout()
        self.custom_button = QPushButton(self.t["apply_custom"])
        self.custom_button.setObjectName("accentOutline")
        self.custom_button.setToolTip(self.t["custom_help"])
        self.custom_button.clicked.connect(self.apply_custom_options)
        apply_row.addWidget(self.custom_button)
        apply_row.addStretch()
        traits_layout.addLayout(apply_row)
        traits_layout.addStretch()
        self.char_mode_tabs.addTab(traits_page, self.t["tab_traits"])

        # Sub-tab 2: Local Qwen AI Description (Ollama CLI tucked in collapsible disclosure)
        ai_page = QWidget()
        ai_layout = QVBoxLayout(ai_page)
        ai_layout.setContentsMargins(14, 12, 14, 12)
        ai_layout.setSpacing(10)
        ai_head = QHBoxLayout()
        desc_title = make_section_title(self.t["description"])
        desc_title.setWordWrap(False)
        ai_head.addWidget(desc_title)
        ai_head.addStretch()
        self.description_count = QLabel(f"0 / {MAX_PROMPT}")
        self.description_count.setObjectName("monoHint")
        ai_head.addWidget(self.description_count)
        ai_layout.addLayout(ai_head)

        self.character_description = QPlainTextEdit()
        self.character_description.setPlaceholderText(self.t["description_example"])
        self.character_description.setFixedHeight(96)
        self.character_description.textChanged.connect(lambda: self.description_count.setText(
            f"{len(self.character_description.toPlainText())} / {MAX_PROMPT}"))
        ai_layout.addWidget(self.character_description)

        prompt_actions = QHBoxLayout()
        prompt_actions.setSpacing(8)
        example = QPushButton(self.t["example"])
        example.clicked.connect(lambda: self.character_description.setPlainText(self.t["description_example"]))
        clear = QPushButton(self.t["clear_description"])
        clear.clicked.connect(self.character_description.clear)
        self.generate_button = QPushButton(self.t["generate"])
        self.generate_button.setObjectName("primary")
        self.generate_button.clicked.connect(self.generate)
        prompt_actions.addWidget(example)
        prompt_actions.addWidget(clear)
        prompt_actions.addStretch()
        prompt_actions.addWidget(self.generate_button)
        ai_layout.addLayout(prompt_actions)

        model_box, model_layout = make_collapsible(self.t["details_model"], expanded=False)
        model_row = QHBoxLayout()
        model_row.setSpacing(8)
        model_row.addWidget(QLabel(self.t["designer_model"]))
        self.character_model = QComboBox()
        self.character_model.addItem(self.t["model_detail"], DETAIL_MODEL)
        self.character_model.addItem(self.t["model_fast"], MODEL)
        selected = self.config.get("designer_model", DETAIL_MODEL)
        for model in models_for_vram(self.config["vram_tier"], self.config["advanced_models"])[2:]:
            self.character_model.addItem(GPU_MODELS[model][1], model)
        self.character_model.setCurrentIndex(max(0, self.character_model.findData(selected)))
        model_row.addWidget(self.character_model, 1)
        setup = QPushButton(self.t["model_setup"])
        setup.clicked.connect(self.show_model_setup)
        model_row.addWidget(setup)
        model_layout.addLayout(model_row)

        command_row = QHBoxLayout()
        command_row.setSpacing(8)
        self.model_command = QLineEdit()
        self.model_command.setObjectName("monoField")
        self.model_command.setReadOnly(True)
        command_row.addWidget(self.model_command, 1)
        self.copy_model_button = QPushButton(self.t["copy_model_command"])
        self.copy_model_button.clicked.connect(self.copy_model_command)
        command_row.addWidget(self.copy_model_button)
        model_layout.addLayout(command_row)

        self.model_memory = make_helper_label("")
        model_layout.addWidget(self.model_memory)
        model_layout.addWidget(make_helper_label(self.t["description_help"]))
        model_layout.addWidget(make_helper_label(self.t["model_help"]))
        self.character_model.currentIndexChanged.connect(self.refresh_model_help)
        self.refresh_model_help()
        ai_layout.addWidget(model_box)
        ai_layout.addStretch()
        self.char_mode_tabs.addTab(ai_page, self.t["tab_ai"])

        layout.addWidget(self.char_mode_tabs, 1)
        self.refresh_art_traits()

    def save_character_locally(self):
        if self.worker is not None:
            return
        from .library_ui import save_named
        message = save_named(self.config["character"], self.config["language"], self, self.library_root)
        if message:
            self.message.setText(message)

    def library_references(self):
        saved = self.settings.snapshot()
        return {"active": [self.config["character"], saved["character"]],
                "history": [*self.config["character_history"], *saved["character_history"]],
                "busy": self.worker is not None}

    def open_character_library(self):
        if self.worker is not None:
            return
        from .library_ui import LibraryDialog
        dialog = LibraryDialog(self.config["language"], self.theme.currentData(), self, self.library_root, current_spec=self.config["character"], reference_provider=self.library_references)
        dialog.preview.facing = -1 if self.walk_direction.currentData() == "left" else 1
        dialog.chosen.connect(self.apply_character)
        dialog.exec()
        dialog.preview.timer.stop()
        dialog.deleteLater()

    def open_artwork(self):
        if self.worker is not None:
            return
        from .art_ui import ArtworkDialog
        dialog = ArtworkDialog(self.config["language"], self.vram_tier.currentData() or 8, self,
                               initial_spec=self.config["character"])
        dialog.preview.theme = self.theme.currentData()
        dialog.chosen.connect(self.apply_character)
        dialog.exec()
        dialog.preview.timer.stop()
        dialog.deleteLater()

    def refresh_art_traits(self):
        artwork = self.config["character"].get("kind") == "artwork"
        self.motion_button.setEnabled(artwork and not self.config["character"].get("animation_id"))
        self.custom_panel.setEnabled(not artwork)
        self.custom_button.setEnabled(not artwork)
        self.art_trait_note.setVisible(artwork)

    def open_motion(self):
        if self.worker is not None or self.config["character"].get("kind") != "artwork" or self.config["character"].get("animation_id"):
            return
        from .artwork import load_artwork
        if load_artwork(self.config["character"]["art_id"]).isNull():
            self.message.setText(self.t["art_missing"])
            return
        from .motion_ui import MotionDialog
        dialog = MotionDialog(self.config["character"], self.config["language"], self.theme.currentData(), self)
        dialog.chosen.connect(self.apply_character)
        dialog.exec()
        dialog.preview.timer.stop()
        dialog.deleteLater()

    def refresh_model_help(self):
        model = self.character_model.currentData()
        self.model_command.setText("ollama pull " + model)
        size = next(size for _, name, size in model_setup_rows() if name == model)
        self.model_memory.setText(self.t["model_download"].format(size=size))

    def copy_model_command(self):
        QApplication.clipboard().setText(self.model_command.text())
        self.message.setText(self.t["model_command_copied"])

    def show_model_setup(self):
        dialog = ModelSetupDialog(self.character_model.currentData(), self.config["language"], self)
        dialog.exec()
        dialog.deleteLater()

    def build_advanced(self):
        layout = self.page("advanced")
        page_title = QLabel(self.t["advanced"])
        page_title.setObjectName("pageTitle")
        layout.addWidget(page_title)

        art_card, art_layout = make_card()
        art_head = QHBoxLayout()
        art_head.addWidget(make_section_title(self.t["sec_adv_art"]))
        art_head.addStretch()
        artwork = QPushButton(self.t["creative_art"])
        artwork.setObjectName("accentOutline")
        artwork.clicked.connect(self.open_artwork)
        art_head.addWidget(artwork)
        art_layout.addLayout(art_head)
        layout.addWidget(art_card)

        vram_card, vram_layout = make_card()
        vram_head = QHBoxLayout()
        vram_head.addWidget(make_section_title(self.t["sec_adv_vram"]))
        vram_head.addStretch()
        setup = QPushButton(self.t["model_setup"])
        setup.clicked.connect(self.show_model_setup)
        vram_head.addWidget(setup)
        vram_layout.addLayout(vram_head)
        self.advanced_models = QCheckBox(self.t["advanced_models"])
        self.advanced_models.setChecked(self.config["advanced_models"])
        vram_layout.addWidget(self.advanced_models)
        form = QFormLayout()
        form.setSpacing(8)
        self.vram_tier = QComboBox()
        for value in (0, 2, 4, 6, 8):
            self.vram_tier.addItem(self.t["vram_unknown"] if value == 0 else f"{value} GB", value)
        self.vram_tier.setCurrentIndex(self.vram_tier.findData(self.config["vram_tier"]))
        form.addRow(self.t["vram_tier"], self.vram_tier)
        vram_layout.addLayout(form)
        layout.addWidget(vram_card)

        details_box, details_layout = make_collapsible(self.t["details_advanced"], expanded=False)
        for tier, model in ((2, DETAIL_MODEL), *((info[0], model) for model, info in GPU_MODELS.items())):
            name = "Qwen2.5 1.5B · Q4_K_M" if model == DETAIL_MODEL else GPU_MODELS[model][1]
            row_lbl = QLabel(f"{tier} GB  →  {name}")
            row_lbl.setObjectName("monoHint")
            details_layout.addWidget(row_lbl)
        details_layout.addWidget(make_helper_label(self.t["advanced_help"]))
        details_layout.addWidget(make_helper_label(self.t["advanced_scope"]))
        layout.addWidget(details_box)
        layout.addStretch()
        self.advanced_models.toggled.connect(self.refresh_model_choices)
        self.vram_tier.currentIndexChanged.connect(self.refresh_model_choices)
        self.vram_tier.setEnabled(self.advanced_models.isChecked())

    def refresh_model_choices(self):
        advanced = self.advanced_models.isChecked()
        self.vram_tier.setEnabled(advanced)
        selected = self.character_model.currentData()
        self.character_model.blockSignals(True)
        self.character_model.clear()
        for model in models_for_vram(self.vram_tier.currentData(), advanced):
            label = self.t["model_detail"] if model == DETAIL_MODEL else self.t["model_fast"] if model == MODEL else GPU_MODELS[model][1]
            self.character_model.addItem(label, model)
        self.character_model.setCurrentIndex(max(0, self.character_model.findData(selected)))
        self.character_model.blockSignals(False)
        self.refresh_model_help()

    def choose_character_color(self, key):
        field = self.character_colors[key]
        initial = QColor(field.text().strip() or self.config["character"].get(key, "#34304a"))
        color = QColorDialog.getColor(initial, self, self.t["choose_color"])
        if color.isValid():
            field.setText(color.name())

    def selected_character_options(self):
        options = {key: field.text().strip() for key, field in self.character_colors.items() if field.text().strip()}
        options.update({key: field.currentData() for key, field in self.character_choices.items() if field.currentData() is not None})
        return custom_options(options)

    def apply_custom_options(self):
        if self.config["character"].get("kind") == "artwork":
            self.message.setText(self.t["art_traits"])
            return
        try:
            options = self.selected_character_options()
            if options:
                self.apply_character({**self.config["character"], **options, "source": "custom"})
        except ValueError:
            self.message.setText(self.t["custom_error"])

    def apply_character(self, spec):
        spec = safe_character(spec)
        old = self.config["character"]
        self.config["character_history"] = (self.config["character_history"] + [old])[-20:]
        self.config["character"] = spec
        self.character_preview.spec = spec
        self.character_preview.update()
        self.refresh_art_traits()
        for key in getattr(self, "color_swatches", ()):
            self.update_color_swatch(key)
        from .character_library import try_save
        from .library_ui import TEXT as LIBRARY_TEXT
        saved = try_save(spec, self.library_root)
        self.message.setText(self.t["generated"] + "\n" + LIBRARY_TEXT[self.config["language"]]["auto_saved" if saved else "auto_failed"])
        set_status_kind(self.message, "safe" if saved else "warn")

    def restore_character(self):
        if self.config["character_history"]:
            spec = self.config["character_history"].pop()
            self.config["character"] = spec
            self.character_preview.spec = spec
            self.character_preview.update()
            self.refresh_art_traits()
            for key in getattr(self, "color_swatches", ()):
                self.update_color_swatch(key)

    def generate(self):
        if self.worker and self.worker.isRunning():
            return
        description = self.character_description.toPlainText()
        try:
            if len(description) > MAX_PROMPT:
                raise ValueError("Description too long")
            options = self.selected_character_options()
        except ValueError:
            self.message.setText(self.t["custom_error"])
            return
        self.generation_controls = (self.generate_button, self.reset_button, self.language, self.random_button,
                                    self.previous_button, self.custom_button, self.custom_panel, self.character_model,
                                    self.save_character_button, self.library_button,
                                    self.advanced_models, self.vram_tier)
        for control in self.generation_controls:
            control.setEnabled(False)
        self.message.setText(self.t["generating"])
        self.worker = GenerationWorker(description, options, self.character_model.currentData(), self)
        self.worker.succeeded.connect(self.apply_character)
        self.worker.failed.connect(self.generation_failed)
        self.worker.finished.connect(self.finish_generation_controls)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.finished.connect(lambda: setattr(self, "worker", None))
        self.worker.start()

    def generation_failed(self, error):
        if error == "model_missing":
            model = self.worker.model if self.worker is not None else self.character_model.currentData()
            message = self.t["model_missing_detail"].format(model=model, command="ollama pull " + model)
        else:
            message = "Ollama: " + self.t.get(error, error)
        self.message.setText(message)

    def finish_generation_controls(self):
        for control in self.generation_controls:
            control.setEnabled(True)
        self.vram_tier.setEnabled(self.advanced_models.isChecked())
        self.refresh_art_traits()

    def build_about(self):
        layout = self.page("about")
        page_title = QLabel(self.t["about"])
        page_title.setObjectName("pageTitle")
        layout.addWidget(page_title)
        language = "ko" if self.config["language"] == "ko" else "en"
        credits_card, credits_layout = make_card()
        credits_layout.addWidget(make_section_title(self.t["sec_about_credits"]))
        credits_layout.addWidget(make_helper_label(self.t["credit"]))
        repo_label = QLabel("https://github.com/hobby-programmer-5000/pawzura")
        repo_label.setObjectName("monoHint")
        repo_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        credits_layout.addWidget(repo_label)
        layout.addWidget(credits_card)

        lic_card, lic_layout = make_card()
        lic_layout.addWidget(make_section_title(self.t["sec_about_licenses"]))
        lic_layout.addWidget(make_helper_label(f"Qwen2.5 / Qwen3 / Qwen3-VL · Apache-2.0\nSD 1.5 / SDXL · OpenRAIL (optional)\nhttps://huggingface.co/Qwen\n\nREADME.md · doc/{language}/MODELS.md\nTHIRD-PARTY-NOTICES.md · CONTRIBUTORS.md"))
        notices = QPushButton("라이선스 문서 열기" if language == "ko" else "Open license notices")
        notices.setObjectName("accentOutline")
        from .resources import resource_path
        notices.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(resource_path("licenses")))))
        lic_layout.addWidget(notices, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(lic_card)
        layout.addStretch()

    def save(self):
        from .character_library import root as library_root, storage_lock
        from contextlib import nullcontext
        context = storage_lock() if self.library_root.resolve() == library_root().resolve() else nullcontext()
        try:
            with context:
                self._save_settings()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Pawzura", str(error))

    def _save_settings(self):
        try:
            self.store_profile()
            position = None
            if self.pin.isChecked():
                position = self.position_provider() if self.position_provider else self.settings.snapshot()["pet_position"]
            updates = {"guard_enabled": self.guard.isChecked(), "preview_only": self.preview.isChecked(),
                       "application_control_enabled": self.application_control.isChecked(),
                       "guard_mode": self.guard_mode.currentData(),
                       "pet_pinned": self.pin.isChecked(),
                       "walk_behind_windows": self.walk_behind_windows.isChecked(),
                       "pet_position": position,
                       "browser_control_enabled": self.website_control.isChecked(),
                       "pet_visible": self.visible.isChecked(), "start_at_login": self.startup.isChecked(),
                       "language": self.language.currentData(),
                       "allowed_apps": self.config["allowed_apps"], "blocked_apps": self.config["blocked_apps"],
                       "theme": self.theme.currentData(), "walk_direction": self.walk_direction.currentData(),
                       "advanced_models": self.advanced_models.isChecked(), "vram_tier": self.vram_tier.currentData(),
                       "designer_model": self.character_model.currentData(),
                       "profiles": self.config["profiles"], "active_profile": self.config["active_profile"],
                       "startup_apps": self.config["startup_apps"], "browsers": self.config["browsers"],
                       "character": self.config["character"], "character_history": self.config["character_history"]}
            from .character_library import root as library_root
            if (self.library_root.resolve() == library_root().resolve()
                    and updates["character"].get("kind") == "artwork"
                    and updates["character"] != self.settings.snapshot()["character"]):
                from .character_library import validate_assets
                validate_assets(updates["character"])
            old_startup = self.settings.snapshot()["start_at_login"]
            if updates["start_at_login"] != old_startup:
                windows.set_startup(updates["start_at_login"])
            try:
                self.settings.save(updates)
            except OSError:
                windows.set_startup(old_startup)
                raise
            self.applied.emit()
            self.refresh_guard_pill()
            self.message.setText(self.t["saved"])
            set_status_kind(self.message, "safe")
            if updates["language"] != self.config["language"]:
                self.language_changed.emit()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Pawzura", str(error))

    def closeEvent(self, event):
        self.hide()
        event.ignore()
