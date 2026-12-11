"""전체 인식(words.json)의 단어 시각을 조각 재인식(chunk_reasr.py의 chunks.tsv) 시각에 맞춘다.

전체 인식은 글자는 정확하지만 단어 시각이 쉼을 끼고 1~3초씩 밀린다 (2026-12-11 환절기_고리: '틈은'이 실제
385초인데 382초로 적혀, 계획 cut이 살릴 단어까지 지웠다). 조각은 무음에서 끊었으므로 조각 시작·끝은 정확하다.
두 글자열을 맞춰 단어마다 조각 안의 글자 위치로 시각을 다시 매긴다 (조각 안은 글자 수 비례).

    python scripts/retime_words.py work/words.json chunks.tsv   # words.json을 고치고 원본은 words.orig.json
"""
import difflib
import json
import re
import shutil
import sys
from pathlib import Path

KEEP = re.compile(r"[0-9A-Za-z가-힣]")


def main(words_path: str, chunks_path: str) -> None:
    wp = Path(words_path)
    words = json.loads(wp.read_text(encoding="utf-8"))
    # 조각 글자마다 [시작, 끝]
    cc, ct = [], []
    for line in Path(chunks_path).read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if len(p) < 4:
            continue
        s, e = float(p[0]), float(p[1])
        chars = [c for c in p[3] if KEEP.match(c)]
        n = len(chars)
        for i, c in enumerate(chars):
            cc.append(c)
            ct.append((s + i / n * (e - s), s + (i + 1) / n * (e - s)))
    # 전체 인식 글자마다 단어 번호
    fc, fw = [], []
    for k, w in enumerate(words):
        for c in w["w"]:
            if KEEP.match(c):
                fc.append(c)
                fw.append(k)
    sm = difflib.SequenceMatcher(None, "".join(fc), "".join(cc), autojunk=False)
    span = {}
    for a, b, n in sm.get_matching_blocks():
        for i in range(n):
            k = fw[a + i]
            t0, t1 = ct[b + i]
            lo, hi = span.get(k, (t0, t1))
            span[k] = (min(lo, t0), max(hi, t1))
    moved = 0
    for k, w in enumerate(words):
        if k in span:
            s, e = span[k]
            if abs(s - w["s"]) > 0.4:
                moved += 1
            w["s"], w["e"] = round(s, 2), round(e, 2)
    # 맞춰지지 않은 단어는 앞뒤 단어 사이에 끼운다
    for k, w in enumerate(words):
        if k not in span:
            prev = words[k - 1]["e"] if k else w["s"]
            nxt = next((words[j]["s"] for j in range(k + 1, len(words)) if j in span), w["e"])
            w["s"], w["e"] = round(prev, 2), round(max(prev + 0.05, min(nxt, prev + 0.4)), 2)
    for k in range(1, len(words)):  # 순서 보장
        if words[k]["s"] < words[k - 1]["s"]:
            words[k]["s"] = words[k - 1]["s"]
        if words[k]["e"] < words[k]["s"]:
            words[k]["e"] = words[k]["s"] + 0.05
    bak = wp.with_name(wp.stem + ".orig.json")
    if not bak.exists():
        shutil.copy(wp, bak)
    wp.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    print(f"단어 {len(words)}개, 조각과 맞춘 단어 {len(span)}개, 0.4초 넘게 옮긴 단어 {moved}개")


if __name__ == "__main__":
    main(*sys.argv[1:3])
