"""내원안내 통합 v9: 치료 1회 비용 18만 원 → 25만 원 (2026-12-10 사용자: 비용이 바뀜, 그 부분 목소리는 일레븐랩스 합성).
카드 묶음 전체(2시간)를 다시 렌더하지 않고 가격 카드 2장(116 비용 목록, 119 '18만 원')만 HyperFrames로 다시 만들어
v8 본편(인터뷰 넣기 전, v7 시간축) 위에 덮고, 자막 줄을 고쳐 다시 입히고, '18만 원입니다' 소리를 원장님 클론 목소리로 바꾼다.
'몇십 회면 10만 원 이하'는 사용자 확인으로 그대로 둔다.
  python3 examples/내원안내_통합_v9_price.py v8_main.mp4 cards.pptx work_dir tts25.wav 출력.mp4"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from autoedit import motion_hf as M
from autoedit.motion import read_cards

CARDS = {116: 937.37, 119: 966.1}     # 슬라이드 번호 → v7 시각 (work5/placements.json)
DUR = {116: 8.3, 119: 7.47}
SKIP_IN = {116: 0.4, 119: 0.0}        # 116은 앞 카드가 밀려 나가는 0.4초 동안은 그대로 둔다
OLD = (967.70, 968.62)                 # v7에서 '18만 원입니다' (소리로 잰 낱말 시각)


def run(cmd):
    subprocess.run(cmd, check=True)


def render_cards(pptx: Path, folder: Path) -> dict:
    specs = json.loads((ROOT / "examples" / "내원안내_통합.cards.json").read_text(encoding="utf-8"))
    s116, s119 = specs["116"], specs["119"]
    s116["rows"] = [[i, t.replace("18만 원", "25만 원")] for i, t in s116["rows"]]
    s119["big"] = "25만 원"
    cards = [c for c in read_cards(pptx) if c.no in CARDS]
    folder.mkdir(parents=True, exist_ok=True)
    spans = M.build_project(cards, folder, {"116": s116, "119": s119})
    allmp4 = folder / "price_cards.mp4"
    if not allmp4.exists():
        r = M._hf(["render", "--quality", "delivery", "--output", str(allmp4)], folder)
        if r.returncode != 0:
            raise SystemExit((r.stdout + r.stderr)[-2000:])
    out = {}
    for no, start, dur in spans:
        mp4 = folder / f"card{no}.mp4"
        f0, f1 = round(start * M.FPS) + M.PREROLL, round((start + dur) * M.FPS) - 1
        run(["ffmpeg", "-v", "error", "-y", "-i", str(allmp4), "-vf", f"trim=start_frame={f0}:end_frame={f1},setpts=PTS-STARTPTS",
             "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-an", str(mp4)])
        out[no] = mp4
    return out


def main(main_mp4, pptx, work, tts, out):
    work = Path(work); tmp = Path(out).parent / "price_tmp"; tmp.mkdir(exist_ok=True)
    cards = render_cards(Path(pptx), tmp / "hf")
    ass = (work / "subs.ass").read_text(encoding="utf-8").replace("하는 데 18만 원입니다", "하는 데 25만 원입니다")
    (tmp / "subs25.ass").write_text(ass, encoding="utf-8")
    fonts = ROOT / "assets" / "fonts"
    # 1) 가격 카드 덮기 + 그 구간 자막 다시 입히기
    inp, fc, last = ["-i", main_mp4], [], "0:v"
    for k, no in enumerate(CARDS, 1):
        a = CARDS[no] + SKIP_IN[no]; b = CARDS[no] + DUR[no]
        inp += ["-i", str(cards[no])]
        fc.append(f"[{k}:v]fps=30,tpad=stop_mode=clone:stop_duration={DUR[no] + 1:.2f},trim=0:{DUR[no]:.3f},"
                  f"setpts=PTS+{CARDS[no]}/TB,ass={tmp / 'subs25.ass'}:fontsdir={fonts}[c{k}]")
        fc.append(f"[{last}][c{k}]overlay=0:0:enable='between(t,{a:.3f},{b:.3f})':eof_action=pass[v{k}]")
        last = f"v{k}"
    step1 = tmp / "step1.mp4"
    if not step1.exists(): run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "0:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", str(step1)])
    # 2) '18만 원입니다'를 클론 목소리 '25만 원입니다'로: 길이가 다르면 그 자리 화면을 멈춰 늘린다
    a, b = OLD
    def rms(path, ss=None, t=None):
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", *(["-ss", str(ss), "-t", str(t)] if ss else []), "-i", str(path),
                            "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float(re.search(r"mean_volume: (-?[\d.]+)", r).group(1))
    gain = rms(step1, a, b - a) - rms(tts)
    ttsfit = tmp / "tts_fit.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(tts), "-af",
         f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
         f"atempo=1.12,volume={gain:.2f}dB,aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.01", str(ttsfit)])
    L = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ttsfit)],
                             capture_output=True, text=True).stdout)
    ext = max(0.0, L - (b - a))
    # 한 입력을 두 번 trim하면 영상이 통째로 메모리에 쌓여 죽는다 (2026-12-10): 앞뒤 조각을 입력으로 따로 연다
    fc = (f"[0:v]setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={ext:.3f}[va];"
          f"[1:v]setpts=PTS-STARTPTS[vb];[va][vb]concat=n=2:v=1:a=0[v];"
          f"[2:a]asetpts=PTS-STARTPTS,afade=t=out:st={a - 0.015}:d=0.015[aa];"
          f"[3:a]apad=whole_dur={b - a + ext:.3f}[ab];"
          f"[1:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.015[ac];[aa][ab][ac]concat=n=3:v=0:a=1[aout]")
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-to", f"{b}", "-i", str(step1), "-ss", f"{b}", "-i", str(step1),
         "-to", f"{a}", "-i", str(step1), "-i", str(ttsfit), "-filter_complex", fc,
         "-map", "[v]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])
    print(f"가격 카드 2장 교체, 목소리 {L:.2f}초 (원래 {b - a:.2f}초, 화면 {ext:.2f}초 늘림)")


if __name__ == "__main__":
    main(*sys.argv[1:6])
