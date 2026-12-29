"""ffmpeg로 클립을 자르고 줌을 넣어 이어 붙인 뒤, 자막/효과음/배경음악을 입혀 최종 영상을 만든다."""
import os
import json
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import broll
from .timeline import FPS, Clip, Timeline

W, H = 1920, 1080
SR = 48000
OVERLAY_BATCH = 40  # 한 번에 얹는 자료·카드 수 (많으면 메모리 부족)
FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

# 효과음 (ffmpeg 필터로 직접 합성한다). 같은 소리가 반복되면 귀에 거슬려서 종류마다 변형을 여러 개 두고 돌려 쓴다.
SFX_SOURCES = {
    "whoosh": [
        "anoisesrc=color=pink:duration=0.5:amplitude=0.6:seed=1,highpass=f=500,lowpass=f=6000,"
        "afade=t=in:d=0.28:curve=exp,afade=t=out:st=0.28:d=0.22,volume=0.55",
        "anoisesrc=color=brown:duration=0.6:amplitude=0.7:seed=2,highpass=f=250,lowpass=f=3500,"
        "afade=t=in:d=0.36:curve=exp,afade=t=out:st=0.36:d=0.24,volume=0.7",
        "anoisesrc=color=white:duration=0.4:amplitude=0.4:seed=3,highpass=f=1200,lowpass=f=9000,"
        "afade=t=in:d=0.22:curve=exp,afade=t=out:st=0.22:d=0.18,volume=0.45",
    ],
    "pop": [
        "aevalsrc='0.5*sin(2*PI*(500+1100*exp(-35*t))*t)*exp(-28*t)':d=0.16",
        "aevalsrc='0.45*sin(2*PI*(380+700*exp(-30*t))*t)*exp(-24*t)':d=0.18",
        "aevalsrc='0.4*sin(2*PI*(900+900*exp(-45*t))*t)*exp(-34*t)':d=0.13",
    ],
    "ding": [
        "aevalsrc='0.35*(sin(2*PI*1318.5*t)+0.5*sin(2*PI*1975.5*t))*exp(-5*t)':d=0.9",
    ],
}
SFX_GAIN = {"whoosh": 0.6, "pop": 0.45, "ding": 0.5}
# earshot 효과음 파일 (assets/sfx, 정점 -3 dBFS로 만듦). 목소리 아래에 작게 깔리도록 줄인다
SFX_DIR = Path(__file__).resolve().parent.parent / "assets" / "sfx"
SFX_FILE_GAIN = {"whoosh": 0.22, "pop": 0.25, "ding": 0.2}


SFX_EVERY = 20.0      # 본편 효과음은 20초에 하나 꼴 (1분에 2~3개, 2026-10-30: 배경음악 대신 조금 더)
SFX_EDGE = 30.0       # 처음/끝 30초는 조금 더 자주 (인트로, 엔딩)
SFX_EDGE_EVERY = 6.0
INTRO_SFX = True      # 맨 앞 3~5초 임팩트 효과음 (assets/sfx/intro_*.wav)
SFX_PRIORITY = {"ding": 0, "whoosh": 1, "pop": 2}


# 중요한 화면 전환(파트 표지, 논문, 펀치, 댓글, 경고 카드)은 20초 솎기와 따로 8초 간격까지 소리를 낸다 (2026-11-24 사용자 요청)
SFX_KEY_EVERY = 8.0


def thin_sfx(events: list[tuple[float, str]], duration: float,
             key: list[tuple[float, str]] | None = None) -> list[tuple[float, str]]:
    """효과음이 너무 잦으면 거슬린다. 중요한 것(딩 > 휙 > 팝)부터 남기고 간격이 좁은 것은 뺀다.
    key: 중요한 전환의 효과음. 먼저 SFX_KEY_EVERY 간격으로 넣고, 나머지는 그 둘레를 피해 솎는다."""
    kept: list[tuple[float, str]] = []
    for t, kind in sorted(key or []):
        if all(abs(t - k) >= SFX_KEY_EVERY for k, _ in kept):
            kept.append((t, kind))
    for t, kind in sorted(events, key=lambda e: (SFX_PRIORITY.get(e[1], 9), e[0])):
        edge = t < SFX_EDGE or t > duration - SFX_EDGE
        gap = SFX_EDGE_EVERY if edge else SFX_EVERY
        if all(abs(t - k) >= gap for k, _ in kept):
            kept.append((t, kind))
    return sorted(kept)


OPENMONTAGE_DIRS = [os.environ.get("OPENMONTAGE_DIR", ""), str(Path.home() / "tools" / "OpenMontage"),
                    "/home/user/tools/OpenMontage"]


# 입 클릭(쩝, 짭 하는 짧은 충격음) 제거 + 배경 잡음 약하게 걷어내기. 말소리는 건드리지 않도록 약하게 건다
# 잡음 제거를 세게 걸거나(nr 10, 잡음 추적) 고음을 깎으면 목소리가 먹먹하고 물속처럼 들린다 (2026-10-26 지적)
MOUTH_NOISE_AF = "adeclick=w=55:o=75:t=2,afftdn=nr=6:nf=-45"


def clean_mouth_noise(speech: Path, out: Path) -> Path:
    run(["ffmpeg", "-v", "error", "-y", "-i", str(speech), "-af", MOUTH_NOISE_AF, "-ar", str(SR), "-ac", "2",
         "-c:a", "pcm_s16le", str(out)])
    print("  입 클릭, 잡음 정리")
    return out


# 목소리 다듬기: 저역 웅웅거림만 걷고 가볍게 압축한다. OpenMontage clean_speech 프리셋(게이트 + 13kHz 위 차단 +
# 압축 + 음량 보정)은 최종 음량 보정과 겹쳐 소리가 출렁이고 먹먹해서 쓰지 않는다
VOICE_AF = "highpass=f=70,acompressor=threshold=-22dB:ratio=2:attack=15:release=250:makeup=1.5"


def normalize_speech(speech: Path, out: Path, target: float = -14.0) -> Path:
    """음량을 재서 일정한 배율로 한 번에 올린 뒤 봉우리만 리미터로 누른다.
    loudnorm으로 바로 맞추면(한 번에, 또는 여유가 모자라 자동으로 바뀌면) 구간마다 음량이 오르내린다."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(speech), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re as _re
    m = _re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    gain = target - float(m[-1]) if m else 0.0
    run(["ffmpeg", "-v", "error", "-y", "-i", str(speech), "-af",
         f"volume={gain:.2f}dB,alimiter=limit=0.84:attack=5:release=80:level=false",
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out)])
    return out


def enhance_voice(speech: Path, out: Path) -> Path:
    """OpenMontage의 audio_enhance(VOICE_AF: 저역 정리, 가벼운 압축)로 목소리를 다듬는다.
    OpenMontage가 없으면 원본을 그대로 쓴다."""
    om = next((Path(d) for d in OPENMONTAGE_DIRS if d and (Path(d) / "tools" / "audio" / "audio_enhance.py").exists()), None)
    if om is None:
        return speech
    code = ("import sys,json;sys.path.insert(0,sys.argv[1]);from tools.audio.audio_enhance import AudioEnhance;"
            "r=AudioEnhance().execute({'input_path':sys.argv[2],'output_path':sys.argv[3],'custom_af':sys.argv[4],"
            "'audio_codec':'pcm_s16le'});print(json.dumps({'ok':r.success,'error':getattr(r,'error',None)}))")
    tmp = out.with_name(out.stem + "_om.wav")
    r = subprocess.run([sys.executable, "-c", code, str(om), str(speech), str(tmp), VOICE_AF],
                       capture_output=True, text=True, cwd=om)
    if r.returncode != 0 or not tmp.exists():
        print(f"  OpenMontage 음성 정리 실패, 원본 음성을 씁니다: {(r.stderr or r.stdout)[-300:]}")
        return speech
    # 편집기 기준(48kHz 스테레오)으로 맞춘다
    run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out)])
    tmp.unlink(missing_ok=True)
    print("  OpenMontage로 목소리 정리 (저역 정리, 가벼운 압축)")
    return out


def run(cmd: list[str]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg 실패: {' '.join(cmd[:8])} ...\n{r.stderr[-2000:]}")


def _zoom_filter(z: float) -> str:
    if z == 1.0:
        return f"scale={W}:{H}"
    # 얼굴이 화면 위쪽에 있으므로 세로는 위에서 35% 지점 기준으로 자른다
    return (f"crop=iw/{z}:ih/{z}:(iw-iw/{z})/2:(ih-ih/{z})*0.35,"
            f"scale={W}:{H}:flags=lanczos")


CLIP_FADE_OUT = 0.015


def render_clip(src: Path, c: Clip, i: int, work: Path, next_joined: bool) -> tuple[Path, Path]:
    # 파일명에 구간과 줌을 넣어서, 계획을 바꿔 다시 돌리면 바뀐 클립만 새로 만든다
    # 원본 파일 이름도 넣는다 (2026-12-12: 보정 세기를 바꿔도 예전 클립을 다시 써서 얼굴 보정 톤이 앞뒤로 달랐다)
    key = (f"{src.stem}_{i:04d}_{c.kind}_{round(c.src_start * 1000)}_{round(c.src_end * 1000)}_{round(c.zoom * 100)}"
           f"_{int(c.joined)}{int(next_joined)}_{round(c.speed * 100)}")
    v, a = work / f"v{key}.mp4", work / f"a{key}.wav"
    if v.exists() and a.exists():
        return v, a
    frames = round(c.dur * FPS)
    venc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-r", str(FPS), "-frames:v", str(frames), "-an"]
    if c.kind == "bumper":
        # 원본 첫 장면을 흐리고 어둡게 한 정지 화면 위에 제목을 띄운다
        vf = f"scale={W}:{H},boxblur=24:2,eq=brightness=-0.22:saturation=0.7,loop=-1:1:0"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{c.src_start}", "-i", str(src),
             "-vf", vf, *venc, str(v)])
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=stereo",
             "-t", f"{c.dur}", "-c:a", "pcm_s16le", str(a)])
        return v, a
    # 원본 끝을 넘는 클립(마지막 말의 여운)도 프레임 수가 모자라지 않게 마지막 장면을 늘려 둔다
    vf = _zoom_filter(c.zoom) + ",tpad=stop_mode=clone:stop_duration=2"
    if c.speed != 1.0:
        vf = f"setpts=(PTS-STARTPTS)/{c.speed},fps={FPS}," + vf
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{c.src_start}", "-i", str(src), "-t", f"{c.src_dur + 0.1}",
         "-vf", vf, *venc, str(v)])
    # 실제로 잘린 경계에만 짧은 페이드를 넣어 '틱' 소리를 막는다 (줌만 바뀌는 경계는 소리가 이어져야 한다)
    af = ([f"atempo={c.speed}"] if c.speed != 1.0 else []) + [f"apad", f"atrim=0:{c.dur}"]
    if not c.joined:
        af.append("afade=t=in:d=0.012")
    if not next_joined:
        # 끝 페이드는 짧게: 컷은 소리 골짜기(20~40ms)에 있어서 0.05초 페이드는 앞 낱말의 마지막 50ms를 줄여 말끝이 먹혔다
        # (2026-12-26 사용자 '아직도 말끄트머리 잘라먹는다'. 0.03 → 0.05로 늘린 게 오히려 나빴다)
        af.append(f"afade=t=out:st={max(0.0, c.dur - CLIP_FADE_OUT)}:d={CLIP_FADE_OUT}")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{c.src_start}", "-i", str(src), "-t", f"{c.src_dur}",
         "-vn", "-ac", "2", "-ar", str(SR), "-af", ",".join(af), "-c:a", "pcm_s16le", str(a)])
    return v, a


def _concat(files: list[Path], out: Path, extra: list[str]):
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{f}'\n" for f in files))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), *extra, str(out)])


def _read_pcm(cmd_input: list[str]) -> np.ndarray:
    pcm = subprocess.run(["ffmpeg", "-v", "error", *cmd_input, "-ac", "2", "-ar", str(SR),
                          "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(pcm, np.int16).reshape(-1, 2).astype(np.float32) / 32768.0


def build_sfx_track(events: list[tuple[float, str]], duration: float, out: Path, intro_cut: float | None = None):
    """효과음 이벤트를 한 트랙(wav)에 배치한다."""
    # assets/sfx/종류_번호.wav (earshot으로 만든 효과음)가 있으면 그걸 쓰고, 없으면 ffmpeg 합성음
    sounds = {}
    for k, srcs in SFX_SOURCES.items():
        files = sorted(SFX_DIR.glob(f"{k}_*.wav"))
        sounds[k] = ([_read_pcm(["-i", str(f)]) * SFX_FILE_GAIN[k] for f in files] if files
                     else [_read_pcm(["-f", "lavfi", "-i", src]) * SFX_GAIN[k] for src in srcs])
    track = np.zeros((int(duration * SR) + SR, 2), np.float32)
    # 영상 맨 앞 3~5초 사운드 디자인 (2026-11-15 사용자 요청, vidIQ: 처음이 말소리뿐이면 첫 주 조회수가 덜 나온다)
    # 0초 타격+저음, 첫 화면 전환(intro_cut) 직전 상승음 → 휙(정점이 전환에) → 타격. earshot으로 만든 assets/sfx/intro_*.wav
    if INTRO_SFX and (SFX_DIR / "intro_hit.wav").exists():
        cut = intro_cut if intro_cut and 2.0 <= intro_cut <= 6.0 else 3.5
        for name, at, db in (("intro_hit", 0.0, -7), ("intro_sub", 0.0, -9), ("intro_riser", cut - 1.8, -17),
                             ("intro_whoosh", cut - 0.35, -11), ("intro_land", cut, -9)):
            f = SFX_DIR / f"{name}.wav"
            if not f.exists():
                continue
            snd = _read_pcm(["-i", str(f)])
            snd = snd / max(1e-6, float(np.abs(snd).max())) * 10 ** (db / 20)
            a = max(0, int(at * SR))
            b = min(len(track), a + len(snd))
            track[a:b] += snd[: b - a]
    used = {k: 0 for k in sounds}
    for t, kind in events:
        snd = sounds[kind][used[kind] % len(sounds[kind])]
        used[kind] += 1
        # 휙 소리는 화면 전환 직전에 정점이 오도록 조금 당긴다
        start = max(0, int((t - (0.25 if kind == "whoosh" else 0)) * SR))
        end = min(len(track), start + len(snd))
        track[start:end] += snd[: end - start]
    with wave.open(str(out), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())


# 얼굴 뽀샤시 (2026-10-30, 2026-11-14 더 세게): 피부색 영역에만 경계를 살리는 흐림(bilateral)과 밝기,
# 그 위에 화면 전체에 은은한 빛 번짐(흐린 사본을 screen으로 22%)과 어두운 곳 살짝 들기, 아주 약한 따뜻한 톤.
# 피부 마스크는 1/4 크기로 계산해서 키운다 (geq가 느리다). BEAUTY_MIX는 피부 보정 세기 (1이면 최대)
BEAUTY_MIX = 0.95
BEAUTY_GLOW = 0.22
BEAUTY_VF = ("[0:v]format=yuv444p,split=3[o][s][m];"
             "[s]bilateral=sigmaS=18:sigmaR=0.10:planes=7,gblur=sigma=1.2,eq=brightness=0.045:saturation=0.93[sm];"
             "[m]scale=480:-2,geq=lum='{a}*between(cb(X\\,Y)\\,85\\,125)*between(cr(X\\,Y)\\,135\\,170)*gt(lum(X\\,Y)\\,70)'"
             ":cb=128:cr=128,format=gray,scale=1920:1080,gblur=sigma=6[mk];"
             "[sm][mk]alphamerge[sa];[o][sa]overlay=format=auto,format=gbrp,split[b][g];"
             "[g]gblur=sigma=24,curves=all='0/0.08 0.5/0.62 1/1'[gl];"
             "[b][gl]blend=all_mode=screen:all_opacity={g},curves=all='0/0.02 0.5/0.53 1/1',"
             "colorbalance=rm=0.02:bm=-0.01,format=yuv420p[v]")


# 최대로 뽀얗게 (2026-12-07 사용자: 직접 찍은 원본, '최대한 뽀얗게'): 흐림·밝기·빛 번짐·중간톤 들기를 모두 더 세게
BEAUTY_MAX_VF = (BEAUTY_VF.replace("sigmaS=18:sigmaR=0.10", "sigmaS=24:sigmaR=0.13")
                 .replace("gblur=sigma=1.2,eq=brightness=0.045:saturation=0.93", "gblur=sigma=1.8,eq=brightness=0.075:saturation=0.90")
                 .replace("curves=all='0/0.02 0.5/0.53 1/1'", "curves=all='0/0.03 0.5/0.57 1/1'"))


# 피부만 뽀샤시 (2026-12-11 사용자: '화면이 너무 뿌옇다, 나만 뽀샤시하게'): 흐림·밝기·빛 번짐을 모두 피부 마스크 안에서만 한다.
# 배경·옷·글자는 원본 그대로 (화면 전체 빛 번짐과 어두운 곳 들기를 뺐다)
BEAUTY_SKIN_VF = ("[0:v]format=yuv444p,split=2[o][s];"
                  "[s]bilateral=sigmaS={ss}:sigmaR={sr}:planes=7,gblur=sigma={gb},eq=brightness={br}:saturation=0.93,"
                  "format=gbrp,split[sb][sg];[sg]gblur=sigma=14[sgl];"
                  "[sb][sgl]blend=all_mode=screen:all_opacity={g},colorbalance=rm=0.02:bm=-0.01,format=yuv444p[sm];"
                  "[1:v]format=gray,scale=iw:ih,lut=y='val*{a}/255'[mk];"
                  "[sm][mk]alphamerge[sa];[o][sa]overlay=format=auto:shortest=1,format=yuv420p[v]")
BEAUTY_SKIN = dict(ss=18, sr=0.10, gb=1.2, br=0.045, g=0.25)
BEAUTY_SKIN_MAX = dict(ss=18, sr=0.08, gb=0.5, br=0.045, g=0.10)  # 2026-12-11 사용자: 얼굴이 아직 덜 밝다
# 2026-12-12: br 0.07·g 0.14(얼굴 +25)는 '아주 강하다', 그보다 약간 약하게 → 얼굴 밝기 +18 (br 0.05·g 0.11·a 215)
# 2026-12-16 'AI와 한의사' v3: '보정이 너무 많이 들어갔다, 조금만 줄여' → br 0.045·g 0.10·a 200 (얼굴 +16 → +11)
BEAUTY_MAX_A = 200


def face_mask(src: Path, work: Path, samples: int = 40) -> Path:
    """얼굴 자리의 부드러운 타원 마스크 PNG (2026-12-11: 피부색으로 고르면 벽까지 잡혀 얼굴은 11%만 덮였다).
    카메라가 고정인 강의 영상이라 MediaPipe로 얼굴을 여러 프레임에서 찾아 그 범위를 덮는 타원 하나를 쓴다."""
    out = work / "face_mask.png"
    if out.exists() and out.stat().st_mtime > src.stat().st_mtime:
        return out
    import cv2
    import numpy as np
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    from .eyes import MODEL
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    boxes = []
    opts = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(MODEL)), num_faces=1)
    with vision.FaceLandmarker.create_from_options(opts) as lmk:
        for k in range(samples):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (k + 0.5) / samples))
            ok, fr = cap.read()
            if not ok:
                continue
            r = lmk.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
            if r.face_landmarks:
                xs = [p.x for p in r.face_landmarks[0]]
                ys = [p.y for p in r.face_landmarks[0]]
                boxes.append((min(xs) * W, min(ys) * H, max(xs) * W, max(ys) * H))
    cap.release()
    m = np.zeros((H, W), np.uint8)
    if boxes:
        b = np.array(boxes)
        x0, y0 = np.percentile(b[:, 0], 10), np.percentile(b[:, 1], 10)
        x1, y1 = np.percentile(b[:, 2], 90), np.percentile(b[:, 3], 90)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + (y1 - y0) * 0.04
        ax, ay = (x1 - x0) * 0.56, (y1 - y0) * 0.58
        cv2.ellipse(m, (int(cx), int(cy)), (int(ax), int(ay)), 0, 0, 360, 255, -1)
        m = cv2.GaussianBlur(m, (0, 0), max(8.0, ax * 0.18))
    cv2.imwrite(str(out), m)
    return out


def beautify_source(src: Path, work: Path, strong: bool = False, ranges: list | None = None, jobs: int = 4) -> Path:
    """원본 얼굴 영상에 피부 보정을 입힌 사본 (작업 폴더에 한 번 만들어 두고 다시 쓴다). strong: 최대 세기."""
    # 세기를 바꾸면 파일 이름도 바뀌게 (예전 세기 파일을 그대로 다시 쓰지 않게)
    tag = (f"max_b{round(BEAUTY_SKIN_MAX['br'] * 100)}g{round(BEAUTY_SKIN_MAX['g'] * 100)}a{BEAUTY_MAX_A}" if strong
           else str(int(BEAUTY_MIX * 100)))
    out = work / f"beauty_face_{tag}.mp4"
    cov = work / "beauty_segs" / tag / "covered.json"   # 쓰는 구간만 보정했으면 그 범위(원본 초). 편집이 바뀌면 다시 본다
    if out.exists() and out.stat().st_mtime > src.stat().st_mtime:
        if not ranges or not cov.exists():
            return out
        done = json.loads(cov.read_text())
        if all(any(x - 0.02 <= a and b <= y + 0.02 for x, y in done) for a, b in ranges):
            return out
    print("  얼굴 피부 보정 (뽀샤시) 중...")
    tmp = out.with_suffix(".part.mp4")  # 중간에 끊기면 반쪽 파일을 다시 쓰지 않도록 다 만든 뒤에 이름을 바꾼다
    mask = face_mask(src, work)
    vf = (BEAUTY_SKIN_VF.format(a=BEAUTY_MAX_A, **BEAUTY_SKIN_MAX) if strong
          else BEAUTY_SKIN_VF.format(a=int(255 * BEAUTY_MIX), **BEAUTY_SKIN))
    if not ranges:
        run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-loop", "1", "-i", str(mask), "-filter_complex", vf,
             "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-c:a", "copy", str(tmp)])
        tmp.replace(out)
        return out
    # 2026-12-16: 32분 60fps 원본 전체를 한 줄로 보정하니 2시간을 넘겼다. 편집에 쓰는 구간(ranges, 원본 초)만 보정하고
    # 나머지는 보정 없이 같은 설정으로 인코딩해, 조각들을 4개씩 나란히 만든 뒤 이어 붙인다 (시각은 원본 그대로).
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate:format=duration",
                        "-of", "default=nw=1:nk=1", str(src)], capture_output=True, text=True).stdout.split()
    num, den = (int(x) for x in r[0].split("/"))
    fps, total = num / den, float(r[1])
    nfr = int(round(total * fps))
    used = sorted((max(0, int((a - 1.0) * fps)), min(nfr, int(round((b + 1.0) * fps)))) for a, b in ranges)
    merged = []
    for a, b in used:
        if merged and a <= merged[-1][1] + int(2 * fps):
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    segs, pos = [], 0
    for a, b in merged:
        if a > pos:
            segs.append((pos, a, False))
        segs.append((a, b, True))
        pos = b
    if pos < nfr:
        segs.append((pos, nfr, False))
    # 긴 조각은 나눠서 일을 고르게 (보정 조각 최대 90초)
    step = int(90 * fps)
    segs = [(x, min(x + step, b), f) for a, b, f in segs for x in range(a, b, step)]
    sd = work / "beauty_segs"
    sd.mkdir(exist_ok=True)
    sdt = sd / tag
    sdt.mkdir(exist_ok=True)
    enc = ["-an", "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", f"{num}/{den}"]

    # 얼굴 타원이 있는 네모만 잘라 보정하고 제자리에 덮는다 (1080p 전체에 bilateral을 걸면 실시간의 10배 넘게 걸렸다)
    import cv2
    m = cv2.imread(str(mask), cv2.IMREAD_GRAYSCALE)
    ys, xs = np.nonzero(m > 1)
    if len(xs):
        x0, y0 = max(0, (xs.min() - 32) // 2 * 2), max(0, (ys.min() - 32) // 2 * 2)
        x1, y1 = min(m.shape[1], xs.max() + 34), min(m.shape[0], ys.max() + 34)
        cw, ch = (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2
        cmask = sd / "mask_crop.png"
        cv2.imwrite(str(cmask), m[y0:y0 + ch, x0:x0 + cw])
        cvf = (f"[0:v]split[full][fc];[fc]crop={cw}:{ch}:{x0}:{y0}[c0];"
               + vf.replace("[0:v]", "[c0]").replace("[v]", "[bv]")
               + f";[full][bv]overlay={x0}:{y0}:format=auto,format=yuv420p[v]")
        mask, vf = cmask, cvf

    def one(i):
        a, b, f = segs[i]
        # 프레임 범위로 이름 (편집이 바뀌어도 같은 조각만 다시 쓴다). 보정 조각은 세기별 폴더에
        # (2026-12-16: 세기를 바꿔도 예전 세기 조각을 다시 쓸 뻔했다)
        o = (sdt if f else sd) / f"f{a}_{b}_{int(f)}.mp4"
        if o.exists():
            return o
        part = o.with_suffix(".part.mp4")
        cmd = ["ffmpeg", "-v", "error", "-y", "-threads", "2", "-ss", f"{a / fps:.6f}", "-i", str(src)]
        if f:
            cmd += ["-loop", "1", "-i", str(mask), "-filter_complex", vf,
                    "-map", "[v]"]
        else:
            cmd += ["-map", "0:v"]
        run(cmd + ["-frames:v", str(b - a)] + enc + [str(part)])
        part.replace(o)
        return o
    print(f"  보정 조각 {len(segs)}개 (보정 {sum(b - a for a, b, f in segs if f) / fps / 60:.1f}분, 나머지는 그대로)")
    with ThreadPoolExecutor(jobs) as ex:
        files = list(ex.map(one, range(len(segs))))
    lst = sd / "list.txt"
    lst.write_text("".join(f"file '{f.relative_to(sd)}'\n" for f in files), encoding="utf-8")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(src),
         "-map", "0:v", "-map", "1:a", "-c", "copy", str(tmp)])
    tmp.replace(out)
    cov.write_text(json.dumps([[a / fps, b / fps] for a, b, f in segs if f]))
    return out


PIP_D = 230        # 얼굴 동그라미 지름 (1080p 기준 화면 높이 21%, 300은 카드 오른쪽 글자를 가렸다)
PIP_MARGIN = (36, 40)  # 오른쪽, 아래 여백 (구석에 바짝)
PIP_RING = 6       # 테두리 두께
PIP_RING_RGB = (82, 183, 136)  # 더마허브 초록


PIP_JOIN = 0.6   # 화면 사이 틈이 이보다 짧으면 동그라미를 끊지 않는다


def pip_filters(video: Path, work: Path, wins: list, idx: int, base: str):
    """슬라이드 카드 위 오른쪽 아래에 얼굴 동그라미 (레퍼런스 JrUEK_yzEOA 형태, 2026-12-16 사용자).
    얼굴 자리는 face_mask.png(보정 마스크)의 범위로 정사각형을 잘라 쓴다. 카드가 들어온 직후부터 나가기 직전까지."""
    import cv2
    D, R = PIP_D, PIP_RING
    m = cv2.imread(str(work / "face_mask.png"), 0)
    H, W = m.shape
    ys, xs = np.where(m > 1)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2 - (ys.max() - ys.min()) * 0.06
    side = int(min(H, 1.12 * max(xs.max() - xs.min(), ys.max() - ys.min()))) // 2 * 2
    x0 = int(min(max(0, cx - side / 2), W - side)) // 2 * 2
    y0 = int(min(max(0, cy - side / 2), H - side)) // 2 * 2
    ss = 4  # 테두리를 매끄럽게 그리려고 크게 그려서 줄인다
    yy, xx = np.mgrid[0:(D + 2 * R) * ss, 0:(D + 2 * R) * ss] / ss - (D / 2 + R)
    rr = np.sqrt(yy ** 2 + xx ** 2)
    circ = np.clip(D / 2 - rr[R * ss:(R + D) * ss, R * ss:(R + D) * ss] + 0.5, 0, 1)
    circ = cv2.resize((circ * 255).astype(np.uint8), (D, D), interpolation=cv2.INTER_AREA)
    ring = np.clip(np.minimum(rr - D / 2 + 1.0, D / 2 + R - rr + 0.5), 0, 1)
    ring = cv2.resize((ring * 255).astype(np.uint8), (D + 2 * R, D + 2 * R), interpolation=cv2.INTER_AREA)
    rgba = np.zeros((D + 2 * R, D + 2 * R, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = PIP_RING_RGB[2], PIP_RING_RGB[1], PIP_RING_RGB[0]
    rgba[..., 3] = ring
    cv2.imwrite(str(work / "pip_circle.png"), circ)
    cv2.imwrite(str(work / "pip_ring.png"), rgba)
    px, py = W - PIP_MARGIN[0] - D - R, H - PIP_MARGIN[1] - D - R
    # 카드·자료가 이어지는 동안은 동그라미를 그대로 둔다: 이어진 창을 하나로 합친다 (2026-12-26 사용자: 화면 바뀔 때마다 넣었다 뺐다 하지 말고 유지)
    merged = []
    for a, b in sorted(wins):
        if merged and a - merged[-1][1] < PIP_JOIN:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    en = "+".join(f"between(t,{a + 0.35:.3f},{b - 0.15:.3f})" for a, b in merged if b - a > 1.0)
    args = ["-i", str(video), "-loop", "1", "-i", str(work / "pip_circle.png"), "-loop", "1", "-i", str(work / "pip_ring.png")]
    filt = (f"[{idx}:v]crop={side}:{side}:{x0}:{y0},scale={D}:{D},format=rgba[pf];"
            f"[{idx + 1}:v]format=gray,scale={D}:{D}[pm];[pf][pm]alphamerge[pc];"
            f"[{base}][pc]overlay={px}:{py}:enable='{en}':shortest=0:eof_action=pass[pv0];"
            f"[pv0][{idx + 2}:v]overlay={px - R}:{py - R}:enable='{en}':shortest=0:eof_action=pass[pv]")
    return args, filt, "pv"


def render(src: Path, tl: Timeline, ass: str, sfx_events: list[tuple[float, str]], out: Path,
           work: Path, bgm: Path | None = None, jobs: int = 4, placements: list | None = None,
           tabs: tuple | None = None, pip: bool = False):
    """tabs: (탭 그림 목록, [(파트, 시작, 끝)]) — 위쪽 진행 표시 (progress 모듈).
    pip: 슬라이드 카드가 떠 있는 동안 얼굴을 오른쪽 아래 동그라미로 작게 띄운다 (2026-12-16)."""
    clips_dir = work / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    print(f"  클립 {len(tl.clips)}개 자르는 중...")
    with ThreadPoolExecutor(jobs) as ex:
        nxt = [tl.clips[i + 1].joined if i + 1 < len(tl.clips) else False for i in range(len(tl.clips))]
        parts = list(ex.map(lambda i: render_clip(src, tl.clips[i], i, clips_dir, nxt[i]), range(len(tl.clips))))

    video = work / "video.mp4"
    speech = work / "speech.wav"
    _concat([p[0] for p in parts], video, ["-c", "copy"])
    _concat([p[1] for p in parts], speech, ["-c", "copy"])

    speech = clean_mouth_noise(speech, work / "speech_declick.wav")
    speech = enhance_voice(speech, work / "speech_clean.wav")
    speech = normalize_speech(speech, work / "speech_norm.wav")
    sfx = work / "sfx.wav"
    first = min((p.start for p in placements or [] if p.mode != "side"), default=None)
    build_sfx_track(sfx_events, tl.duration, sfx, first)
    ass_path = work / "subs.ass"
    ass_path.write_text(ass, encoding="utf-8")

    inputs = ["-i", str(video), "-i", str(speech), "-i", str(sfx)]
    if bgm:
        inputs += ["-stream_loop", "-1", "-i", str(bgm)]
        # 배경음악은 대사보다 훨씬 작게 깔고, 말할 때 더 줄인다 (사이드체인 덕킹)
        audio = ("[1:a]asplit=2[sp][key];"
                 "[3:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.12[bg];"
                 "[bg][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck];"
                 "[sp][2:a][duck]amix=inputs=3:normalize=0:duration=first[mix];")
    else:
        audio = "[1:a][2:a]amix=inputs=2:normalize=0:duration=first[mix];"
    # 원본이 말끝에서 바로 끝나는 경우가 있어 영상 끝 0.3초는 소리를 부드럽게 줄인다
    # 대사는 이미 음량을 맞춰 두었다. 여기서 다시 loudnorm을 걸면 구간마다 음량이 출렁인다 (봉우리만 살짝 누른다)
    audio += f"[mix]alimiter=limit=0.84:attack=5:release=50:level=false,afade=t=out:st={max(0.0, tl.duration - 0.3):.3f}:d=0.3[aout]"

    # 자료 화면을 먼저 얹고 그 위에 자막을 입힌다 (자료 화면 위에서도 자막이 보이게)
    base = "0:v"
    # 얼굴 동그라미: 카드와 전체 화면 자료(생성 클립·무료 스톡 모두) 위 (2026-12-26 사용자: 불가피하지 않으면 꼭, 스톡에도)
    pip_wins = [(p.start, p.start + p.dur + p.extend) for p in placements or [] if p.mode in ("slide", "full")] if pip else []
    if placements and len(placements) > OVERLAY_BATCH:
        # 자료·카드가 많으면 입력마다 디코더가 떠서 메모리가 넘친다 (2026-12-08: 160개 겹치기에 13GB로 OOM).
        # 몇십 개씩 나눠 미리 얹어 두고, 마지막에 자막과 소리만 입힌다
        masks = broll.transition_masks(work / "masks") if any(p.tin or p.tout for p in placements) else None
        cur = video
        for k in range(0, len(placements), OVERLAY_BATCH):
            part = placements[k:k + OVERLAY_BATCH]
            nxt = work / f"video_ov{k // OVERLAY_BATCH}.mp4"
            ov, b = broll.overlay_filters(part, 1, "0:v", masks, placements)
            print(f"  자료·카드 얹기 {k + 1}~{k + len(part)} / {len(placements)}")
            run(["ffmpeg", "-v", "error", "-y", "-i", str(cur), *broll.ffmpeg_inputs(part), "-filter_complex", ov,
                 "-map", f"[{b}]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", str(nxt)])
            if cur != video:
                cur.unlink()
            cur = nxt
        inputs[1] = str(cur)
        placements = []
    if placements:
        first = 4 if bgm else 3  # 영상, 대사, 효과음, (배경음악) 다음 입력부터
        inputs += broll.ffmpeg_inputs(placements)
        masks = broll.transition_masks(work / "masks") if any(p.tin or p.tout for p in placements) else None
        overlays, base = broll.overlay_filters(placements, first, "0:v", masks)
        audio = overlays + ";" + audio
    if tabs and tabs[1]:
        from . import progress
        first = 3 + (1 if bgm else 0) + (len(placements) if placements else 0)
        args, filt, base = progress.overlay_filters(tabs[0], tabs[1], first, base)
        inputs += args
        audio = filt + ";" + audio
    if pip_wins:
        idx = inputs.count("-i")
        face_mask(video, work)  # --no-beauty면 보정 단계에서 안 만들어져 여기서 만든다 (2026-12-29)
        args, filt, base = pip_filters(video, work, pip_wins, idx, base)
        inputs += args
        audio = filt + ";" + audio
    vf = f"[{base}]ass={ass_path}:fontsdir={FONTS_DIR}[vout]"

    print("  자막과 소리를 입혀서 최종 렌더링 중...")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", f"{vf};{audio}",
         "-map", "[vout]", "-map", "[aout]", "-t", f"{tl.duration}",
         "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", str(out)])
