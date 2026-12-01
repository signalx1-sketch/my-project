"""효과음 — 외부 음원 없이 ffmpeg로 합성 (저작권 걱정 없음).

whoosh: 원본의 떨어진 구간이 이어질 때 (장면 전환)
ding:   비포앤애프터 사진이 뜰 때
pop:    첫 화면 상단 문구가 튀어나올 때
"""
import subprocess
from pathlib import Path

from .config import DATA_DIR

SFX_DIR = DATA_DIR / "sfx"

# lavfi 소스 → 48kHz 스테레오 wav
RECIPES = {
    "whoosh": ("anoisesrc=d=0.45:c=pink:a=0.8,highpass=f=300,lowpass=f=5000,"
               "afade=t=in:d=0.28:curve=exp,afade=t=out:st=0.28:d=0.17"),
    "ding": ("sine=f=1568:d=0.8[a];sine=f=3136:d=0.8,volume=0.35[b];[a][b]amix=inputs=2:normalize=0,"
             "afade=t=out:st=0.01:d=0.79:curve=exp"),
    "pop": "sine=f=880:d=0.09,afade=t=in:d=0.005,afade=t=out:st=0.01:d=0.08",
}


def sfx_path(name: str) -> Path:
    """효과음 파일 (없으면 만들어 둠)."""
    out = SFX_DIR / f"{name}.wav"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-filter_complex",
                        RECIPES[name] + ",aformat=sample_rates=48000:channel_layouts=stereo",
                        str(out)], check=True)
    return out


def sfx_events(parts, photo_times: list[float], *, jump_gap: float = 1.0) -> list[tuple[str, float]]:
    """(효과음 이름, 결과 영상 기준 시각) 목록.
    원본에서 jump_gap초 이상 건너뛴 곳만 '장면 전환'으로 보고 whoosh (말 사이 공백 컷은 제외)."""
    events = [("pop", 0.05)]
    t = 0.0
    for prev, cur in zip(parts, parts[1:]):
        t += prev.dur
        if abs(cur.start - prev.end) >= jump_gap:
            events.append(("whoosh", max(0.0, t - 0.22)))
    events += [("ding", pt) for pt in photo_times]
    return events
