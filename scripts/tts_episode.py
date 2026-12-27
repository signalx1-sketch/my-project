"""얼굴 없는 TTS 편: 대본 → 원장님 클론 목소리 낭독 → 편집기에 넣을 raw.mp4 (2026-12-04, 피부장벽 경고 편).

대본(script.txt)은 한 줄에 한 문단. 환자 인터뷰 자리는 '#IV1', '#IV2'처럼 #로 시작하는 줄로 적는다.
문단마다 앞뒤 문장을 previous_text/next_text로 넣고 3번 만들어 원장님 목소리 높이에 가장 가까운 것을 쓴다
(scripts/tts_voice.py, docs/TTS_원장님목소리.md). 쉼: 맨 앞 0.4초, 문단 사이 0.45초, 인터뷰 자리 0.9초.
화면은 카드 바탕과 같은 어두운 배경 루프(assets/tts/bg_loop.mp4)라, 편집기가 그 위에 카드·자료·인터뷰를 얹는다.

  python3 scripts/tts_episode.py script.txt 작업폴더 [--takes 3]
  → 작업폴더/tts/pNN.wav, narr.wav, raw.mp4
  그다음 편집기는 scripts/run_noface.py로 돌린다 (얼굴 규칙을 끈 실행기).
"""
import argparse, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import tts_voice  # noqa: E402

HEAD, GAP, IV_GAP = 0.4, 0.45, 0.9


def silence(path, sec):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", str(sec), path], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("work")
    ap.add_argument("--takes", type=int, default=3)
    ap.add_argument("--calm", action="store_true", help="쉼 있는 롱폼 낭독 (tts_voice.CALM)")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.work, "tts"), exist_ok=True)
    lines = [l.strip() for l in open(a.script, encoding="utf-8") if l.strip()]
    paras = [l for l in lines if not l.startswith("#")]
    sents = lambda p: re.split(r"(?<=[.?!])\s+", p)
    g = {k: os.path.join(a.work, f"g_{k}.wav") for k in ("head", "p", "iv")}
    for k, sec in (("head", HEAD), ("p", GAP), ("iv", IV_GAP)):
        silence(g[k], sec)
    order, k = [f"file '{g['head']}'"], 0
    for l in lines:
        if l.startswith("#"):
            order[-1] = f"file '{g['iv']}'"  # 앞 문단 뒤 쉼을 인터뷰 자리 쉼으로
            continue
        j = paras.index(l)
        prev = sents(paras[j - 1])[-1] if j > 0 else None
        # next_text를 주면 일레븐랩스가 말이 이어질 줄 알고 문단 끝 음절을 잘라 먹는다 (2026-12-26 실측: 끝 -32dB에서 끊김 vs 없을 때 정상 감쇠)
        nxt = None
        f = os.path.abspath(os.path.join(a.work, "tts", f"p{k:02d}.wav"))
        if not os.path.exists(f):
            _, f0 = tts_voice.tts_best(l, f, prev, nxt, True, a.takes, None, a.calm)
            print(f"p{k:02d} {f0}Hz {l[:30]}", flush=True)
        order += [f"file '{f}'", f"file '{g['p']}'"]
        k += 1
    lst = os.path.join(a.work, "narr.txt")
    open(lst, "w").write("\n".join(order) + "\n")
    narr, raw = os.path.join(a.work, "narr.wav"), os.path.join(a.work, "raw.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-ar", "44100", "-ac", "1", narr], check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", narr],
                         capture_output=True, text=True).stdout.strip()
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-stream_loop", "-1",
                    "-i", os.path.join(ROOT, "assets/tts/bg_loop.mp4"), "-i", narr, "-map", "0:v", "-map", "1:a",
                    "-t", dur, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
                    "-c:a", "aac", "-ar", "48000", "-ac", "1", "-b:a", "192k", raw], check=True)
    print(raw, f"{float(dur):.1f}초")


if __name__ == "__main__":
    main()
