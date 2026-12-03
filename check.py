#!/usr/bin/env python3
"""유즈케이스 트리 JSON 검사 + ErrorCode 빠짐 검사.

사용: check.py <레포> [--dir .ua/feature-map] [--skip ERROR_CODE ...] [--skip-prefix TERM_ ...]
- 형식: 필수 키, 파일 이름 = id, area·endpoint, kind 값, 첫 노드 start, 노드 15개 이하,
  끊긴 선, mermaid 를 깨는 문자
- 근거: src 파일이 있는지, cond 노드에 src 가 있는지, ids 가 ErrorCode 에 있는지
- 빠짐: meta.idFiles 의 결과 클래스(meta.outcomeClasses, 기본 ErrorCode) 값 중 어느 트리에도
  안 나온 값. meta.skipIds 와 --skip(정확히 일치), --skip-prefix(접두어)는 뺀다
- 경고(종료 코드에 영향 없음): ids 없는 fail 노드, 빠짐 검사에서 뺀 공통 코드를 그린 노드
"""
import argparse
import glob
import json
import os
import re
import sys

KINDS = {"start", "cond", "step", "ext", "event", "fail", "success", "end"}
AREAS = {"member", "public", "backdoor", "system"}
BAD = set('"|[]{}()<>')
MAX_NODES = 15
DEFAULT_DIR = ".ua/feature-map"
DEFAULT_OUTCOME_CLASSES = ["ErrorCode"]
ENDPOINT = re.compile(r"^(GET|POST|PUT|PATCH|DELETE) /\S*$")

# Kotlin enum 시작·항목, Dart/TS 상수 블록 시작
KT_ENUM = re.compile(r"\s*enum class (\w+)")
KT_ENTRY = re.compile(r"\s*([A-Z][A-Z0-9_]*)\s*[(,;]")
DART_TS_CLASS = re.compile(r"\s*(?:abstract final class|export const) (\w+)")
DOTTED = re.compile(r"['\"]([a-zA-Z]+(?:\.[a-zA-Z]+)+)['\"]")


def semantic_ids(repo, id_files, outcome_classes=None):
    """id 파일에서 (모든 id, 결과 id) 집합을 뽑는다.

    - Kotlin: `enum class Foo(...) {` 본문의 `NAME(` 항목. 첫 `;` 또는 맨 앞 `}` 에서 본문이 끝난다.
    - Dart/TS: `abstract final class Foo {` / `export const Foo = {` 안의 'a.b.c' 꼴 문자열.
    outcome_classes 에 든 클래스의 값이 결과 id다.
    """
    outcome_classes = set(outcome_classes or DEFAULT_OUTCOME_CLASSES)
    ids, outcome = set(), set()
    for path in id_files:
        p = os.path.join(repo, path)
        if not os.path.exists(p):
            continue
        kotlin = p.endswith(".kt")
        cls, in_body = None, False
        for line in open(p, encoding="utf-8"):
            if kotlin:
                m = KT_ENUM.match(line)
                if m:
                    # `enum class Foo {` 처럼 생성자가 없으면 이 줄에서 본문이 시작된다
                    cls, in_body = m.group(1), line.rstrip().endswith("{")
                    if "{" in line and not in_body:
                        # `enum class Foo { A, B; ... }` 한 줄짜리: `{` 뒤 첫 `;` 까지가 항목
                        rest = line.split("{", 1)[1].split(";", 1)[0].split("}", 1)[0]
                        for v in re.findall(r"\b([A-Z][A-Z0-9_]*)\b", rest):
                            ids.add(v)
                            if cls in outcome_classes:
                                outcome.add(v)
                        cls = None
                    continue
                if cls and not in_body:
                    # 생성자 파라미터가 끝나고 `) {` 가 나오면 본문 시작
                    in_body = line.rstrip().endswith("{")
                    continue
                if not in_body:
                    continue
                if line.startswith("}") or line.strip().startswith(";"):
                    cls, in_body = None, False
                    continue
                if KT_ENTRY.match(line):
                    # `A(...), B(...);` — 인자·문자열을 지우고 남은 대문자 이름이 항목
                    head = re.sub(r'"[^"]*"', "", line.split(";", 1)[0])
                    while re.search(r"\([^()]*\)", head):
                        head = re.sub(r"\([^()]*\)", "", head)
                    for v in re.findall(r"\b([A-Z][A-Z0-9_]*)\b", head):
                        ids.add(v)
                        if cls in outcome_classes:
                            outcome.add(v)
                if line.rstrip().endswith(";"):
                    in_body = False
                    cls = None
            else:
                m = DART_TS_CLASS.match(line)
                if m:
                    cls = m.group(1)
                for v in DOTTED.findall(line):
                    ids.add(v)
                    if cls in outcome_classes:
                        outcome.add(v)
    return ids, outcome


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--dir", default=DEFAULT_DIR, help="레포 안 트리 JSON 폴더 (기본 .ua/feature-map)")
    ap.add_argument("--skip", nargs="*", default=[], help="빠짐 검사에서 뺄 ErrorCode (meta.skipIds 에 더해짐)")
    ap.add_argument("--skip-prefix", nargs="*", default=[], help="빠짐 검사에서 뺄 ErrorCode 접두어")
    a = ap.parse_args()
    fm = os.path.join(a.repo, a.dir)
    meta_path = os.path.join(fm, "meta.json")
    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    id_files = meta.get("idFiles", [])
    all_ids, outcome = semantic_ids(a.repo, id_files, meta.get("outcomeClasses"))
    skip = set(meta.get("skipIds", [])) | set(a.skip)
    if id_files and not outcome:
        print(f"✗ idFiles 에서 결과 id 를 하나도 못 읽음: {id_files}", file=sys.stderr)
        sys.exit(1)

    used, problems, warnings = set(), [], []
    files = sorted(glob.glob(os.path.join(fm, "*.json")))
    files = [f for f in files if not f.endswith("meta.json")]
    for f in files:
        name = os.path.basename(f)
        try:
            d = json.load(open(f, encoding="utf-8"))
        except ValueError as e:
            problems.append(f"{name}: JSON 깨짐 {e}")
            continue
        for k in ("id", "title", "area", "summary", "nodes", "edges"):
            if k not in d:
                problems.append(f"{name}: {k} 없음")
        if d.get("id") and name != d["id"] + ".json":
            problems.append(f"{name}: 파일 이름이 id {d['id']} 와 다름")
        area = d.get("area")
        if area and area not in AREAS:
            problems.append(f"{name}: area {area} (허용 {'·'.join(sorted(AREAS))})")
        endpoint = d.get("endpoint")
        if area and area != "system" and not endpoint:
            problems.append(f"{name}: endpoint 없음 (system 외 필수)")
        if endpoint and not ENDPOINT.match(endpoint):
            problems.append(f"{name}: endpoint 형식 '{endpoint}' (예: POST /api/v1/auth/signup)")

        nodes = {n.get("id"): n for n in d.get("nodes", [])}
        if len(nodes) > MAX_NODES:
            problems.append(f"{name}: 노드 {len(nodes)}개 (>{MAX_NODES})")
        if d.get("nodes") and d["nodes"][0].get("kind") != "start":
            problems.append(f"{name}: 첫 노드가 start 아님")
        for n in d.get("nodes", []):
            kind = n.get("kind")
            if kind not in KINDS:
                problems.append(f"{name}:{n.get('id')}: kind {kind}")
            if BAD & set(n.get("label", "")):
                problems.append(f"{name}:{n.get('id')}: 라벨에 금지 문자 {''.join(BAD & set(n['label']))}")
            src = n.get("src")
            if src and not os.path.exists(os.path.join(a.repo, src.split(":")[0])):
                problems.append(f"{name}:{n['id']}: src 없음 {src}")
            if kind == "cond" and not src:
                problems.append(f"{name}:{n['id']}: 조건 노드에 src 없음")
            if kind == "fail" and not n.get("ids"):
                warnings.append(f"{name}:{n['id']}: fail 노드에 ErrorCode ids 없음")
            for i in n.get("ids", []):
                used.add(i)
                if id_files and i not in all_ids and not any(i.startswith(x + ".") for x in all_ids):
                    problems.append(f"{name}:{n['id']}: 모르는 id {i}")
                if i in skip:
                    warnings.append(f"{name}:{n['id']}: 공통 코드 {i} — 유즈케이스가 직접 던질 때만 그린다")
        for e in d.get("edges", []):
            if e.get("from") not in nodes or e.get("to") not in nodes:
                problems.append(f"{name}: 끊긴 선 {e.get('from')}→{e.get('to')}")
            if BAD & set(e.get("label", "")):
                problems.append(f"{name}: 선 라벨 금지 문자 {e.get('label')}")

    missing = sorted(i for i in outcome - used - skip
                     if not any(i.startswith(p) for p in a.skip_prefix))
    if id_files:
        print(f"트리 {len(files)}개 · 문제 {len(problems)}건 · 경고 {len(warnings)}건 · "
              f"결과 id {len(outcome)}개(제외 {len(outcome & skip)}개) 중 미등장 {len(missing)}개")
    else:
        print(f"트리 {len(files)}개 · 문제 {len(problems)}건 · 경고 {len(warnings)}건 · id 파일 없음 — 빠짐 검사 생략")
    for p in problems:
        print("  ✗", p)
    for w in warnings:
        print("  △", w)
    if missing:
        print("미등장 결과 id:")
        for i in missing:
            print("  ·", i)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
