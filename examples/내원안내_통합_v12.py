"""내원안내 통합 v12 (2026-12-23 사용자: '몽타주에 질문 문구 띄워서 더 세게, 2분 30초 뒤에도 넣을 수 있으면 더 넣어').
v10 위에 다시 만든다 (v11 = v10 + 맨 앞 몽타주 + 1:45 뒤 한 자리). v12는 그 위에
  - 몽타주 위 질문 문구 두 단계: 고통 말 동안 '피부과·대학병원 다 다녀도 / **안 나았다면?**',
    나은 말부터 '그런데 여기서 / **95% 나았다고?**' (Hook 글꼴, 0초 타격음·두 번째 문구에 휙)
  - 2:30 뒤 네 자리에 나은 환자 말 (원장님이 말한 내용을 바로 증언으로 받친다):
    5:33 무자극 치료 → 아토피 엄마 '얼굴에 자극 하나 없이 낫게 해준다는 게 신기'
    11:34 치료 기간 기준 → '한 달쯤부터 계단식으로 확 좋아져'
    14:07 치료 성공률 92~95% → '염증 90%에서 95% 없어졌고' + 아토피 '일상생활도 못 했는데 80% 가라앉아'
    14:50 완치 충분히 가능 → 스테로이드 10년 '밖에 나가도 일반 사람 피부 같더라고요'
시각은 모두 v10 기준. 인터뷰 낱말 '90 / %에서'는 붙여서 자막에 쓴다.
  python3 examples/내원안내_통합_v12.py v10.mp4 인터뷰폴더 v10.srt 출력.mp4"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "examples"))
import importlib
from autoedit import interviews as I, subtitles
V10 = importlib.import_module("내원안내_통합_v10_srt")
V11 = importlib.import_module("내원안내_통합_v11")

for c in V11.A[2:3]:
    c.pop("subs", None)     # '95 %'는 낱말을 붙여 고친다

GROUPS = [  # (v10 시각, 클립들). 0은 맨 앞 몽타주
    (0.0, V11.A),
    (V11.B_AT, V11.B),
    (335.50, [{"id": "v12c1", "video": "yt_NQ2ivd990kc.mp4", "start": 627.64, "end": 637.32, "keep_h": 890,
               "label": "아이 엄마 · 아토피성 습진 3년"}]),
    (694.30, [{"id": "v12d1", "video": "yt_rwNtMRZnhJo.mp4", "start": 234.80, "end": 242.15, "keep_h": 836,
               "label": "23세 대학생 · 필링 뒤 습진·홍조"}]),
    (847.35, [{"id": "v12e1", "video": "yt_cn95hO-Jm4k.mp4", "start": 201.28, "end": 208.58, "keep_h": 840,
               "label": "40세 남성 · 여드름·홍조 10년"},
              {"id": "v12e2", "video": "yt_R-c1EosYeRY.mp4", "start": 593.62, "end": 603.00, "keep_h": 890,
               "label": "23세 대학생 · 아토피 · 먹는 스테로이드", "fix": {"못했었거든요": "못 했었거든요"}}]),
    (890.89, [{"id": "v12f1", "video": "yt_2NIz7f4crX0.mp4", "start": 353.70, "end": 362.45, "keep_h": 890,
               "label": "25세 대학생 · 스테로이드 10년 사용"}]),
]
for _, cl in GROUPS:
    for c in cl:
        c["mode"] = "video"

HOOKS = [  # (몽타주 몇 번째 클립부터, 문구)
    (0, "피부과·대학병원 다 다녀도\\N{\\c&H004040FF&}안 나았다면?"),
    (2, "그런데 여기서\\N{\\c&H0000E5FF&}95% 나았다고?"),
]


def merged_words(src: Path, dst: Path):
    """'90' + '%에서' → '90%에서': 인식기가 퍼센트 기호를 따로 적어 자막에 '90 %'로 나온다."""
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.words.json"):
        ws = json.loads(f.read_text(encoding="utf-8"))
        out = []
        for w in ws:
            if out and w["w"].startswith("%") and out[-1]["w"][-1:].isdigit():
                out[-1] = {**out[-1], "w": out[-1]["w"] + w["w"], "e": w["e"]}
            else:
                out.append(w)
        (dst / f.name).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


def hook_ass(path: Path, spans):
    head = subtitles.HEADER.replace("{capline}", "").replace("{cap}", "Pretendard").replace("{big}", "Pretendard ExtraBold")
    ev = []
    for a, b, t in spans:
        ev.append(f"Dialogue: 4,{subtitles.ts(a)},{subtitles.ts(b)},Hook,,0,0,0,,"
                  "{\\an5\\pos(960,330)\\fs116\\fad(0,150)\\fscx118\\fscy118\\t(0,160,\\fscx100\\fscy100)}" + t)
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def main(v10, lib, srt_in, out):
    v10, lib, out = Path(v10), Path(lib), Path(out)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wd = tmp / "words"
        merged_words(ROOT / "data" / "interviews", wd)
        target = I._loudness(v10)
        rendered = []
        for at, clips in GROUPS:
            rs = []
            for c in clips:
                gain = target - I._loudness(lib / c["video"], c["start"], c["end"] - c["start"])
                p = tmp / f"{c['id']}.mp4"
                I._render_clip(c, lib, wd, max(-12, min(12, gain)), p, tmp)
                rs.append((c, p, I._duration(p)))
            cut = 0.0 if at == 0 else I._quiet_cut(v10, at, before=0.25, after=0.25)
            rendered.append((cut, rs))
        # 이어 붙이기: 본편 조각과 인터뷰를 차례로
        segs, prev = [], 0.0
        for cut, rs in rendered:
            if cut > prev:
                segs.append(("main", prev, cut))
            segs += [("clip", p) for _, p, _ in rs]
            prev = cut
        segs.append(("main", prev, None))
        # 몽타주 질문 문구
        starts = [0.0]
        for _, _, d in rendered[0][1]:
            starts.append(starts[-1] + d)
        spans = [(starts[k], starts[HOOKS[i + 1][0]] if i + 1 < len(HOOKS) else starts[-1], t) for i, (k, t) in enumerate(HOOKS)]
        hook_ass(tmp / "hook.ass", spans)
        inputs, fc, labels = [], [], []
        for k, s in enumerate(segs):
            n = inputs.count("-i")
            if s[0] == "main":
                a, b = s[1], s[2]
                inputs += ["-ss", f"{a:.3f}"] + (["-to", f"{b:.3f}"] if b else []) + ["-i", str(v10)]
                fades = (",afade=t=in:d=0.015" if a > 0 else "") + (f",afade=t=out:st={b - a - 0.015:.3f}:d=0.015" if b else "")
            else:
                inputs += ["-i", str(s[1])]
                fades = ""
            fc.append(f"[{n}:v]setpts=PTS-STARTPTS,fps=30,format=yuv420p[v{k}]")
            fc.append(f"[{n}:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo{fades}[a{k}]")
            labels.append(f"[v{k}][a{k}]")
        fc.append("".join(labels) + f"concat=n={len(segs)}:v=1:a=1[vc][ac]")
        fonts = ROOT / "assets" / "fonts"
        fc.append(f"[vc]ass={tmp / 'hook.ass'}:fontsdir={fonts}[v]")
        # 효과음: 0초 타격+저음, 두 번째 문구에 휙
        sfx = ROOT / "assets" / "sfx"
        n = inputs.count("-i")
        inputs += ["-i", str(sfx / "intro_hit.wav"), "-i", str(sfx / "intro_sub.wav"), "-i", str(sfx / "whoosh_2.wav")]
        t2 = int(spans[1][0] * 1000)
        fc.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.55[s0]")
        fc.append(f"[{n + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.45[s1]")
        fc.append(f"[{n + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.4,adelay={max(0, t2 - 250)}|{max(0, t2 - 250)}[s2]")
        fc.append("[ac][s0][s1][s2]amix=inputs=4:duration=first:normalize=0[a]")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
        # SRT: v10 줄을 밀고 인터뷰 말을 넣는다
        rows, shift = [], 0.0
        bounds = []
        for cut, rs in rendered:
            at = cut + shift
            for c, _, d in rs:
                rows += clip_rows(c, at, d, tmp, wd)
                at += d
            shift += sum(d for *_, d in rs)
            bounds.append((cut, shift))
        for a, b, t in V11.read_srt(Path(srt_in)):
            sh = 0.0
            for cut, s in bounds:
                if a >= cut - 0.1:
                    sh = s
            rows.append((a + sh, b + sh, t))
        V10.write_srt(rows, out.with_suffix(".srt"))
        for (cut, rs), (_, s) in zip(rendered, bounds):
            print(f"v10 {cut:7.2f} → 출력 {cut + s - sum(d for *_, d in rs):7.2f}  +{sum(d for *_, d in rs):.2f}초  " + " / ".join(c["id"] for c, *_ in rs))
        print(f"합계 +{bounds[-1][1]:.2f}초, 문구 {spans}")


def clip_rows(clip, at, dur, tmp: Path, wd: Path):
    words = json.loads((wd / f"{Path(clip['video']).stem}.words.json").read_text(encoding="utf-8"))
    ap = tmp / f"{clip['id']}.srt.ass"
    I._clip_ass(clip, words, ap)
    return [(at + a, at + min(b, dur), t) for a, b, t in V10.cap_lines(ap.read_text(encoding="utf-8"))]


if __name__ == "__main__":
    main(*sys.argv[1:5])
