# feature-map — 유즈케이스 기능맵 스킬 (Claude Code)

Spring Boot(Kotlin) API 서버 코드를 읽어 **"요청·이벤트·cron이 들어오면 → 어떤 검증·조건으로 갈려 → 어떤 부수효과를 거쳐 → 어느 응답·ErrorCode로 끝나는가"**를
유즈케이스별 트리로 뽑고, **도메인마다** 옵시디언 캔버스 한 장에 유즈케이스별 mermaid 카드로 그립니다.

```
.ua/feature-map/*.json  ──render.py──▶  <캔버스 폴더>/<도메인>.canvas  (옵시디언)
        ▲
   Claude 에이전트가 코드 읽고 작성 (prompts/analyze.md)
```

기본 대상은 `~/repository/upsight-b2c-api`(패키지 `pro.b2c.back`)입니다.

## 설치

1. 이 폴더를 통째로 `~/.claude/skills/feature-map/` 에 둡니다. (프로젝트에만 쓰려면 `<레포>/.claude/skills/feature-map/`)
2. 카드 크기를 정확히 재려면 mermaid CLI가 필요합니다. 스킬 폴더에서:
   ```bash
   cd ~/.claude/skills/feature-map
   PUPPETEER_SKIP_DOWNLOAD=1 npm i --no-save @mermaid-js/mermaid-cli@11.4.2
   ```
   `puppeteer.json`의 `executablePath`가 로컬 Chrome 경로입니다. macOS 기본값이 적혀 있고,
   Windows는 `C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe`, Linux는 `/usr/bin/google-chrome` 식으로 바꿉니다.
   mmdc 없이도 동작하지만 카드 크기를 어림해서 스크롤이 생길 수 있습니다.
3. 레포 `.gitignore`에 `.ua/`를 넣습니다(트리 JSON은 생성물이라 커밋하지 않는 쪽을 권장. 팀이 같이 보려면 커밋해도 됩니다).

요구사항: Claude Code, Python 3.9+, Node 18+(mmdc 쓸 때), Google Chrome, Obsidian.

## 사용

```
/feature-map                          # 처음: 인벤토리 확인 → 분석 → 검사 → 그리기
/feature-map 다음 스프린트             # baseCommit..targetRef 사이 바뀐 유즈케이스만 다시 그림
/feature-map signup save-document     # 특정 유즈케이스만 다시 분석
```

스크립트만 따로 쓸 때:

```bash
python3 check.py <레포>                          # 형식·근거·ErrorCode 빠짐 검사
python3 affected.py <레포> [--to HEAD]           # 바뀐 파일 → 다시 그릴 유즈케이스
python3 render.py <레포>/.ua/feature-map --out "<볼트>/기능맵/<서비스>"   # 도메인마다 <도메인>.canvas
```

## 무엇을 트리로 그리나

| 계기 | 찾는 곳 | area |
|---|---|---|
| HTTP 요청 | `domain/{도메인}/usecase/*UseCase.kt`의 `execute` + 컨트롤러 매핑 | `member` · `public` · `backdoor` |
| 이벤트 수신 | `@EventListener` · `@TransactionalEventListener` | `system` |
| 스케줄 | `scheduler/*Scheduler.kt`의 `@Scheduled` (호출하는 `domain/*/batch` 흐름 포함) | `system` |

노드 종류는 `start`(계기) · `cond`(검증·분기) · `step`(저장·상태 변경) · `ext`(외부 호출) · `event`(이벤트 발행) · `fail`(ErrorCode) · `success`(응답) · `end`(응답 없이 끝)입니다.
모든 요청에 공통인 401 인증 · 400 요청 검증 · 500은 트리마다 그리지 않고 범례에 한 번만 둡니다.

## 파일

| 파일 | 역할 |
|---|---|
| `SKILL.md` | Claude가 따르는 절차. 규칙·저장 위치·meta.json 키 설명 |
| `prompts/analyze.md` | 유즈케이스별 분석 에이전트 지시문(처음) |
| `prompts/analyze-renderer.md` | 내보내기 렌더러(서식 × 포맷) 트리를 그릴 때 analyze.md 뒤에 붙이는 지시문 |
| `prompts/update.md` | "다음 스프린트" 때 analyze.md 뒤에 붙이는 지시문 |
| `check.py` | 트리 JSON 검사. 어느 트리에도 안 나온 ErrorCode를 알려줌 |
| `affected.py` | 기준 커밋 이후 바뀐 파일로 다시 분석할 유즈케이스를 고름 |
| `render.py` | JSON → 도메인(구역)마다 옵시디언 캔버스 한 장 |
| `puppeteer.json` | mmdc가 쓸 Chrome 경로 |
| `mermaid.json` | 카드 크기를 잴 때 쓰는 mermaid 글꼴 설정. 옵시디언 본문 글꼴과 맞춘다 |
| `examples/meta.json` | 메타 파일 예시 |
| `examples/signup.json` | 유즈케이스 트리 예시(회원가입) |
| `examples/signup.mmd` · `.png` | 위 JSON이 그려지는 모습(mermaid 코드 · 렌더 이미지). 설치 없이 결과물 모양을 볼 때 |

## 다른 레포에 맞추기

`meta.json`에서 바꿀 것 네 가지입니다.

- `idFiles` · `outcomeClasses`: 실패 결과 enum 파일과 그 클래스 이름(기본 `ErrorCode`). 없으면 `idFiles: []`로 두면 빠짐 검사만 건너뜁니다.
- `skipIds`: 필터·핸들러가 던지는 공통 코드. 빠짐 검사에서 빼고, 트리에 그리면 경고합니다.
- `sourcePattern`: 새 유즈케이스 후보로 볼 경로 정규식. 기본값은 `usecase/*UseCase` · `controller/*Controller` · `components/*Listener` · `scheduler/*Scheduler`입니다.
- `canvasDir`: 캔버스를 둘 볼트 폴더.

옵시디언 1.15(Pele 렌더러) 이후 mermaid 노드의 흰 글자 지정이 먹지 않아, 성공·실패·외부 호출·이벤트 노드는
연한 바탕 + 진한 글자 + 색 테두리로 그립니다(`render.py`의 `STYLE`).
