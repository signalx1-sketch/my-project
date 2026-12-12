"""큰 파일을 드라이브 '유튜브완성본'에 올린다 (2026-12-12, 드라이브 커넥터 7MB 한도 우회).

원장님 계정에 설치한 Apps Script 웹 앱(scripts/drive_upload_apps_script.gs)이 업로드 자리를 만들고,
여기서 32MB씩 이어 올린다. 웹 앱 주소는 원장님 드라이브의 구글 문서 '클로드_업로드주소'에 있다
(세션은 드라이브 커넥터로 그 문서를 읽어 DRIVE_UPLOAD_URL로 넘긴다. 레포·채팅에 적지 않는다).

사용법: DRIVE_UPLOAD_URL=... python scripts/drive_upload.py 파일 [드라이브에서 쓸 이름]
"""
import json
import mimetypes
import os
import sys
import time
from pathlib import Path

import requests

CHUNK = 32 * 1024 * 1024  # 256KB의 배수


def main():
    src = Path(sys.argv[1])
    name = sys.argv[2] if len(sys.argv) > 2 else src.name
    url = os.environ["DRIVE_UPLOAD_URL"].strip()
    size = src.stat().st_size
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    r = requests.post(url, data=json.dumps({"name": name, "size": size, "mimeType": mime}),
                      headers={"Content-Type": "application/json"}, timeout=120)
    r.raise_for_status()
    info = r.json()
    if "uploadUrl" not in info:
        sys.exit(f"웹 앱 오류: {info}")
    up = info["uploadUrl"]
    pos = 0
    with src.open("rb") as f:
        while pos < size:
            f.seek(pos)
            chunk = f.read(CHUNK)
            end = pos + len(chunk) - 1
            for attempt in range(5):
                try:
                    r = requests.put(up, data=chunk, timeout=600,
                                     headers={"Content-Range": f"bytes {pos}-{end}/{size}"})
                    break
                except requests.RequestException as e:
                    print("  다시 시도", attempt + 1, e)
                    time.sleep(5 * (attempt + 1))
            else:
                sys.exit("업로드 실패")
            if r.status_code in (200, 201):
                f_id = r.json().get("id")
                print(f"완료: {name} ({size / 1e6:.0f}MB) https://drive.google.com/file/d/{f_id}/view")
                return
            if r.status_code != 308:
                sys.exit(f"업로드 오류 {r.status_code}: {r.text[:300]}")
            rng = r.headers.get("Range")
            pos = int(rng.split("-")[1]) + 1 if rng else 0
            print(f"  {pos / size:.0%}")


if __name__ == "__main__":
    main()
