"""실행 진입점.

  python -m blogauto login              네이버 로그인(최초 1회, 풀렸을 때)
  python -m blogauto run                오늘 분 1편 작성 + 업로드 (스케줄러가 호출)
  python -m blogauto preview            업로드 없이 원고+이미지+미리보기 HTML만 생성
  옵션: --video <영상ID>  특정 영상 지정 / --force  오늘 이미 올렸어도 실행
"""
from __future__ import annotations

import argparse
import json
import traceback
from datetime import date, datetime
from pathlib import Path

from . import render, writer, youtube
from .config import LOG_DIR, WORK_DIR, already_ran_today, load_config, load_state, save_state


def prepare(cfg: dict, state: dict, video_id: str | None, video_file: str | None = None):
    youtube.COOKIES_FROM_BROWSER = cfg["youtube"].get("cookies_from_browser") or None
    if video_id is None:
        print("채널 영상 목록 확인 중...")
        videos = youtube.list_channel_videos(cfg["youtube"]["channel_url"])
        picked = youtube.pick_next_video(videos, set(state["posts"]), cfg["youtube"])
        if not picked:
            raise SystemExit("블로그로 만들 새 영상이 없습니다.")
        video_id = picked["id"]

    work = WORK_DIR / video_id
    work.mkdir(parents=True, exist_ok=True)
    video = youtube.get_video(video_id)
    print(f"대상 영상: {video.title} ({video.url})")

    post_path = work / "post.json"
    if post_path.exists():
        post = json.loads(post_path.read_text(encoding="utf-8"))
        print("기존 원고 재사용")
    else:
        print("자막 가져오는 중...")
        transcript = youtube.get_transcript(video_id, work)
        (work / "transcript.txt").write_text(transcript, encoding="utf-8")
        print("Claude 로 원고 작성 중... (1~3분)")
        post = writer.write_post(video, transcript, cfg)
        post_path.write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")

    print("영상 다운로드 + 장면 캡처 중...")
    vpath = Path(video_file) if video_file else _local_original(cfg, video_id) or youtube.download_video(video_id, work)
    images = []
    for i, b in enumerate(x for x in post["blocks"] if x["type"] == "image"):
        out = work / f"img_{i + 1:02d}.png"
        images.append(youtube.capture_frame(vpath, float(b["timestamp_sec"]), out, video.duration))

    url = video.url if cfg["post"].get("include_video_link", True) else None
    segs = render.build_segments(post, images, url, cfg["post"].get("footer_links"))
    preview = render.write_preview(post, segs, work / "preview.html")
    print(f"제목: {post['title']}")
    print(f"본문 {render.body_char_count(segs)}자, 이미지 {len(images)}장, 태그 {len(post['tags'])}개")
    print(f"미리보기: {preview}")
    return post, images, segs, video


def _local_original(cfg: dict, video_id: str) -> Path | None:
    """youtube.local_video_dir 에 파일명에 영상 ID가 들어간 원본이 있으면 그걸 사용."""
    d = cfg["youtube"].get("local_video_dir")
    if not d:
        return None
    for f in Path(d).expanduser().rglob(f"*{video_id}*"):
        if f.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
            return f
    return None


def cmd_run(args, preview_only: bool) -> None:
    cfg = load_config()
    state = load_state()
    if not preview_only and not args.force and already_ran_today(state):
        print("오늘은 이미 발행했습니다. (--force 로 강제 실행)")
        return
    post, _images, segs, video = prepare(cfg, state, args.video, args.video_file)
    if preview_only:
        return

    from .naver import post_to_naver  # playwright 는 업로드 때만 필요

    print("네이버 블로그에 입력 중...")
    result = post_to_naver(post["title"], segs, post["tags"], cfg["naver"])
    state["posts"][video.id] = {
        "title": post["title"],
        "result": result,
        "video_title": video.title,
        "at": datetime.now().isoformat(timespec="seconds"),
    }
    state["last_run_date"] = date.today().isoformat()
    save_state(state)
    print(f"완료: {result}")


def cli() -> None:
    ap = argparse.ArgumentParser(prog="blogauto")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login")
    for name in ("run", "preview"):
        sp = sub.add_parser(name)
        sp.add_argument("--video", help="특정 유튜브 영상 ID")
        sp.add_argument("--video-file", help="캡처에 쓸 원본 영상 파일 경로(다운로드 생략)")
        sp.add_argument("--force", action="store_true")
    args = ap.parse_args()

    if args.cmd == "login":
        from .naver import login_interactive

        login_interactive()
        return
    try:
        cmd_run(args, preview_only=args.cmd == "preview")
    except Exception:
        LOG_DIR.mkdir(exist_ok=True)
        with open(LOG_DIR / "errors.log", "a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.now():%Y-%m-%d %H:%M:%S} ===\n{traceback.format_exc()}")
        raise
