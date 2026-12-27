# blender-cm2-plugin

[English](README.md) · [한국어](README.ko.md) · [日本語](README.ja.md)

블렌더 모드(오브젝트/에딧/스컬프트)에 맞춰 Work Louder **Creator Micro 2(CM-2)**의 레이어를 자동으로 바꾸는 블렌더 애드온

**Work Louder와는 무관합니다.**

## 요구사항

- 블렌더 **5.0+**
- Work Louder **Input** 앱 **1.2.0+**
- CM-2 연결 (USB 또는 BLE)

## 설치

1. [Releases](https://github.com/ryu-xh/blender-cm2-plugin/releases)에서 zip 다운로드
2. 블렌더 → Preferences → Add-ons → **Install from Disk…** → zip 선택 → 활성화

## 사용

1. Input 앱 실행
2. 애드온 설정에서 **Input 연결**
3. Input 앱에서 **승인(허용)** 클릭 (최초 1회)
4. **자동 전환** 활성화

## 구조

**메인 스레드와 워커 스레드로 분리**하고, 둘 사이는 큐로만 통신한다.

```mermaid
flowchart TB
    subgraph main["블렌더 — 메인 스레드 (bpy 사용)"]
        init["__init__ · register"]
        prefs["prefs · 설정 UI/버튼"]
        monitor["monitor · bpy 타이머<br/>모드 감시 → 레이어 결정<br/>포커스 복귀 시 되돌리기"]
        focus["focus · OS 포커스 감지 (ctypes)"]
        profiles["profiles · 레이어 이름 읽기"]
        i18n["i18n · ko/ja 번역"]
    end

    subgraph wthread["워커 스레드 (bpy 금지)"]
        worker["worker · 싱글턴<br/>연결/인증/기기찾기/전환 상태머신"]
        storage["storage · 토큰 저장"]
        rpc["rpc · InputRPC (JSON-RPC)"]
        transport["transport · MiniWS 웹소켓 (의존성 없음)"]
    end

    keymap[("Input keymap.json<br/>(디스크)")]
    authfile[("auth.json<br/>(토큰)")]
    inputapp["Input 앱"]
    cm2["CM-2 기기"]

    init --> prefs
    prefs -->|설정값/버튼| monitor
    prefs -.번역.-> i18n
    monitor --> focus
    monitor --> profiles
    profiles -.읽기.-> keymap
    monitor -->|"모듈 함수 + 큐 (cmd_q / result_q)"| worker
    worker --> storage
    storage -.-> authfile
    worker --> rpc --> transport
    transport -->|"ws://127.0.0.1:19147"| inputapp
    inputapp -->|BLE/USB| cm2
```

- **monitor** — 모드 감시 → 레이어 결정. `focus`로 창 복귀 감지해 되돌리고, 이름은 `profiles`가 `keymap.json`에서 읽음.
- **worker** — 데몬 스레드. Input과의 연결·인증·전환만, 결과만 큐로 돌려줌. bpy 안 씀.

라이선스: GPL-3.0-or-later ([LICENSE](LICENSE)).
