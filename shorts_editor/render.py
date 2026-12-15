"""ffmpeg로 9:16 쇼츠 렌더링."""
import subprocess
from pathlib import Path

from .captions import Part
from .config import FONTS_DIR, OUT_FPS, OUT_H, OUT_W


def _layout_chain(layout: str, zoom: float, src_w: int, src_h: int, tag: str, mode: str = "") -> str:
    """입력 [{tag}in] → 출력 [{tag}] 세로 화면 필터."""
    if layout == "ig" and src_w > src_h:
        # 인스타 세로판. 원본 아래쪽에 박힌 자막(높이 약 85% 아래)과 위쪽 목차 탭이 크게 확대되지 않게 잘라 냄
        if mode.startswith("mid"):  # 실사를 덜 확대: 높이 h, 위아래 남는 곳은 흐린 원본
            spec = mode[3:].split("x")  # "mid1000" 또는 "mid1000x0.56" (얼굴 가로 중심, 원본 폭 비율)
            h = int(spec[0]) // 2 * 2
            cx = float(spec[1]) if len(spec) > 1 else 0.5
            bot = float(spec[2]) if len(spec) > 2 else 0.86
            # 배경은 사람이 없는 왼쪽 1/4(책장)만 흐리게 — 전체를 흐리면 아래에 흐린 얼굴이 한 번 더 보임
            return (f"[{tag}in]crop=iw:ih*{bot - 0.06:.3f}:0:ih*0.06,split[{tag}b][{tag}f];"
                    f"[{tag}b]crop=iw/4:ih:0:0,scale={OUT_W // 4}:{OUT_H // 4}:force_original_aspect_ratio=increase,"
                    f"crop={OUT_W // 4}:{OUT_H // 4},boxblur=8:2,eq=brightness=-0.15:saturation=1.1,"
                    f"scale={OUT_W}:{OUT_H},setsar=1[{tag}bg];"
                    f"[{tag}f]scale=-2:{h},crop={OUT_W}:{h}:'max(0,min(iw-{OUT_W},iw*{cx:.3f}-{OUT_W // 2}))':0,setsar=1[{tag}fg];"
                    f"[{tag}bg][{tag}fg]overlay=0:(H-h)*0.4[{tag}]")  # 얼굴이 자막(y≈1449) 위에 오게 약간 위로
        if mode == "fill":  # 실사: 세로로 꽉 채움
            return (f"[{tag}in]crop=iw:ih*0.74:0:ih*0.11,"
                    f"scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,"
                    f"crop={OUT_W}:{OUT_H},setsar=1[{tag}]")
        # 도표·글자 화면: 글자가 잘리지 않게 원본 그대로, 배경은 자막 줄을 뺀 흐린 원본
        return (f"[{tag}in]split[{tag}b][{tag}f];"
                f"[{tag}b]crop=iw:ih*0.8:0:0,scale={OUT_W // 4}:{OUT_H // 4}:force_original_aspect_ratio=increase,"
                f"crop={OUT_W // 4}:{OUT_H // 4},boxblur=8:2,eq=brightness=-0.12:saturation=1.2,"
                f"scale={OUT_W}:{OUT_H},setsar=1[{tag}bg];"
                f"[{tag}f]scale={OUT_W}:-2,setsar=1[{tag}fg];"
                f"[{tag}bg][{tag}fg]overlay=(W-w)/2:(H-h)/2[{tag}]")
    if layout == "black" and src_w > src_h:  # 검은 배경 + 가운데 원본 (레퍼런스 방식)
        zw = int(OUT_W * zoom) // 2 * 2
        return (f"[{tag}in]scale={zw}:-2,crop={OUT_W}:ih,"
                f"pad={OUT_W}:{OUT_H}:0:(oh-ih)/2:black,setsar=1[{tag}]")
    if layout == "crop" or src_h >= src_w:  # 이미 세로 영상이면 꽉 채우기
        zw, zh = int(OUT_W * zoom) // 2 * 2, int(OUT_H * zoom) // 2 * 2
        return (f"[{tag}in]scale={zw}:{zh}:force_original_aspect_ratio=increase,"
                f"crop={OUT_W}:{OUT_H},setsar=1[{tag}]")
    zw = int(OUT_W * zoom) // 2 * 2
    return (f"[{tag}in]split[{tag}b][{tag}f];"
            f"[{tag}b]scale={OUT_W // 4}:{OUT_H // 4}:force_original_aspect_ratio=increase,"
            f"crop={OUT_W // 4}:{OUT_H // 4},boxblur=8:2,eq=brightness=-0.12:saturation=1.2,"
            f"scale={OUT_W}:{OUT_H},setsar=1[{tag}bg];"
            f"[{tag}f]scale={zw}:-2,crop={OUT_W}:ih,setsar=1[{tag}fg];"
            f"[{tag}bg][{tag}fg]overlay=(W-w)/2:(H-h)/2[{tag}]")


def build_filter(parts: list[Part], *, layout: str, src_w: int, src_h: int, total: float,
                 ass_name: str, progress_bar: bool, has_audio: bool, crop_bottom: int = 0,
                 overlays: list[tuple[int, float, float]] = (),
                 sfx: list[tuple[int, float]] = (), sfx_volume_db: float = -16, pop_in: bool = False,
                 tail: float = 0.0) -> str:
    """입력 번호: 컷 i → [i] (원본을 그 구간만 따로 읽음).
    overlays: (입력 번호, 시작 초, 길이) — 비포앤애프터 사진 등."""
    chains, concat_in = [], []
    for i, p in enumerate(parts):
        chains.append(f"[{i}:v]setpts=PTS-STARTPTS,fps={OUT_FPS}"
                      + (f",crop=iw:ih-{crop_bottom}:0:0" if crop_bottom else "") + f"[v{i}in]")
        chains.append(_layout_chain(layout, p.zoom, src_w, src_h, f"v{i}", p.mode))
        fade = min(0.03, p.dur / 4)
        a_src = (f"[{i}:a]atrim=duration={p.dur:.3f}" if has_audio  # 소리 없는 원본이면 무음 생성
                 else f"anullsrc=r=48000:cl=stereo,atrim=duration={p.dur:.3f}")
        chains.append(f"{a_src},asetpts=PTS-STARTPTS,"
                      f"aformat=sample_rates=48000:channel_layouts=stereo,"
                      f"afade=t=in:d={fade:.3f},afade=t=out:st={max(0, p.dur - fade):.3f}:d={fade:.3f}[a{i}]")
        concat_in.append(f"[v{i}][a{i}]")
    if tail > 0:  # 마지막 화면을 멈춘 채 늘림 (저장 카드용)
        chains.append(f"{''.join(concat_in)}concat=n={len(parts)}:v=1:a=1[vc0][ac0]")
        chains.append(f"[vc0]tpad=stop_mode=clone:stop_duration={tail:.3f}[vc]")
        chains.append(f"[ac0]apad=pad_dur={tail:.3f}[ac]")
    else:
        chains.append(f"{''.join(concat_in)}concat=n={len(parts)}:v=1:a=1[vc][ac]")
    cur = "vc"
    for j, (inp, t0, dur) in enumerate(overlays):
        # 페이드 없이 딱 바뀌게 (반투명으로 겹쳐 보이면 지저분함)
        shift = f"setpts=PTS-STARTPTS+{t0:.3f}/TB"
        if pop_in:
            # 검은 바탕은 처음부터 꽉 채워 두고(뒤 영상이 비치지 않게) 사진만 살짝 튀어나오게
            chains.append(f"[{inp}:v]format=rgba,split[pb{j}][pf{j}]")
            chains.append(f"[pb{j}]lutrgb=r=0:g=0:b=0,{shift}[bk{j}]")
            chains.append(f"[pf{j}]scale=w='trunc(iw*(0.86+0.14*min(1,t/0.14))/2)*2':h=-2:eval=frame,{shift}[ov{j}]")
            chains.append(f"[{cur}][bk{j}]overlay=(W-w)/2:(H-h)/2:eof_action=pass[vb{j}]")
            cur = f"vb{j}"
        else:
            chains.append(f"[{inp}:v]format=rgba,{shift}[ov{j}]")
        chains.append(f"[{cur}][ov{j}]overlay=(W-w)/2:(H-h)/2:eof_action=pass[vo{j}]")
        cur = f"vo{j}"
    post = f"[{cur}]ass={ass_name}:fontsdir={FONTS_DIR}"
    if progress_bar:
        post += (f",drawbox=x=0:y=ih-14:w=iw:h=14:color=black@0.45:t=fill"
                 f",drawbox=x=0:y=ih-14:w='iw*t/{total:.3f}':h=14:color=0xFFD400@0.95:t=fill")
    post += ",format=yuv420p[vout]"
    chains.append(post)
    if not sfx:
        chains.append("[ac]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    else:  # 말소리를 먼저 맞춘 뒤 효과음을 작게 섞음
        chains.append("[ac]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[voice]")
        for k, (inp, t) in enumerate(sfx):
            ms = int(t * 1000)
            chains.append(f"[{inp}:a]volume={sfx_volume_db}dB,adelay={ms}|{ms}[fx{k}]")
        chains.append("[voice]" + "".join(f"[fx{k}]" for k in range(len(sfx)))
                      + f"amix=inputs={len(sfx) + 1}:normalize=0:duration=first,alimiter=limit=0.95[aout]")
    return ";\n".join(chains)


def render(src: str, out_path: Path, parts: list[Part], ass_text: str, *, layout: str,
           src_w: int, src_h: int, has_audio: bool, progress_bar: bool, crop_bottom: int = 0,
           images: list[tuple[Path, float, float]] = (), sfx: list[tuple[Path, float]] = (),
           sfx_volume_db: float = -16, pop_in: bool = False, tail: float = 0.0) -> None:
    """images: (이미지 파일, 결과 영상 기준 시작 초, 길이). sfx: (효과음 파일, 시작 초).

    컷마다 원본을 그 구간만 따로 읽는다(-ss/-t). 한 입력을 trim으로 여러 번 쓰면
    뒤쪽 구간용 프레임이 메모리에 쌓여(긴 영상에서 14GB) ffmpeg가 죽는다."""
    workdir = out_path.parent
    stem = out_path.stem
    ass_name = f"{stem}.ass"
    (workdir / ass_name).write_text(ass_text, encoding="utf-8")
    total = sum(p.dur for p in parts) + tail
    first_img = len(parts)
    filt = build_filter(parts, layout=layout, src_w=src_w, src_h=src_h - crop_bottom, total=total,
                        ass_name=ass_name, progress_bar=progress_bar, has_audio=has_audio,
                        crop_bottom=crop_bottom,
                        overlays=[(first_img + i, t, d) for i, (_, t, d) in enumerate(images)],
                        sfx=[(first_img + len(images) + i, t) for i, (_, t) in enumerate(sfx)],
                        sfx_volume_db=sfx_volume_db, pop_in=pop_in, tail=tail)
    script = workdir / f"{stem}.filter.txt"
    script.write_text(filt, encoding="utf-8")

    src_abs = str(Path(src).resolve())
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for p in parts:
        cmd += ["-threads", "2", "-ss", f"{p.start:.3f}", "-t", f"{p.dur:.3f}", "-i", src_abs]
    for img, _, dur in images:
        cmd += ["-loop", "1", "-framerate", str(OUT_FPS), "-t", f"{dur:.3f}", "-i", str(Path(img).resolve())]
    for f, _ in sfx:
        cmd += ["-i", str(Path(f).resolve())]
    cmd += ["-filter_complex_script", script.name, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(OUT_FPS),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.3f}",
            out_path.name]
    proc = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True)
    if proc.returncode != 0:
        why = "메모리 부족으로 강제 종료" if proc.returncode in (-9, 137) else proc.stderr[-2000:]
        raise RuntimeError(f"ffmpeg 렌더링 실패 (코드 {proc.returncode}):\n{why}")


def cover_image(video: Path, out: Path, at: float = 0.6) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{at}",
                    "-i", str(video), "-frames:v", "1", "-q:v", "2", str(out)], check=True)
