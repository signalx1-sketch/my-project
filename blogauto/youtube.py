"""유튜브: 영상 목록, 메타데이터, 자막, 영상 다운로드, 프레임 캡처."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yt_dlp
from PIL import Image, ImageStat


@dataclass
class Video:
    id: str
    title: str
    url: str
    description: str = ""
    duration: int = 0
    upload_date: str = ""
    tags: list[str] = field(default_factory=list)
    chapters: list[dict] = field(default_factory=list)


# config.yaml 의 youtube.cookies_from_browser (예: "chrome") 가 있으면 main 에서 설정
COOKIES_FROM_BROWSER: str | None = None


def _ydl(extra: dict | None = None) -> yt_dlp.YoutubeDL:
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    if COOKIES_FROM_BROWSER:
        opts["cookiesfrombrowser"] = (COOKIES_FROM_BROWSER,)
    opts.update(extra or {})
    return yt_dlp.YoutubeDL(opts)


def list_channel_videos(channel_url: str) -> list[dict]:
    """채널의 '동영상' 탭 목록(쇼츠 제외). 최신순으로 반환."""
    url = channel_url.rstrip("/")
    if not url.endswith("/videos"):
        url += "/videos"
    with _ydl({"extract_flat": "in_playlist"}) as ydl:
        info = ydl.extract_info(url, download=False)
    out = []
    for e in info.get("entries") or []:
        if e and e.get("id"):
            out.append({"id": e["id"], "title": e.get("title", ""), "duration": e.get("duration") or 0})
    return out


def pick_next_video(videos: list[dict], posted_ids: set[str], cfg_yt: dict) -> dict | None:
    exclude = set(cfg_yt.get("exclude_ids") or []) | posted_ids
    min_dur = int(cfg_yt.get("min_duration_sec", 0))
    candidates = [v for v in videos if v["id"] not in exclude and (not v["duration"] or v["duration"] >= min_dur)]
    if cfg_yt.get("order", "newest") == "oldest":
        candidates.reverse()
    return candidates[0] if candidates else None


def get_video(video_id: str) -> Video:
    url = f"https://www.youtube.com/watch?v={video_id}"
    with _ydl() as ydl:
        info = ydl.extract_info(url, download=False)
    return Video(
        id=video_id,
        title=info.get("title", ""),
        url=url,
        description=info.get("description", "") or "",
        duration=int(info.get("duration") or 0),
        upload_date=info.get("upload_date", "") or "",
        tags=info.get("tags") or [],
        chapters=info.get("chapters") or [],
    )


def _fmt_ts(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 60:02d}:{sec % 60:02d}" if sec < 3600 else f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def _merge(snippets: list[tuple[float, str]], window: float = 20.0) -> str:
    """자막 조각을 약 20초 단위 줄로 묶어 '[mm:ss] 텍스트' 형태로."""
    lines, cur_start, buf = [], None, []
    for start, text in snippets:
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        if cur_start is None:
            cur_start = start
        if start - cur_start >= window and buf:
            lines.append(f"[{_fmt_ts(cur_start)}] {' '.join(buf)}")
            cur_start, buf = start, []
        buf.append(text)
    if buf:
        lines.append(f"[{_fmt_ts(cur_start)}] {' '.join(buf)}")
    return "\n".join(lines)


def _vtt_snippets(path: Path) -> list[tuple[float, str]]:
    out, last = [], ""
    ts_re = re.compile(r"(\d+):(\d+):(\d+)\.(\d+)\s+-->")
    start = None
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = ts_re.match(line)
        if m:
            h, mi, s, ms = map(int, m.groups())
            start = h * 3600 + mi * 60 + s + ms / 1000
            continue
        if start is None or not line.strip() or line.startswith(("WEBVTT", "Kind:", "Language:")):
            continue
        text = re.sub(r"<[^>]+>", "", line).strip()
        if text and text != last:  # 자동자막 중복 줄 제거
            out.append((start, text))
            last = text
    return out


def get_transcript(video_id: str, workdir: Path) -> str:
    """한국어 자막(수동 > 자동) 우선. 실패하면 yt-dlp 자막으로 재시도."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        fetched = YouTubeTranscriptApi().fetch(video_id, languages=["ko", "en"])
        snippets = [(s.start, s.text) for s in fetched]
        if snippets:
            return _merge(snippets)
    except Exception as e:  # noqa: BLE001 - 다음 방법으로 넘어감
        print(f"  자막 API 실패, yt-dlp 로 재시도: {type(e).__name__}")

    workdir.mkdir(parents=True, exist_ok=True)
    opts = {
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["ko", "en"],
        "subtitlesformat": "vtt",
        "outtmpl": str(workdir / "sub.%(ext)s"),
    }
    with _ydl(opts) as ydl:
        ydl.download([f"https://www.youtube.com/watch?v={video_id}"])
    for lang in ("ko", "en"):
        p = workdir / f"sub.{lang}.vtt"
        if p.exists():
            return _merge(_vtt_snippets(p))
    raise RuntimeError("자막을 찾지 못했습니다. 영상에 자막(자동 자막 포함)이 켜져 있는지 확인하세요.")


def download_video(video_id: str, workdir: Path) -> Path:
    """캡처용 영상(오디오 없이, 1080p 이하) 다운로드."""
    workdir.mkdir(parents=True, exist_ok=True)
    existing = list(workdir.glob("video.*"))
    if existing:
        return existing[0]
    opts = {
        "skip_download": False,
        "format": "bv*[height<=1080][ext=mp4]/bv*[height<=1080]/b[height<=1080]/b",
        "outtmpl": str(workdir / "video.%(ext)s"),
    }
    with _ydl(opts) as ydl:
        ydl.download([f"https://www.youtube.com/watch?v={video_id}"])
    files = [p for p in workdir.glob("video.*") if not p.name.endswith(".part")]
    if not files:
        raise RuntimeError("영상 다운로드 실패")
    return files[0]


def _too_dark_or_flat(img_path: Path) -> bool:
    with Image.open(img_path) as im:
        stat = ImageStat.Stat(im.convert("L"))
        return stat.mean[0] < 25 or stat.stddev[0] < 12  # 검은 화면/단색 화면


def capture_frame(video_path: Path, t: float, out_path: Path, duration: int) -> Path:
    """t초 프레임을 PNG로 저장. 검거나 단색이면 앞뒤로 조금씩 옮겨서 재시도."""
    for offset in (0, 2, -2, 5, -5, 9):
        tt = max(0.5, min(t + offset, max(duration - 1, 1)))
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{tt:.2f}", "-i", str(video_path),
             "-frames:v", "1", "-vf", "scale='min(1280,iw)':-2", str(out_path)],
            check=True,
        )
        if out_path.exists() and not _too_dark_or_flat(out_path):
            return out_path
    return out_path
