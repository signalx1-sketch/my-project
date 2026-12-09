"""내원안내 통합: 원본 세 편에서 쓸 구간(내원안내_통합_segments.SEGMENTS)을 이어 붙여 combined.mp4를 만든다.

- 원본 아래 구워진 큰 자막 띠(화면 높이 83% 아래)는 흐림+어둡게 덮는다 (우리 자막을 새로 얹는다).
- v2 비용 파트 오른쪽에 뜨는 다른 피부과 이벤트 가격표(광고)는 오른쪽 절반을 세게 흐린다.
  광고 구간은 오른쪽 위 청록 판으로 찾는다 (v2 434~543초, 607.5~625초).

  python examples/내원안내_통합_build.py 원본폴더(v1.mp4 v2.mp4 v3.mp4) 출력.mp4

원본은 드라이브 '유튜브원본및 기본ppt대본' 폴더 (v1 1vH9vW5ADAhKVgtYtJIpEbpVsch4cBJBO,
v2 175ho1EtU7UyX8bngNczL8--dd4BjIAj8, v3 14eR7R40Nwm1cUwefN_7zfwt0H2w7gjyr).
2026-12-09: 컨테이너 교체로 scratchpad의 build.py를 잃어 레포로 옮겨 다시 만들었다.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 내원안내_통합_segments import SEGMENTS  # noqa: E402

BAND_Y = 0.83                                   # 이 아래가 구워진 자막 띠
AD = {"v2": [(434.0, 543.0), (607.5, 625.0)]}   # 원본 초
AD_X = 0.52                                     # 광고 판은 화면 오른쪽 이만큼부터


def ad_enable(src: str, a: float, b: float) -> str | None:
    wins = [(max(s, a) - a, min(e, b) - a) for s, e in AD.get(src, []) if s < b and a < e]
    if not wins:
        return None
    return "+".join(f"between(t,{s:.2f},{e:.2f})" for s, e in wins)


def main(src_dir: str, out: str):
    tmp = Path(tempfile.mkdtemp(prefix="combine_", dir=os.path.dirname(os.path.abspath(out))))
    parts = []
    for k, (src, a, b, _part) in enumerate(SEGMENTS):
        f = (f"[0:v]split[m][c];[c]crop=iw:ih*{1 - BAND_Y}:0:ih*{BAND_Y},boxblur=22:2,eq=brightness=-0.28[band];"
             f"[m][band]overlay=0:H*{BAND_Y}[v0]")
        en = ad_enable(src, a, b)
        if en:
            f += (f";[v0]split[m2][c2];[c2]crop=iw*{1 - AD_X}:ih*{BAND_Y}:iw*{AD_X}:0,boxblur=40:3,eq=brightness=-0.15[ad];"
                  f"[m2][ad]overlay=W*{AD_X}:0:enable='{en}'[v]")
        else:
            f += ";[v0]null[v]"
        p = tmp / f"p{k:02d}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", f"{src_dir}/{src}.mp4",
                        "-filter_complex", f, "-map", "[v]", "-map", "0:a", "-r", "30", "-c:v", "libx264", "-preset", "fast",
                        "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(p)], check=True)
        parts.append(p)
        print(f"  {k + 1}/{len(SEGMENTS)} {src} {a:.1f}-{b:.1f}" + (" (광고 흐림)" if en else ""))
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", out], check=True)
    for p in parts:
        p.unlink()
    lst.unlink()
    tmp.rmdir()
    print("→", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
