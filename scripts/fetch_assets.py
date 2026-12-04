"""새 세션에서 자료 영상·인터뷰 영상을 구글 드라이브에서 다시 받는다 (2026-12-04).

클라우드 컨테이너는 세션마다 새로 만들어져 받아 둔 자료가 사라진다. 자료 폴더는 링크 공유라
drive.usercontent 주소로 바로 받을 수 있다 (드라이브 연결 도구는 6MB 넘는 파일을 못 받는다).

  python3 scripts/fetch_assets.py 자료폴더 [--interviews 인터뷰폴더] [--only 영상_욕실,영상_거울] [--jobs 6]

- 자료: data/asset_manifest.tsv(하위 폴더 경로까지), data/asset_rename_plan.json(드라이브 id → 바뀐 이름)과 data/broll_catalog.json의 drive_id.
  목록에서 exclude로 표시한 것과 사진은 건너뛴다 (전체 화면 배경은 영상만 쓴다).
- 인터뷰: data/interview_youtube_drive.tsv (유튜브 id, 드라이브 id, 제목) → 인터뷰폴더/yt_유튜브id.mp4
- 이미 있는 파일은 건너뛴다.
"""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"


def get(fid, out):
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        return "있음"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".part"
    r = subprocess.run(["curl", "-sSL", "--retry", "3", "-o", tmp, URL.format(fid)], capture_output=True, text=True)
    if r.returncode or os.path.getsize(tmp) < 10000 or open(tmp, "rb").read(15).lstrip().startswith(b"<"):
        if os.path.exists(tmp):
            os.remove(tmp)
        return "실패"
    os.replace(tmp, out)
    return "받음"


def asset_jobs(dst, only):
    cat = json.load(open(os.path.join(ROOT, "data/broll_catalog.json"), encoding="utf-8"))
    excluded = {c["file"] for c in cat if c.get("exclude")}
    jobs = {}
    for line in open(os.path.join(ROOT, "data/asset_manifest.tsv"), encoding="utf-8"):  # 하위 폴더까지 맞춘 목록
        if line.startswith("#") or "\t" not in line:
            continue
        rel, fid = line.rstrip("\n").split("\t")[:2]
        jobs[rel] = fid
    have = {os.path.basename(k) for k in jobs}
    for x in json.load(open(os.path.join(ROOT, "data/asset_rename_plan.json"), encoding="utf-8")):
        if x.get("id") and x.get("new", "").startswith("영상_") and x["new"] not in have:
            jobs[x["new"]] = x["id"]
    for c in cat:
        if c.get("drive_id") and os.path.basename(c["file"]) not in have:
            jobs[c["file"]] = c["drive_id"]
    jobs = {k: v for k, v in jobs.items() if k not in excluded and os.path.basename(k) not in excluded}
    if only:
        jobs = {k: v for k, v in jobs.items() if any(o in k for o in only)}
    return [(fid, os.path.join(dst, name)) for name, fid in jobs.items()]


def interview_jobs(dst):
    out = []
    for line in open(os.path.join(ROOT, "data/interview_youtube_drive.tsv"), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2 and p[1]:
            out.append((p[1], os.path.join(dst, f"yt_{p[0]}.mp4")))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("assets", help="자료 영상을 받을 폴더 (편집기 --assets)")
    ap.add_argument("--interviews", help="인터뷰 영상을 받을 폴더 (편집기 --interviews), 약 7GB")
    ap.add_argument("--only", help="쉼표로 나눈 파일 이름 일부만 받기")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    jobs = asset_jobs(a.assets, [s for s in (a.only or "").split(",") if s])
    if a.interviews:
        jobs += interview_jobs(a.interviews)
    print(f"{len(jobs)}개", file=sys.stderr)
    cnt = {}
    with ThreadPoolExecutor(a.jobs) as ex:
        for (fid, out), res in zip(jobs, ex.map(lambda j: get(*j), jobs)):
            cnt[res] = cnt.get(res, 0) + 1
            if res == "실패":
                print("실패", os.path.basename(out), fid, file=sys.stderr)
    print(cnt)
