[English](../en/RELEASE-v0.9.1.md) | [한국어](../ko/RELEASE-v0.9.1.md)

# 0.9.1

**보안 수정: 보조 프로그램을 전체 경로로만 실행합니다.** 0.9.0 이후 기능 변경은 없습니다.

## 변경 사항

1. **PowerShell·Ollama·브라우저를 이름만으로 찾지 않음**
   - Windows는 프로그램을 이름만으로 실행하면 `System32`보다 현재 폴더와 EXE가 있는 폴더를 먼저 찾습니다. 그래서 그 폴더에 `powershell.exe`나 `ollama.exe`라는 파일이 있으면 진짜 대신 그 파일이 실행될 수 있었습니다.
   - PowerShell은 `%SystemRoot%\System32\WindowsPowerShell\v1.0`에서만 실행합니다. Pawzura는 시작 프로그램 목록을 읽을 때(첫 실행, 설정 창)와 선택 기능인 그림 런타임 설치 때 PowerShell을 씁니다. 첫 번째는 사용자가 아무것도 누르지 않아도 실행되므로, 내려받은 EXE 옆에 `powershell.exe`가 있으면 첫 실행에 그 파일이 실행될 수 있었습니다.
   - Ollama 명령줄 대체 경로는 사용자별 설치 폴더(`%LOCALAPPDATA%\Programs\Ollama`)에서만 실행합니다. 로컬 HTTP API를 먼저 시도하는 것은 그대로입니다.
   - 브라우저 찾기에서 `PATH` 검색을 뺐습니다. 다른 곳에 설치한 브라우저는 **브라우저 실행 파일 선택…**으로 고를 수 있습니다.

2. **소스 설치**
   - `setup.ps1`이 Windows PowerShell 5.1에서 Qt를 정상으로 불러오고도 "Qt failed to load"라고 알렸습니다. 마지막 확인 줄의 따옴표가 빠졌기 때문입니다. 이제 통과합니다.

3. **저장소**
   - GitHub Actions 워크플로 두 개에 `contents: read` 권한을 명시했습니다.

## 업그레이드할 때

- Ollama를 `%LOCALAPPDATA%\Programs\Ollama`가 아닌 곳에 설치했고 로컬 API가 꺼져 있으면, 모델 내려받기가 `PATH`의 `ollama.exe`를 부르지 않고 오류로 멈춥니다. Ollama를 켠 뒤 다시 시도하세요.
- 전에 `PATH`로만 찾아지던 브라우저는 브라우저 설정 창에서 실행 파일을 골라 주세요. 고른 경로는 저장되지 않으므로 그 창을 열 때마다 다시 골라야 합니다.

## 검증

- Python 테스트 256/256 통과. 현재 폴더와 `PATH`에 가짜 실행 파일을 두는 새 테스트 5개가 들어 있습니다. 브라우저 확장 테스트 19/19 통과(`node --test`).
- `--smoke-check`가 소스 실행, 폴더 빌드, 단일 EXE에서 통과했고 `scripts/check_docs.py`도 통과했습니다.

Windows 단일 EXE를 내려받거나 ZIP 전체를 풀어 사용하세요. 업데이트 전에 실행 중인 Pawzura를 종료하세요. [내려받기와 설정](SINGLE-EXE.md).
