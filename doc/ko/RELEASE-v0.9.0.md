[English](../en/RELEASE-v0.9.0.md) | [한국어](../ko/RELEASE-v0.9.0.md)

# 0.9.0

**작업 방해 없는 프로그램 뒤편 걷기(커서 통과), 수명 주기 안정화 및 감시 핫패스 최적화.**

## 주요 변경 사항

1. **걸을 때 프로그램 뒤로 이동 및 커서 통과 (기본값 ON)**
   - 64비트 안전 Win32 창 레이어 헬퍼(`pawzura.windows.set_pet_window_layer`)를 추가했습니다. Qt의 `setWindowFlag()`처럼 창을 숨기고 재생성(깜박임 유발)하는 대신, 기존 `HWND`에 `SetWindowLongPtrW(GWL_EXSTYLE)`(`WS_EX_TRANSPARENT | WS_EX_NOACTIVATE`)와 `SetWindowPos(HWND_BOTTOM / HWND_TOPMOST / HWND_NOTOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED)`를 직접 적용합니다.
   - 작업표시줄 위를 걷는 동안(고정 해제·비깨물기 상태) 캐릭터가 열려 있는 모든 프로그램 창 뒤편(`HWND_BOTTOM`)으로 움직이고 마우스 커서·클릭이 그대로 통과(`WS_EX_TRANSPARENT`)하므로 작업을 방해하지 않습니다.
   - 집중 지킴이 또는 미리보기 깨물기 동작 중에만 일시적으로 최상단(`HWND_TOPMOST`, 비활성화)으로 올라와 포커스를 뺏지 않고 애니메이션을 보여준 뒤, 완료·취소·화면 변경·`UngrabMouse` 시 즉시 프로그램 뒤편으로 복귀합니다.
   - `walk_behind_windows` 설정(기본값 `True`, 기존 설정 자동 마이그레이션 및 불리언 검증)을 **일반** 탭 체크박스와 시스템 트레이 원클릭 토글(**프로그램 뒤로 걷기 끄기/켜기**)로 제공합니다. 고정 상태이거나 옵션을 끄면 기존처럼 클릭 반응·드래그 고정·더블 클릭·우클릭을 그대로 사용할 수 있습니다.

2. **수명 주기 및 정확성 강화**
   - `Companion.shutdown()`이 `Pet.dispose()`를 호출해 종료 시 오버레이 타이머, 균열·탭 표식 창, 화면 변경 시그널을 깔끔하게 정리합니다.
   - `Pet.tick()`은 숨김 유휴 상태(`action is None and not isVisible()`)에서 즉시 반환하고, 좌표 변화가 없을 때 불필요한 `move()` 호출을 생략합니다.
   - `Pet.cancel_bite(recover=False)`가 걷기 방향(`walk_direction`)을 복원하고, `Pet.reset_pointer()`가 포인터 제스처 종료 시 네이티브 창 레이어를 재동기화하며, `"behind"` 상태에서 `enterEvent()`의 잔여 호버를 차단합니다.
   - `Bridge._policy_snapshot()`이 누락되거나 비문자열인 브라우저 이름을 상태 변경 전에 `ValueError("Unknown browser")`로 즉시 거부합니다.

3. **감시 핫패스 최적화 (Interleaved A/B · SHA-256 정확 일치 검증)**
   - `pawzura/policy.py`의 앱 이름 정규화·별칭 확장 집합 캐싱 (`allowed_app` 배치: E2E **7.32×** 단축, CI95 `[6.65×, 9.25×]`).
   - `pawzura/policy.py`의 URL 규칙 `(scheme, host, port)` 컴파일·인덱싱 및 지연 경로/쿼리 평가·URL 파싱 캐싱 (`allowed_url` 배치: E2E **6.75×** 단축, CI95 `[6.09×, 11.05×]`).
   - `pawzura/bridge.py`의 폴링당 `copy.deepcopy`·`json.dumps`·선형 티켓 스캔을 경량 구조적 정책 키와 $O(1)$ 티켓 맵으로 대체 (`bridge.evaluate` 배치: E2E **6.61×** 단축, CI95 `[5.35×, 7.82×]`).
   - 숨김 유휴 `Pet.tick()` E2E **2.74×**(단일 프로세스 **4.68×**) 단축, 걷기 `Pet.tick()` 비회귀(E2E **1.09×**, CI95 `[0.99×, 1.25×]`), `draw_character` 전 변형 비트-정확 SHA-256 일치.

4. **검증 결과**
   - Python 테스트: **251/251 통과**(실제 Windows 11 Win32 Z-order, `WindowFromPoint` 클릭 통과, `Crack` 오버레이 포함 자연 깨물기 완료 및 `GetForegroundWindow` 포커스 보존 E2E 포함).
   - 브라우저 확장 테스트: **19/19 통과** (`node --test`).
   - 정적/AST 보안 게이트, 리소스 누수 스캔(0건), `--smoke-check`, `scripts/check_docs.py` 모두 통과.

Windows 단일 EXE를 내려받거나 ZIP 전체를 압축 해제해 사용하세요. 업데이트 전에 실행 중인 Pawzura를 종료하세요. [다운로드 및 실행 안내](SINGLE-EXE.md).
