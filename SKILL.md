---
name: feature-map
description: Spring Boot(Kotlin) API 서버 코드를 읽어 "요청이 들어오면 어떤 검증·조건으로 갈려 어떤 부수효과를 거쳐 어느 응답·에러코드로 끝나는가"를 유즈케이스별 트리로 뽑고, 도메인마다 옵시디언 캔버스 한 장(기능맵)에 유즈케이스별 mermaid 트리 카드로 그린다. 처음 한 번 전체를 만들고, 사용자가 "다음 스프린트"라고 하면 지난 기준 이후 바뀐 유즈케이스만 다시 그린다. 기본 대상은 ~/repository/upsight-b2c-api.
disable-model-invocation: true
argument-hint: "[다음 스프린트 | <유즈케이스 id>…] [--repo <경로>] [--out <캔버스 폴더>]"
---

# feature-map — 유즈케이스 기능맵

기본 레포는 `~/repository/upsight-b2c-api`다(Kotlin + Spring Boot 4, 패키지 `pro.b2c.back`). 다른 레포는 `--repo`로 넘긴다.

## 무엇을 그리나

**유즈케이스 하나 = 트리 하나.** `domain/{도메인}/usecase/*UseCase.kt`의 `execute` 하나가 카드 한 장이다.

**계기(HTTP 요청·이벤트·스케줄) → 조건(검증·조회·상태 분기) → 부수효과(저장·외부 호출·이벤트 발행) → 결과(성공 응답·에러코드)**.

규칙:
- 유즈케이스가 직접 부르는 `service/`·`components/`가 예외를 던지거나 분기하면 그 갈래를 그린다. 근거(`src`)는 그 서비스 파일을 가리킨다.
- repository 쿼리 내부, mapper, 로깅, DTO 변환은 그리지 않는다.
- 모든 요청에 공통으로 걸리는 실패는 트리마다 그리지 않는다. 인증 필터의 401, `@Valid` 실패의 400(`VALIDATION_FAILED`), `GlobalExceptionHandler`의 500이 여기에 해당한다. 범례에 한 번만 둔다. 단 유즈케이스 안에서 직접 `VALIDATION_FAILED`를 던지면 그린다.
- 이벤트 발행은 `event` 노드로 그리고, 리스너(`@EventListener`·`@TransactionalEventListener`)와 `scheduler/`의 `@Scheduled` 잡은 각각 별도 트리로 그린다. 시작 노드는 이벤트 이름이나 cron이다.
- **내보내기 렌더러는 예외로 내부 로직까지 그린다.** `ExportDocumentUseCase` 트리는 렌더러 선택에서 끝나고, `DocumentRenderer` 구현(서식 `FormLayout` × 포맷 PDF·DOCX·XLSX)마다 트리를 따로 둔다. id는 `export-<layout>-<format>`이다. 빈 값 처리, 행 수에 따른 쪽 넘김, 결재란 수, 제목 맞춤, 날짜 파싱, 글꼴에 없는 글자 치환처럼 문서 내용에 따라 결과 파일이 달라지는 분기만 그리고, 좌표·크기·글꼴·테두리는 그리지 않는다. 지시문은 `prompts/analyze.md` 뒤에 `prompts/analyze-renderer.md`를 붙인다. 서식 하나의 세 포맷은 에이전트 하나가 맡아 같은 로직에 같은 노드 이름을 쓰게 한다.
- 결과물은 **도메인(구역)마다 캔버스 한 장**이다. 전체를 한 장에 모으지 않고, 유즈케이스별 노트도 따로 만들지 않는다.
- **늘 최신 코드 상태만 보여준다.** 무엇이 바뀌었는지 표시하지 않는다. 지난 모습은 릴리즈 노트와 git이 맡는다.
- 개발 중인 유즈케이스(아직 `targetRef`에 머지되지 않음)는 그리지 않고 "개발 중" 카드에 이름만 둔다. 머지되면 그린다.

## 결과 찾기: ErrorCode

실패 결과는 `ErrorCode` enum 값이다. 프론트의 시맨틱 id 역할을 한다.

- `meta.json`의 `idFiles`에 `src/main/kotlin/pro/b2c/back/settings/exception/ErrorCode.kt`를 적고, `outcomeClasses`에 `["ErrorCode"]`를 적는다.
- 실패 노드의 `ids`에 던지는 enum 이름을 적는다(예: `["EXPIRED_SIGNUP_TOKEN"]`). 쓰인 곳은 `CustomException(ErrorCode.XXX)`를 grep해서 찾고, 그 위의 조건을 읽어 역추적한다.
- `check.py`는 어느 트리에도 안 나온 ErrorCode를 뽑아 빠진 갈래를 알려준다. 공통 코드(`INTERNAL_SERVER_ERROR`·`UNAUTHORIZED`·`FORBIDDEN`·`INVALID_PARAMETER`·`BAD_REQUEST`·`INVALID_JSON`·`INVALID_ACCESS_TOKEN`·`EXPIRED_ACCESS_TOKEN` 등 필터·핸들러가 던지는 것)는 `--skip`으로 뺀다.
- 성공 노드에는 HTTP 상태와 응답 DTO 이름을 쓴다(예: `200 · TokenResponse`, `200 · 빈 응답`, `SSE 스트림`).

## 저장 위치

| 무엇 | 어디 |
|---|---|
| 유즈케이스 트리 JSON | 레포 `.ua/feature-map/<id>.json` (`.gitignore`에 `.ua/` 추가 권장. 폴더 이름은 `--dir`로 바꿀 수 있다) |
| 이름·기준 커밋·스프린트·구역·idFiles | 레포 `.ua/feature-map/meta.json` |
| 개발 중이라 미룬 트리 | 레포 `.ua/feature-map/_deferred/` |
| **기능맵** | 옵시디언 볼트 안 원하는 폴더(`canvasDir`)에 구역마다 `<구역 title>.canvas` (예: `auth.canvas`, `document.canvas`, `스케줄러.canvas`, `이벤트 리스너.canvas`) |

캔버스 폴더는 처음 만들 때 사용자에게 묻고, 이후엔 `meta.json`의 `canvasDir`에 적어 두고 쓴다. 캔버스는 생성물이라 손으로 고치지 않는다. 구역을 없애거나 이름을 바꾸면 옛 `.canvas` 파일은 직접 지운다.

## meta.json

`examples/meta.json` 참고.

| 키 | 뜻 |
|---|---|
| `name` | 서비스 이름(기본 `upsight-b2c-api`). 캔버스 제목 `<name> 기능맵 · <구역>`에 쓰인다 |
| `baseCommit` | 마지막으로 그린 커밋 해시. "다음 스프린트"의 비교 시작점 |
| `targetRef` | 비교 끝점. 이 레포는 `origin/main`(운영 배포 기준). dev 기준으로 그리면 `origin/develop` |
| `sprint` | 그린 시점의 스프린트 이름. `docs/sprints/` 아래 폴더 이름과 맞춘다(예: `sprint2`) |
| `canvasDir` | 기능맵 캔버스를 두는 폴더의 절대 경로 |
| `idFiles` | `["src/main/kotlin/pro/b2c/back/settings/exception/ErrorCode.kt"]` |
| `outcomeClasses` | `["ErrorCode"]` |
| `skipIds` | 빠짐 검사에서 뺄 공통 ErrorCode 목록 |
| `sourcePattern` | 새 유즈케이스 후보로 볼 경로 정규식. 기본 `src/main/kotlin/.*/(usecase/.*UseCase\|controller/.*Controller\|components/.*Listener\|scheduler/.*Scheduler)\.kt$` |
| `sections` | 구역. 도메인 패키지 하나가 한 구역이고, 구역 하나가 캔버스 한 장이다. `{title, features:[id…]}`. 한 줄에 6개씩 놓고 넘으면 다음 줄로 내린다. `features` 안에 리스트를 넣으면 그 리스트가 한 줄이 된다(예: export 구역에서 서식 하나의 PDF·DOCX·XLSX를 한 줄에 `["export-document", ["export-safety-edu-log-pdf", "export-safety-edu-log-docx", "export-safety-edu-log-xlsx"], …]`). 개발 중 목록은 `{title, pending:[이름…]}` |

## 유즈케이스 트리 JSON

`examples/`의 예시와 `prompts/analyze.md` 참고.

- `id`: 클래스 이름에서 `UseCase`를 뺀 kebab-case(예: `SignPublicWorkerLinkUseCase` → `sign-public-worker-link`). 리스너·스케줄러는 클래스 이름 그대로 kebab-case로 쓴다
- `title`: 한국어 이름(예: "근로자 서명 제출")
- `area`: 누가 부르는가. 카드 제목 앞에 붙는다
  - `member` → `🔐 회원` (JWT 인증, `@CurrentMemberId`)
  - `public` → `🌐 공개` (비로그인, 공개 링크·약관 등)
  - `backdoor` → `🛠 백도어`
  - `system` → `⚙️ 시스템` (이벤트 리스너·스케줄러)
- `endpoint`: `"POST /api/v1/auth/signup"` 꼴. 컨트롤러 매핑에서 가져온다. `system`은 생략한다
- `nodes[].kind`
  - `start`: 계기. HTTP 요청, 이벤트 수신, cron
  - `cond`: 검증·조회·상태·enum 분기(마름모). **`src` 필수**
  - `step`: DB 저장·삭제·상태 변경 같은 내부 부수효과
  - `ext`: 외부 호출(소셜 로그인·AI 서버·S3·푸시)
  - `event`: `publishEvent`로 이벤트 발행. 라벨에 이벤트 클래스 이름을 쓴다
  - `fail`: `CustomException`. 라벨은 `409 · ALREADY_SIGNED_UP_SOCIAL_ACCOUNT` 꼴이고 둘째 줄에 짧은 한국어 뜻을 쓴다. `ids`에 enum 이름
  - `success`: 정상 응답
  - `end`: 응답 없이 끝나거나 조용히 건너뜀(리스너의 no-op 등)
- `nodes[].src`: 근거 파일. 검증용이고 그림에는 안 나온다. **`start` 노드의 `src`는 컨트롤러 파일**(리스너·스케줄러는 그 파일)로 둔다. 그래야 `affected.py`가 컨트롤러 변경을 해당 트리에 걸고, 새 유즈케이스 후보에서 빼준다
- 트랜잭션 경계가 결과를 바꾸면(커밋 후 이벤트, `REQUIRES_NEW` 등) 라벨에 적는다(예: "커밋 후 · SignatureChangedEvent")
- 노드가 15개를 넘으면 쪼갠다. 양식 종류 같은 enum 분기에서 판별 트리 하나와 종류별 트리로 나누고(`<id>-<종류>`), 판별 트리의 end 노드에 "→ 종류별 트리"라고 적는다

## 절차 — 처음

1. **인벤토리.**
   - 유즈케이스 목록: `src/main/kotlin/pro/b2c/back/domain/*/usecase/*UseCase.kt`
   - 엔드포인트: 컨트롤러의 `@RequestMapping`과 `@(Get|Post|Put|Patch|Delete)Mapping`을 읽어 유즈케이스와 짝짓는다. 경로가 헷갈리면 `docs/openapi/{domain}.openapi.yaml`과 대조한다
   - 시스템 트리: `domain/*/components/*Listener.kt`, `@EventListener`·`@TransactionalEventListener`, `scheduler/*Scheduler.kt`
   - 구역은 도메인 패키지 단위다(`auth`·`member`·`term`·`form`·`document`·`file`·`export`·`ai`·`survey`·`notification`·`app`·`backdoor`). 시스템 트리는 도메인에 넣지 않고 종류별로 모은다: 마지막에 `스케줄러`(`@Scheduled` 잡)와 `이벤트 리스너`(`@EventListener`·`@TransactionalEventListener`) 두 구역을 둔다
   - **사용자에게 목록을 먼저 확인받는다.** 개발 중인 유즈케이스도 이때 묻는다(`git log --oneline origin/main..origin/develop`, `git diff --stat origin/main..HEAD`와 현재 `feat/FDC-###` 브랜치를 근거로 제안하고, `docs/sprints/<sprint>/spec.md`가 있으면 함께 본다). 캔버스를 둘 볼트 폴더도 이때 받아 `meta.canvasDir`에 적는다.
2. **유즈케이스별 분석.** `prompts/analyze.md`의 `{{…}}`를 채워 에이전트에게 준다. 같은 도메인의 유즈케이스 3~6개씩 묶어 병렬로 돌린다. `{{ID_GUIDE}}`에는 위 「결과 찾기」와, 그 도메인에서 enum처럼 종류로 갈리는 곳(예: 문서 `layout`, `WorkerLinkStatus`, `SocialProvider`)을 적는다.
3. **검사.** `python3 check.py <레포> [--skip <ErrorCode…>]`를 실행한다. 공통 ErrorCode는 `meta.skipIds`에 적어 두면 매번 넘기지 않아도 된다. 실패 노드에 `ids`가 없거나 공통 코드를 그린 곳은 경고로 나온다. 문제가 0건이 될 때까지 고친다. 빠진 ErrorCode는 트리를 채우거나(직접 코드를 읽어도 된다), 아무 데서도 안 던지는 코드면 "안 쓰는 ErrorCode"로 사용자에게 보고한다.
4. **그리기.** `meta.json`의 `sections`를 맞추고 `python3 render.py <레포>/.ua/feature-map --out <canvasDir>`를 실행한다. 카드 크기는 mermaid를 실제로 렌더해 잰다(`node_modules`의 mmdc와 로컬 Chrome, `puppeteer.json`). mmdc가 없으면 스킬 폴더에서 `PUPPETEER_SKIP_DOWNLOAD=1 npm i --no-save @mermaid-js/mermaid-cli@11.4.2`로 설치한다. mmdc가 없으면 어림 크기로 그리는데 카드가 스크롤되거나 글자가 작아질 수 있다.
5. **보고.** 다음을 전한다.
   - 유즈케이스 수와 검사 결과
   - 안 쓰는 ErrorCode
   - 에이전트들이 찾은 "코드와 주석·KDoc·OpenAPI가 다른 곳"
   - 컨트롤러에 연결 안 된 유즈케이스

## 절차 — "다음 스프린트"

비교 끝점은 `meta.targetRef`다(없으면 `origin/main`). 사용자가 "develop 기준"·"현재 브랜치 기준" 등을 말하면 `--to`로 바꾼다(`--to origin/develop`, `--to HEAD`).

1. `git fetch` 후 작업 트리가 `targetRef`와 같은지 본다. 다르면 사용자에게 알리고 `targetRef` 쪽 코드를 읽는다(`git show <ref>:<경로>`).
2. `python3 affected.py <레포>`를 실행한다. 출력은 넷이다.
   - **걸린 유즈케이스**: 근거(`src`) 파일이 바뀐 유즈케이스 → 다시 분석
   - **공용 파일로만 걸린 유즈케이스**: `ErrorCode.kt`나 공용 서비스처럼 유즈케이스 4개 이상이 쓰는 파일로만 걸림 → 그 파일 diff만 확인
   - **어느 트리에도 없는 ErrorCode**: 새 갈래 후보
   - **트리 src에 없는 바뀐 유즈케이스·컨트롤러·리스너·스케줄러 파일**: 새 유즈케이스 후보
   `pending`·`_deferred/`에 있던 유즈케이스가 이제 머지됐는지는 사용자에게 묻는다.
3. `prompts/analyze.md` 뒤에 `prompts/update.md`를 붙여 에이전트에게 준다. 유즈케이스마다 **re-check / hub-only / new**를 표시한다. JSON은 **덮어쓰고**, 이전과 비교해 표시하지 않는다. 바뀐 범위가 작으면 에이전트 없이 직접 diff를 읽고 JSON을 고쳐도 된다.
4. 검사 → 그리기. `meta.baseCommit`을 `targetRef` 해시로 바꾼다. `sprint`는 그린 시점의 스프린트 이름으로 둔다.
5. 에이전트가 준 "유즈케이스마다 바뀐 것 한 줄"을 모아 보고한다. 릴리즈 PR 본문(`release: vX.Y.Z — …`)에 그대로 붙일 수 있게, API 소비자(앱·웹) 입장에서 바뀐 응답·에러코드 위주로 쓴다(예: "근로자 서명 제출 — 종료된 링크면 404 NOT_FOUND_LINK").

## 하지 않는 것

- 레포 코드를 고치지 않는다. 쓰는 곳은 `.ua/feature-map/`뿐이다.
- repository·JPA 쿼리 내부, mapper, 로깅을 그리지 않는다.
- 렌더러 트리에 좌표·크기·글꼴·색·테두리·병합 범위를 그리지 않는다.
- 공통 401·400·500을 트리마다 그리지 않는다.
- 생성된 캔버스를 손으로 고치지 않는다. 틀리면 JSON이나 `render.py`를 고친다.
- 바뀐 부분을 색으로 표시하지 않는다. 기능맵은 늘 최신 상태만 보여준다.
