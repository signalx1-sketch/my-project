"""내원안내 통합 v10 (2026-12-10 사용자): v9 위에 세 가지만 고친다.
1) '25만 원입니다' 클론 목소리가 앞뒤보다 작다 (-23 LUFS vs -16/-14): 그 구간만 키운다.
2) 가격 카드가 다음 카드에 밀려 나가는 0.4초(push) 동안 예전 '18만 원'이 보였다: 밀려 나가는 왼쪽 부분을 25만 원 화면으로 덮는다.
3) 7:14 내원 치료 사례 비포·애프터 사진이 작다: 화면 가득 크게 다시 그린 카드로 덮는다 (밀려 나가는 0.4초 포함).
push 전환은 broll.overlay_filters와 같은 식: 들어오는 카드 왼쪽 끝 x = W*(1-(t-t0)/0.4)^3, 그 왼쪽은 나가는 카드가 그대로 보인다.
  python3 examples/내원안내_통합_v10_fix.py v9.mp4 case_strip.jpg 출력.mp4"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
FONT = str(ROOT / "assets" / "fonts" / "Pretendard-Bold.otf")
W, H, SUB_Y, FPS, TRANS = 1920, 1080, 880, 30, 0.4
TTS = (1025.08, 1026.11, 7.0)          # v9 시각, 키울 dB
CASE = (431.917, 438.767)              # 사례 카드가 혼자 떠 있는 구간 (v9), 끝 = 다음 카드 push 시작
PRICE_PUSH = 1031.333                  # 가격 카드 → 다음 카드 push 시작 (v9, 프레임 차이로 확인)


def frames(path, ss, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ss:.4f}", "-i", path, "-frames:v", str(n), "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).copy()


def case_card(strip: Path, bg_frame: np.ndarray, out: Path):
    """어두운 카드 바탕(원래 카드의 빈 아래쪽 빛깔) 위에 사례 사진을 화면 폭 가득. 자막 자리(아래)는 투명."""
    # 원래 카드 화면을 흐리면 작은 사진 자리가 뿌옇게 남는다: 카드 바탕과 같은 어두운 색에 왼쪽 위 초록 빛만 은은하게
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array(bg_frame[40:120, 1500:1800].reshape(-1, 3).mean(0), np.float32)
    glow = np.exp(-(((xx - 200) / 700) ** 2 + ((yy - 120) / 420) ** 2))[..., None] * np.array([6, 22, 12], np.float32)
    bg = Image.fromarray((base + glow).clip(0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(bg)
    im = Image.open(strip).convert("RGB")
    tw = 1760; th = round(im.height * tw / im.width)
    im = im.resize((tw, th), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
    x, y = (W - tw) // 2, 190
    sh = Image.new("RGBA", (tw + 60, th + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 30, tw + 30, th + 30), 22, fill=(0, 0, 0, 180))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)), (x - 30, y - 18))
    d.rounded_rectangle((x - 10, y - 10, x + tw + 10, y + th + 10), 20, fill=(255, 255, 255, 255))
    m = Image.new("L", (tw, th), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, tw, th), 14, fill=255)
    bg.paste(im, (x, y), m)
    f = ImageFont.truetype(FONT, 58); f2 = ImageFont.truetype(FONT, 46)
    d.text((x, 80), "내원 치료 사례", font=f, fill=(255, 255, 255))
    for lab, cx, col in (("치료 전", x + tw // 4, (255, 255, 255)), ("치료 후", x + 3 * tw // 4, (46, 204, 113))):
        w_ = d.textlength(lab, font=f2)
        d.rounded_rectangle((cx - w_ / 2 - 28, y + th + 30, cx + w_ / 2 + 28, y + th + 100), 35, fill=(0, 0, 0, 170))
        d.text((cx - w_ / 2, y + th + 40), lab, font=f2, fill=col)
    a = np.full((H, W), 255, np.uint8)
    for yy in range(SUB_Y, H):
        a[yy] = max(0, 255 - (yy - SUB_Y) * 255 // 40)
    bg.putalpha(Image.fromarray(a))
    bg.save(out)
    return np.array(bg)


def push_patch(v9, t0, rep_rgba, out):
    """push 0.4초 동안 나가는 카드 쪽(왼쪽)을 rep로 바꾼 클립. 자막 줄(아래)은 원래 프레임 그대로."""
    n = round(TRANS * FPS) + 1
    F = frames(v9, t0, n)
    rep = rep_rgba[..., :3].astype(np.float32); al = rep_rgba[..., 3:4].astype(np.float32) / 255
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for i, f in enumerate(F):
        t = i / FPS
        xb = int(round(W * max(0.0, 1 - t / TRANS) ** 3))
        g = f.astype(np.float32)
        g[:, :xb] = rep[:, :xb] * al[:, :xb] + g[:, :xb] * (1 - al[:, :xb])
        p.stdin.write(g.clip(0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    return n / FPS


def dur(v):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v],
                                capture_output=True, text=True).stdout)


def main(v9, strip, out):
    tmp = Path(out).parent / "v10_tmp"; tmp.mkdir(exist_ok=True)
    # 사례 카드: 원래 카드 화면 한 장을 바탕 빛깔로 쓴다
    ref = frames(v9, CASE[0] + 1.0, 1)[0]
    card = case_card(Path(strip), ref, tmp / "case_big.png")
    d_case = push_patch(v9, CASE[1], card, tmp / "case_push.mp4")
    # 가격 카드: push 바로 앞 프레임(25만 원)을 나가는 쪽에 쓴다
    rep = frames(v9, PRICE_PUSH - 2 / FPS, 1)[0]
    rep = np.dstack([rep, np.full((H, W), 255, np.uint8)]); rep[SUB_Y:, :, 3] = 0
    d_price = push_patch(v9, PRICE_PUSH, rep, tmp / "price_push.mp4")
    a, b, g = TTS
    G = 10 ** (g / 20)
    vol = (f"volume='1+{G - 1:.4f}*clip((t-{a})/0.02,0,1)*clip(({b}-t)/0.02,0,1)':eval=frame")
    fc = (f"[1:v]format=rgba,setpts=PTS-STARTPTS+{CASE[0]}/TB[cc];[0:v][cc]overlay=0:0:eof_action=pass:enable='between(t,{CASE[0]:.3f},{CASE[1] - 0.001:.3f})'[v1];"
          f"[2:v]setpts=PTS-STARTPTS+{CASE[1]}/TB[cp];[v1][cp]overlay=0:0:eof_action=pass:enable='between(t,{CASE[1]:.3f},{CASE[1] + d_case - 0.001:.3f})'[v2];"
          f"[3:v]setpts=PTS-STARTPTS+{PRICE_PUSH}/TB[pp];[v2][pp]overlay=0:0:eof_action=pass:enable='between(t,{PRICE_PUSH:.3f},{PRICE_PUSH + d_price - 0.001:.3f})'[v];"
          f"[0:a]asetnsamples=n=256,{vol}[a]")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", v9, "-loop", "1", "-framerate", str(FPS), "-t", f"{CASE[1] - CASE[0]:.3f}", "-i", str(tmp / "case_big.png"),
                    "-i", str(tmp / "case_push.mp4"), "-i", str(tmp / "price_push.mp4"), "-filter_complex", fc,
                    "-map", "[v]", "-map", "[a]", "-t", f"{dur(v9):.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
