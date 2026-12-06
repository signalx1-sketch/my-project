"""드라이브 업로드용(커넥터 한도 약 7.5MB)으로 완성본을 7MB 아래로 다시 압축.

  python story_anim/compress_for_upload.py <완성본.mp4> [...]
  → 같은 폴더에 <이름>_업로드.mp4 를 만들고 크기·sha256·경로를 출력 (드라이브 create_file의 파일 참조용).
원본 고화질 파일은 그대로 둔다. 인스타가 릴스를 어차피 다시 압축하므로 차이는 거의 없음.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

LIMIT = 6.8 * 1024 * 1024   # 여유를 두고 6.8MB 목표


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def compress(src: Path) -> Path:
    out = src.with_name(src.stem + "_업로드.mp4")
    d = dur(src)
    kbps = int(LIMIT * 8 / d / 1000) - 128 - 40     # 오디오 128k + 컨테이너 여유
    for k in (kbps, int(kbps * .9), int(kbps * .8)):
        log = str(out.with_suffix(".log"))
        common = ["-c:v", "libx264", "-preset", "slow", "-b:v", f"{k}k", "-maxrate", f"{int(k * 1.5)}k",
                  "-bufsize", f"{k * 2}k", "-pix_fmt", "yuv420p", "-passlogfile", log]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), *common, "-pass", "1", "-an", "-f", "mp4",
                        "/dev/null"], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), *common, "-pass", "2", "-c:a", "aac",
                        "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
        if out.stat().st_size < LIMIT:
            break
    for f in out.parent.glob(out.stem + ".log*"):
        f.unlink()
    return out


if __name__ == "__main__":
    for a in sys.argv[1:]:
        o = compress(Path(a))
        h = hashlib.sha256(o.read_bytes()).hexdigest()
        print(f"{o.stat().st_size / 1048576:.2f}MB sha256:{h}:{o.resolve()}")
