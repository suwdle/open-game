# Open Game

Pygame(pygame-ce)과 asyncio를 사용하여 만든 간단한 벽돌깨기 게임입니다. 이 프로젝트는 데스크톱 환경과 웹 브라우저 환경 모두에서 실행할 수 있도록 설계되었습니다.

## 요구 사항

*   Python 3.13 이상
*   `uv` 패키지 관리자

## 설치

프로젝트에 필요한 종속성을 설치합니다.

```bash
uv pip sync
```

## 실행

### 1. 데스크톱에서 실행

로컬 컴퓨터에서 게임을 실행하려면 다음 명령어를 입력하세요.

```bash
uv run main.py
```

### 2. 웹 브라우저에서 실행

`pygbag`을 사용하여 웹 어셈블리(WebAssembly)로 빌드하고 브라우저에서 실행할 수 있습니다.

```bash
uv run pygbag main.py
```

위 명령어를 실행한 후, 웹 브라우저에서 `http://localhost:8000` 주소로 접속하여 게임을 플레이할 수 있습니다.
