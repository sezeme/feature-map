<!-- "다음 스프린트" 갱신 때 analyze.md 뒤에 붙이는 지시문. {{…}} 는 스킬이 채운다. -->

## This is an UPDATE run (not first generation)
Code changed between `{{BASE}}` and `{{TO}}`. The working tree is at `{{TO}}`.

For each use case below marked **re-check**: read the existing `{{OUT_DIR}}/<id>.json`, then `git -C {{REPO}} diff {{BASE}}..{{TO}} -- <its src files>` and the current code. Fix the tree so it matches current code: add new branches/ErrorCodes/side effects, remove gone ones, fix labels, endpoint and response DTO. If nothing an API consumer can observe changed (pure refactor, renamed private function), leave the file untouched and say "변화 없음". Do NOT mark what changed inside the tree (no colors, no "신규" labels) — the map always shows the latest state only.

For use cases marked **hub-only** (hit only through a shared file such as `ErrorCode.kt` or a service used by 4+ use cases): look only at the diff of that shared file and check whether it touches this use case's branches. Edit only if it does.

For use cases marked **new**: write a new JSON from scratch as in first generation.

In your reply, list per use case one Korean line of what changed for the API consumer (앱·웹) — changed responses and ErrorCodes first (e.g. "근로자 서명 제출 — 종료된 링크면 404 NOT_FOUND_LINK"), or "변화 없음". These lines go into the release PR body.
