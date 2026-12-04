"""원고(JSON) → 에디터에 넣을 순서대로의 조각 목록 + 검토용 HTML 미리보기."""
from __future__ import annotations

import html
import re
from pathlib import Path


def _inline(text: str) -> str:
    """**굵게** 만 허용하고 나머지는 이스케이프."""
    esc = html.escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc)


def _plain(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


def build_segments(post: dict, image_paths: list[Path], video_url: str | None,
                   footer_links: list[dict] | None = None) -> list[dict]:
    """
    조각 종류
      {"kind": "html", "html": ..., "text": ...}   텍스트(붙여넣기)
      {"kind": "image", "path": Path}               이미지 업로드
    """
    segs: list[dict] = []

    def para(text: str, tag: str = "p") -> None:
        segs.append({"kind": "html", "html": f"<{tag}>{_inline(text)}</{tag}>", "text": _plain(text)})

    para(post["summary_answer"])
    img_i = 0
    for b in post["blocks"]:
        t = b["type"]
        if t == "heading":
            segs.append({"kind": "html", "html": f"<h3><b>{html.escape(b['text'])}</b></h3>", "text": b["text"],
                         "heading": True})
        elif t == "paragraph":
            para(b["text"])
        elif t == "quote":
            segs.append({"kind": "html", "html": f"<blockquote>{_inline(b['text'])}</blockquote>",
                         "text": _plain(b["text"])})
        elif t == "list":
            items = b.get("items") or []
            if items:
                lis = "".join(f"<li>{_inline(i)}</li>" for i in items)
                segs.append({"kind": "html", "html": f"<ul>{lis}</ul>",
                             "text": "\n".join("• " + _plain(i) for i in items)})
        elif t == "image" and img_i < len(image_paths):
            segs.append({"kind": "image", "path": image_paths[img_i]})
            if b.get("caption"):
                para(f"▲ {b['caption']}")
            img_i += 1

    if post.get("faq"):
        segs.append({"kind": "html", "html": "<h3><b>자주 묻는 질문</b></h3>", "text": "자주 묻는 질문", "heading": True})
        for qa in post["faq"]:
            para(f"**Q. {qa['q']}**")
            para(f"A. {qa['a']}")
    if post.get("closing"):
        para(post["closing"])
    if video_url:
        para(f"▶ 영상으로 자세히 보기: {video_url}")
    for link in footer_links or []:
        if link.get("url"):
            para(f"▶ {link['label']}: {link['url']}")
    return segs


def write_preview(post: dict, segs: list[dict], out: Path) -> Path:
    parts = [
        "<!DOCTYPE html><html lang='ko'><meta charset='utf-8'>",
        f"<title>{html.escape(post['title'])}</title>",
        "<style>body{max-width:720px;margin:40px auto;font:17px/1.8 sans-serif;color:#222;padding:0 16px}"
        "img{max-width:100%;border-radius:6px}h3{margin-top:2em}blockquote{border-left:4px solid #03c75a;"
        "margin:1em 0;padding:.2em 1em;color:#555}.tags span{display:inline-block;margin:2px;padding:2px 8px;"
        "background:#eef;border-radius:12px;font-size:14px}.alt{color:#777;font-size:14px}</style>",
        f"<h1>{html.escape(post['title'])}</h1>",
        "<p class='alt'>제목 후보: " + " / ".join(html.escape(t) for t in post.get("title_alternatives", [])) + "</p>",
        f"<p class='alt'>메인 키워드: {html.escape(post.get('main_keyword', ''))}</p><hr>",
    ]
    for s in segs:
        if s["kind"] == "html":
            parts.append(s["html"])
        else:
            parts.append(f"<p><img src='{s['path'].name}'></p>")
    parts.append("<hr><div class='tags'>" + "".join(f"<span>#{html.escape(t)}</span>" for t in post["tags"]) + "</div>")
    out.write_text("\n".join(parts), encoding="utf-8")
    return out


def body_char_count(segs: list[dict]) -> int:
    return sum(len(s["text"]) for s in segs if s["kind"] == "html")
