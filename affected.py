#!/usr/bin/env python3
"""바뀐 파일 → 다시 그릴 유즈케이스 목록.

사용: affected.py <레포> [--dir .ua/feature-map] [--to <ref>]
- 기준: meta.baseCommit, 끝: --to 또는 meta.targetRef (없으면 origin/main)
- 걸린 유즈케이스: JSON 의 src 파일이 바뀐 트리
- src 가 사라진 트리: src 파일이 지워지거나 옮겨진 트리 → 트리를 지우거나 src 를 고친다
- 새 ErrorCode: idFiles 의 결과 클래스 값 중 어느 트리에도 없는 것(meta.skipIds 제외) → 새 갈래 후보
- 바뀐 소스 파일(meta.sourcePattern 정규식)인데 어느 트리 src 에도 없는 것 → 새 유즈케이스 후보
"""
import argparse
import glob
import json
import os
import re
import subprocess

from check import DEFAULT_DIR, semantic_ids

# 새 유즈케이스 후보로 볼 경로 정규식. 레포 구조에 맞게 meta.sourcePattern 으로 바꾼다.
# 기본값: Spring 유즈케이스·컨트롤러·이벤트 리스너·스케줄러
DEFAULT_SOURCE = (r"src/main/kotlin/.*/(usecase/.*UseCase|controller/.*Controller"
                  r"|components/.*Listener|scheduler/.*Scheduler)\.kt$")
DEFAULT_TARGET = "origin/main"
HUB_MIN = 4  # 트리 이만큼 이상이 근거로 쓰는 파일은 공용으로 본다


def changed_files(repo, base, to):
    """(바뀐 파일, 사라진 파일). 이름이 바뀐 파일은 옛 경로가 사라지고 새 경로가 바뀐 것으로 본다."""
    out = subprocess.run(
        ["git", "-C", repo, "diff", "--name-status", "-M", f"{base}..{to}"],
        capture_output=True, text=True, check=True).stdout
    changed, gone = set(), set()
    for line in out.splitlines():
        parts = line.split("\t")
        status = parts[0]
        if status.startswith("R"):
            gone.add(parts[1])
            changed.update(parts[1:3])
        elif status == "D":
            gone.add(parts[1])
            changed.add(parts[1])
        else:
            changed.add(parts[-1])
    return changed, gone


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--dir", default=DEFAULT_DIR, help="레포 안 트리 JSON 폴더 (기본 .ua/feature-map)")
    ap.add_argument("--to", help=f"비교 끝점 (기본 meta.targetRef, 없으면 {DEFAULT_TARGET})")
    a = ap.parse_args()
    fm = os.path.join(a.repo, a.dir)
    meta = json.load(open(os.path.join(fm, "meta.json"), encoding="utf-8"))
    to = a.to or meta.get("targetRef", DEFAULT_TARGET)
    source = re.compile(meta.get("sourcePattern", DEFAULT_SOURCE))
    changed, gone = changed_files(a.repo, meta["baseCommit"], to)

    hit, lost, used, src_all = {}, {}, set(), set()
    for f in sorted(glob.glob(os.path.join(fm, "*.json"))):
        if f.endswith("meta.json"):
            continue
        d = json.load(open(f, encoding="utf-8"))
        for n in d.get("nodes", []):
            used.update(n.get("ids", []))
            src = (n.get("src") or "").split(":")[0]
            if not src:
                continue
            src_all.add(src)
            if src in changed:
                hit.setdefault(d["id"], set()).add(src)
            if src in gone:
                lost.setdefault(d["id"], set()).add(src)

    _, outcome = semantic_ids(a.repo, meta.get("idFiles", []), meta.get("outcomeClasses"))
    new_ids = sorted(outcome - used - set(meta.get("skipIds", [])))
    orphan = sorted(p for p in changed - gone if source.search(p) and p not in src_all)

    print(f"{meta['baseCommit']}..{to} · 바뀐 파일 {len(changed)}개")
    # 트리 HUB_MIN 개 이상이 근거로 쓰는 파일은 공용 — 그것만으로 걸린 트리는 약하게 걸림
    count = {}
    for srcs in hit.values():
        for s in srcs:
            count[s] = count.get(s, 0) + 1
    hub = {s for s, c in count.items() if c >= HUB_MIN}
    strong = {k: v for k, v in hit.items() if v - hub}
    weak = {k: v for k, v in hit.items() if not v - hub}
    print(f"\n걸린 유즈케이스 {len(strong)}개 (다시 분석):")
    for k in sorted(strong):
        print(f"  · {k}  ← {', '.join(sorted(strong[k] - hub))}")
    print(f"\n공용 파일로만 걸린 유즈케이스 {len(weak)}개 (공용 파일 diff 만 보고 해당 갈래 확인):")
    for k in sorted(weak):
        print(f"  · {k}  ← {', '.join(sorted(weak[k]))}")
    print(f"\nsrc 파일이 사라진 트리 {len(lost)}개 (유즈케이스가 없어졌으면 트리 삭제, 옮겨졌으면 src 수정):")
    for k in sorted(lost):
        print(f"  · {k}  ← {', '.join(sorted(lost[k]))}")
    print(f"\n어느 트리에도 없는 ErrorCode {len(new_ids)}개:")
    for i in new_ids:
        print(f"  · {i}")
    print(f"\n트리 src 에 없는 바뀐 유즈케이스·컨트롤러·리스너·스케줄러 파일 {len(orphan)}개:")
    for p in orphan:
        print(f"  · {p}")


if __name__ == "__main__":
    main()
