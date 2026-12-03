#!/usr/bin/env python3
"""유즈케이스 트리 JSON 들 → 구역(도메인)마다 옵시디언 Canvas 한 장 (기능맵).

유즈케이스 하나 = 카드 하나. 카드 안에 mermaid 트리를 그대로 넣는다 — 배치·선 정리는
mermaid 가 하고, 캔버스는 구역(meta.sections) 하나의 카드를 한 줄로 늘어놓기만 한다.
카드 크기는 mermaid 를 실제로 렌더해 잰다(mmdc + 로컬 Chrome) — 짐작하면 스크롤이
생기거나 글자가 작아진다. 기능맵은 늘 최신 상태만 보여준다 — 무엇이 바뀌었는지는
릴리즈 노트 몫이라 여기서 표시하지 않는다.

사용: render.py <레포/.ua/feature-map> --out <캔버스 폴더>
결과: <캔버스 폴더>/<구역 title>.canvas
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MMDC = os.path.join(HERE, "node_modules/.bin/mmdc")
PUPPETEER = os.path.join(HERE, "puppeteer.json")
MERMAID_CONFIG = os.path.join(HERE, "mermaid.json")  # 옵시디언 본문 글꼴과 같은 글꼴로 잰다

CARD_GAP, SECTION_GAP = 80, 200
# 카드가 그림보다 작으면 옵시디언이 그림을 자르고 스크롤을 붙인다 — 모자라느니 남게 잡는다
PAD_W, PAD_H = 96, 80   # 캔버스 카드 안쪽 여백(좌우 24px씩) + 여유
SCALE = 1.15            # 잰 크기에 곱하는 여유. 옵시디언 테마의 글꼴·줄 간격 차이를 흡수한다
ROW_MAX = 6             # 한 줄에 놓는 카드 수. 넘으면 다음 줄로 내린다
ROW_GAP = 140           # 줄 사이 간격 — 카드 그룹 라벨이 들어갈 자리 포함
MIN_W = 560             # 좁은 트리도 제목·요약이 지나치게 줄바꿈되지 않게 하는 최소 폭
LINE_H, TITLE_H, ENDPOINT_H, HEAD_MARGIN = 28, 64, 44, 56


def text_width(text, size=16):
    """글자 폭 어림 — 한글·전각은 size, 그 외는 size 의 0.6."""
    return sum(size if ord(ch) > 0x2E7F else size * 0.6 for ch in text)


def lines(text, width, size=16):
    return max(1, -(-int(text_width(text, size)) // max(1, int(width))))


def head_height(f, width):
    """카드 머리(제목 + endpoint + 요약)의 높이. 요약은 카드 폭에 따라 줄 수가 달라진다."""
    inner = width - 48
    title = f"{AREA.get(f.get('area'), '')} · {f['title']}"
    h = TITLE_H * lines(title, inner, 26) + HEAD_MARGIN
    if f.get("endpoint"):
        h += ENDPOINT_H * lines(f["endpoint"], inner, 15)
    return h + LINE_H * lines(f.get("summary", ""), inner)

# kind → mermaid 모양 (여는 괄호, 닫는 괄호). step 은 기본 사각형
SHAPE = {"start": ('(["', '"])'), "success": ('(["', '"])'), "end": ('(["', '"])'),
         "cond": ('{"', '"}'),
         "ext": ('[["', '"]]'),    # 외부 호출 — 서브루틴 모양
         "event": ('>"', '"]')}    # 이벤트 발행 — 깃발 모양
# 옵시디언 1.15(Pele)부터 그림이 테마 색·글꼴을 따르고 흰 글자 지정이 먹지 않는다 —
# 연한 바탕 + 진한 글자 + 색 테두리로 해야 어느 테마에서도 읽힌다
STYLE = {"fail": "fill:#fde2e2,stroke:#d9534f,stroke-width:2px,color:#1a1a1a",
         "success": "fill:#def5e1,stroke:#2e9e4f,stroke-width:2px,color:#1a1a1a",
         "ext": "fill:#e3eefc,stroke:#3b7dd8,stroke-width:2px,color:#1a1a1a",
         "event": "fill:#efe6fb,stroke:#8a5cd1,stroke-width:2px,color:#1a1a1a"}


LEGEND = {"nodes": [
    {"id": "s", "kind": "start", "label": "시작 · 요청·이벤트·cron"},
    {"id": "c", "kind": "cond", "label": "검증 · 분기"},
    {"id": "p", "kind": "step", "label": "저장 · 상태 변경"},
    {"id": "x", "kind": "ext", "label": "외부 호출"},
    {"id": "v", "kind": "event", "label": "이벤트 발행"},
    {"id": "f", "kind": "fail", "label": "실패 · 상태코드 · ErrorCode"},
    {"id": "e", "kind": "end", "label": "응답 없이 끝"},
    {"id": "ok", "kind": "success", "label": "성공 응답"}],
    "edges": [
    {"from": "s", "to": "c"}, {"from": "c", "to": "p", "label": "통과"},
    {"from": "c", "to": "f", "label": "실패"}, {"from": "c", "to": "e", "label": "건너뜀"},
    {"from": "p", "to": "x"}, {"from": "x", "to": "v"}, {"from": "v", "to": "ok"}]}
LEGEND_NOTE = "모든 요청에 공통인 401 인증·400 요청 검증·500은 트리마다 그리지 않는다."


def nid(*parts):
    return hashlib.md5("/".join(parts).encode()).hexdigest()[:16]


def mermaid(f, direction="TD"):
    lines = [f"flowchart {direction}"]
    for n in f["nodes"]:
        o, c = SHAPE.get(n["kind"], ('["', '"]'))
        lines.append(f'    {n["id"]}{o}{n["label"].replace(chr(10), "<br/>")}{c}')
    for e in f["edges"]:
        arrow = f'-->|{e["label"]}|' if e.get("label") else "-->"
        lines.append(f'    {e["from"]} {arrow} {e["to"]}')
    for n in f["nodes"]:
        style = STYLE.get(n["kind"])
        if style:
            lines.append(f'    style {n["id"]} {style}')
    return "\n".join(lines)


def measure(features):
    """모든 트리를 한 번에 렌더해 (폭, 높이)를 돌려준다. 실패하면 None."""
    if not os.path.exists(MMDC):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        md = os.path.join(tmp, "all.md")
        with open(md, "w", encoding="utf-8") as fp:
            for f in features:
                fp.write("```mermaid\n" + mermaid(f, f.get("_dir", "TD")) + "\n```\n\n")
        out = os.path.join(tmp, "out.md")
        r = subprocess.run([MMDC, "-q", "-p", PUPPETEER, "-c", MERMAID_CONFIG, "-i", md, "-o", out],
                           capture_output=True, text=True)
        if r.returncode:
            print(r.stderr, file=sys.stderr)
            return None
        sizes = []
        for i in range(1, len(features) + 1):
            svg = open(os.path.join(tmp, f"out-{i}.svg"), encoding="utf-8").read()
            w, h = map(float, re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg).groups())
            sizes.append((w, h))
        return sizes


def guess(f):
    """mmdc 가 없을 때의 어림 — 잎 수로 폭, 깊이로 높이."""
    leaves = len({n["id"] for n in f["nodes"]} - {e["from"] for e in f["edges"]})
    depth, frontier, seen = 0, {f["nodes"][0]["id"]}, set()
    while frontier:
        seen |= frontier
        frontier = {e["to"] for e in f["edges"] if e["from"] in frontier} - seen
        depth += 1
    return leaves * 190, depth * 120


AREA = {"member": "🔐 회원", "public": "🌐 공개", "backdoor": "🛠 백도어", "system": "⚙️ 시스템"}


# 캔버스 색 프리셋(1 빨강 · 2 주황 · 3 노랑 · 4 초록 · 5 청록 · 6 보라). 회원은 기본색
AREA_COLOR = {"public": "4", "backdoor": "2", "system": "6"}
CARD_TOP = 110   # 구역 그룹 위쪽에서 카드까지 — 카드 그룹 라벨이 들어갈 자리
FRAME_PAD = 16   # 카드와 카드 그룹 테두리 사이


def card_label(f):
    area = AREA.get(f.get("area"), "")
    return f"{area.split(' ')[0] + ' ' if area else ''}{f['title']}"


def rows_of(section):
    """구역의 카드를 줄 단위로 나눈다.

    features 의 항목이 리스트면 그 리스트가 한 줄이다(예: 서식 하나의 PDF·DOCX·XLSX 를 한 줄에).
    문자열이 이어지면 ROW_MAX 개씩 끊어 줄을 만든다.
    """
    rows, flat = [], []
    for item in section.get("features", []):
        if isinstance(item, list):
            if flat:
                rows += [flat[i:i + ROW_MAX] for i in range(0, len(flat), ROW_MAX)]
                flat = []
            rows.append(item)
        else:
            flat.append(item)
    if flat:
        rows += [flat[i:i + ROW_MAX] for i in range(0, len(flat), ROW_MAX)]
    return rows


def ids_of(section):
    return [i for row in rows_of(section) for i in row]


def card(f):
    area = AREA.get(f.get("area"), "")
    head = f"## {area + ' · ' if area else ''}{f['title']}"
    if f.get("endpoint"):
        head += f"\n`{f['endpoint']}`"
    return f"{head}\n{f.get('summary', '')}\n\n```mermaid\n{mermaid(f)}\n```"


def render(src_dir):
    meta = json.load(open(os.path.join(src_dir, "meta.json"), encoding="utf-8"))
    feats = {}
    for name in os.listdir(src_dir):
        if name.endswith(".json") and name != "meta.json":
            f = json.load(open(os.path.join(src_dir, name), encoding="utf-8"))
            feats[f["id"]] = f
    placed = [i for s in meta["sections"] for i in ids_of(s)]
    loose = sorted(set(feats) - set(placed))
    sections = meta["sections"] + ([{"title": "미분류", "features": loose}] if loose else [])

    order = [feats[i] for s in sections for i in ids_of(s) if i in feats]
    sizes = measure(order) or [guess(f) for f in order]
    size = {}
    for f, (w, h) in zip(order, sizes):
        cw = max(MIN_W, int(w * SCALE) + PAD_W)
        size[f["id"]] = (cw, int(h * SCALE) + head_height(f, cw) + PAD_H)

    # 범례 — 글 대신 실제 트리와 같은 모양·색으로 그린다
    (lw, lh), = measure([dict(LEGEND, _dir="LR")]) or [(1100, 260)]
    lw, lh = int(lw * SCALE) + PAD_W, int(lh * SCALE) + 130 + PAD_H
    head_h = 160
    canvases = []
    for s in sections:
        count = sum(1 for i in ids_of(s) if i in feats)
        if not count and not s.get("pending"):
            continue
        head = (f"# {meta['name']} 기능맵 · {s['title']}\n"
                f"기준 `{meta.get('targetRef', 'origin/main')}` @ `{meta['baseCommit']}` · {meta['sprint']}")
        nodes = [{"id": nid("header", s["title"]), "type": "text", "text": head,
                  "x": 0, "y": 0, "width": 760, "height": head_h},
                 {"id": nid("legend", s["title"]), "type": "text",
                  "text": "## 읽는 법\n" + LEGEND_NOTE + "\n```mermaid\n" + mermaid(LEGEND, "LR") + "\n```",
                  "x": 800, "y": 0, "width": lw, "height": lh}]
        top, x = max(head_h, lh) + SECTION_GAP, FRAME_PAD
        for row in rows_of(s):
            x, row_h = FRAME_PAD, 0
            for fid in row:
                if fid not in feats:
                    continue
                f, (w, h) = feats[fid], size[fid]
                nodes.append({"id": nid(fid), "type": "text", "text": card(f),
                              "x": x, "y": top + CARD_TOP, "width": w, "height": h})
                # 카드마다 그룹을 씌운다 — 그룹 라벨은 축소해도 화면 크기가 유지돼 멀리서도 이름이 읽힌다
                frame = {"id": nid("frame", fid), "type": "group", "label": card_label(f),
                         "x": x - FRAME_PAD, "y": top + CARD_TOP - FRAME_PAD,
                         "width": w + 2 * FRAME_PAD, "height": h + 2 * FRAME_PAD}
                if AREA_COLOR.get(f.get("area")):
                    frame["color"] = AREA_COLOR[f["area"]]
                nodes.append(frame)
                x, row_h = x + w + CARD_GAP, max(row_h, h)
            if row_h:
                top += row_h + 2 * FRAME_PAD + ROW_GAP
                x = FRAME_PAD
        if s.get("pending"):
            text = "## " + s["title"] + "\n" + "\n".join(f"- {p}" for p in s["pending"])
            h = 100 + 34 * len(s["pending"])
            nodes.append({"id": nid("pending", s["title"]), "type": "text", "text": text,
                          "x": x, "y": top + CARD_TOP, "width": 420, "height": h, "color": "5"})
        canvases.append((s["title"], {"nodes": nodes, "edges": []}, count))
    return canvases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src_dir")
    ap.add_argument("--out", required=True, help="캔버스를 둘 폴더. 구역(도메인)마다 <구역>.canvas 한 장")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for title, canvas, n in render(a.src_dir):
        path = os.path.join(a.out, title.replace("/", "-") + ".canvas")
        with open(path, "w", encoding="utf-8") as fp:
            json.dump(canvas, fp, ensure_ascii=False, indent="\t")
        print(f"{path}: 트리 {n}개", file=sys.stderr)


if __name__ == "__main__":
    main()
