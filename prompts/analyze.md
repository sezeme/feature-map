<!-- 유즈케이스별 분석 에이전트에게 주는 지시문. {{…}} 는 스킬이 채운다. -->

You are extracting **use case trees** (server-side behavior branches) from a Kotlin + Spring Boot API server, for a Korean backend developer's Obsidian "기능맵". Repo: {{REPO}} (read-only for code; do NOT modify anything except the JSON files you write).

## What a use case tree is
One use case = one tree: 계기(start: HTTP 요청·이벤트 수신·cron) → 조건(cond: 검증·조회·상태·enum 분기) → 부수효과(step·ext·event) → 결과(success 응답 · fail ErrorCode · end).

Read the actual code, in this order:
1. The use case's `execute` (or the listener / scheduler method) — every `if`/`when`/`?:`/`throw` in it and in its private functions.
2. Every `service/`, `components/`, `batch/` class it calls directly. If the callee throws `CustomException` or branches, draw that branch and point `src` at the callee's file. Follow one more level only when the callee merely delegates.
3. The controller method that calls the use case — for the HTTP method, path, auth style and response DTO.

Do NOT draw:
- repository / JPA / JDSL query internals, mappers, DTO conversion, logging
- failures common to every request: the auth filter's 401, `@Valid` failure 400 (`VALIDATION_FAILED`), `GlobalExceptionHandler`'s 500. Exception: draw them when the use case (or a class it calls) throws that ErrorCode itself.

## How to find outcomes
{{ID_GUIDE}}

## Output format
Write one JSON file per use case to `{{OUT_DIR}}/<id>.json`. Study the example first: the skill's `examples/signup.json`. Schema:
- top:
  - `id`: class name without `UseCase`, kebab-case (`SignPublicWorkerLinkUseCase` → `sign-public-worker-link`). Listeners and schedulers keep the full class name in kebab-case (`FileDeleteScheduler` → `file-delete-scheduler`). The file name must equal `id`.
  - `title`: Korean name (예: "근로자 서명 제출")
  - `area`: `member` (JWT 인증, `@CurrentMemberId`) | `public` (비로그인: 소셜 로그인·가입, 공개 링크, 공개 약관) | `backdoor` | `system` (이벤트 리스너·스케줄러)
  - `endpoint`: `"POST /api/v1/auth/signup"` — class-level `@RequestMapping` + method mapping. Path variables as `{id}`. Required unless `area` is `system`; omit for `system`.
  - `summary`: one Korean sentence, 핵심 규칙
  - `nodes`, `edges`
- node: `id` (camelCase ascii, unique in file), `kind`, `label` (short Korean, `\n` for line break, ≤3 lines, ≤ ~18 chars per line), optional `ids`, `src`
  - `start`: 계기. Label = endpoint, event class name, or the cron property key. **`src` = the controller file** (for listeners/schedulers, that file itself).
  - `cond`: 검증·조회·상태·enum 분기. **`src` REQUIRED** (repo-relative path of the file that contains the branch).
  - `step`: DB 저장·삭제·상태 변경 같은 내부 부수효과
  - `ext`: 외부 호출 (소셜 로그인 API · AI 서버 · S3 · 푸시)
  - `event`: `publishEvent`. Label = event class name.
  - `fail`: `CustomException`. Label `409 · ALREADY_SIGNED_UP_SOCIAL_ACCOUNT` then a short Korean meaning on the second line. `ids` = `["ENUM_NAME"]` (required). Take the HTTP status from the `ErrorCode` enum, not from memory.
  - `success`: 정상 응답. Label = HTTP status + response DTO name (`200 · TokenResponse`, `200 · 빈 응답`, `SSE 스트림`).
  - `end`: 응답 없이 끝나거나 조용히 건너뜀 (리스너의 no-op, 배치 대상 없음 등)
- edge: `from`, `to`, optional `label` (short Korean condition, e.g. 있음/없음/만료/통과), optional `kind` ok|fail
- The first node must be the `start` node. Labels must NOT contain `"` `|` `[` `]` `{` `}` `(` `)` `<` `>` — they break mermaid. Use · or — instead.
- When the transaction boundary changes the outcome (after-commit listener, `REQUIRES_NEW`, before-commit), say so in the label (예: "커밋 후 · SignatureChangedEvent").
- Several conditions that lead to the same ErrorCode share one `fail` node.
- **Max 15 nodes per tree.** If bigger, split into multiple files — a 판별 tree that branches on the enum, then one tree per kind (`<id>-<종류>`). The 판별 tree ends each kind with an `end` node labelled "→ 종류별 트리".
- Only include branches you verified in code. No guessing. If something is a TODO/not wired, omit it.
- Plain Korean a backend developer understands at a glance. Keep identifiers (class names, enum values, table/column names) in their original spelling.

## Exclusions (in development — skip entirely)
{{EXCLUSIONS}}

## Your use cases
{{FEATURES}}

When finished, reply with: file paths written, node count per tree, branches you saw but omitted (with reason), use cases no controller calls, and anything where code and comments/KDoc/OpenAPI (`docs/openapi/{domain}.openapi.yaml`) disagree. Keep the reply short.
