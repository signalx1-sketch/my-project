# 유튜브 → 네이버 블로그 자동 포스팅

매일 오후 1시에 내 유튜브 채널에서 아직 블로그로 안 만든 영상 1편을 골라서

1. 자막을 가져오고
2. Claude가 **영상 속 내 경험 위주로** 네이버 검색/AI 브리핑용 원고를 쓰고 (제목·태그 포함)
3. 원고가 가리키는 장면을 영상에서 캡처해서
4. 네이버 블로그 에디터에 직접 입력 → 태그 입력 → 발행(또는 임시저장)

까지 자동으로 합니다.

> 네이버는 블로그 글쓰기 API를 2020년에 종료했기 때문에, **내 PC의 브라우저를 조작하는 방식**입니다.
> 그래서 이 프로그램은 클라우드가 아니라 **매일 오후 1시에 켜져 있는 내 PC**에서 돌아야 합니다.

## 1. 설치 (최초 1회)

Python 3.10 이상과 [ffmpeg](https://ffmpeg.org/download.html)가 필요합니다.

**Windows** (PowerShell, 프로젝트 폴더에서)
```powershell
.\scripts\setup_windows.ps1
```

**macOS / Linux**
```bash
bash scripts/setup_mac_linux.sh
```

설치 스크립트가 패키지 설치와 **매일 13:00 자동 실행 등록**까지 합니다.

## 2. 설정

```bash
cp config.example.yaml config.yaml
```
`config.yaml`에서 최소한 이것만 채우세요.

| 항목 | 내용 |
|---|---|
| `youtube.channel_url` | 내 채널 주소 (`https://www.youtube.com/@핸들`) |
| `author.profile` | 나에 대한 사실(직업, 경력, 채널 방향). 글의 "경험" 근거로 쓰입니다 |
| `naver.blog_id` | `blog.naver.com/<아이디>` 의 아이디 |
| `naver.category` | 발행할 카테고리 이름 (비우면 기본) |
| `naver.mode` | `draft`(임시저장) 또는 `publish`(바로 발행) |

## 3. Claude 연결

```bash
ant auth login        # 브라우저로 Claude Console 로그인 (권장)
```
또는 환경변수 `ANTHROPIC_API_KEY` 에 API 키를 넣어도 됩니다.

## 4. 네이버 로그인 (최초 1회, 풀렸을 때)

```bash
.venv/bin/python -m blogauto login          # Windows: .venv\Scripts\python -m blogauto login
```
뜨는 브라우저에서 직접 로그인(‘로그인 상태 유지’ 체크)하고 터미널에서 Enter. 로그인 정보는 `.browser_profile/` 에만 저장되고 비밀번호는 저장하지 않습니다.

## 5. 처음엔 이렇게 확인하세요

```bash
python -m blogauto preview     # 업로드 없이 원고 + 캡처 + 미리보기만
```
`work/<영상ID>/preview.html` 을 열어 글·이미지·태그를 확인합니다.

```bash
python -m blogauto run --force # draft 모드면 네이버에 임시저장까지
```
네이버 블로그 → 글쓰기 → 임시저장 글에서 결과를 확인하고, 괜찮으면 `naver.mode: publish` 로 바꾸세요.

## 명령어

| 명령 | 설명 |
|---|---|
| `python -m blogauto run` | 오늘 분 1편 작성 + 업로드 (스케줄러가 호출, 하루 1번만 실행됨) |
| `python -m blogauto preview` | 업로드 없이 원고/이미지/미리보기 생성 |
| `--video <영상ID>` | 특정 영상으로 지정 |
| `--video-file <경로>` | 캡처용 원본 영상 파일 지정 (다운로드 생략) |
| `--force` | 오늘 이미 올렸어도 실행 |

원고는 `work/<영상ID>/post.json` 에 저장되고, 다시 실행하면 재사용합니다. 원고를 고치고 싶으면 이 파일을 수정하거나 지우고 다시 실행하세요.

## 글 작성 기준 (blogauto/writer.py)

- **사실성**: 경험·수치·결과는 영상 자막/설명/작성자 프로필에 있는 것만. 지어내지 않음. 자막 복붙 금지(유사문서 방지).
- **경험 부각**: 1인칭, 시행착오·판단 이유·아쉬운 점까지 → 네이버 D.I.A.+ / AI 브리핑이 보는 "직접 경험" 신호.
- **AEO**: 첫 문단에서 핵심 질문에 바로 답, 질문형 소제목, 단계는 목록, 끝에 FAQ.
- **제목**: 25~40자, 메인 키워드 앞쪽, 구체적 숫자/결과, 과장·낚시 금지. 후보 3개도 같이 저장.
- **태그**: 10~15개, 메인 + 롱테일 + 주제어.
- **이미지**: 설명하는 문단 바로 뒤에 해당 장면 캡처, `▲ 설명` 캡션.

## 문제 해결

| 증상 | 해결 |
|---|---|
| 영상 다운로드 403/봇 확인 오류 | `pip install -U yt-dlp`, [Deno](https://deno.com) 설치, `youtube.cookies_from_browser: chrome` 설정, 또는 `youtube.local_video_dir` 에 원본 영상 폴더 지정 |
| "로그인이 풀렸습니다" | `python -m blogauto login` 다시 실행 |
| 에디터 입력/발행 단계에서 멈춤 | `logs/` 의 스크린샷과 `logs/errors.log` 확인. 네이버가 화면을 바꾸면 `blogauto/naver.py` 위쪽 `SEL` 선택자만 고치면 됩니다 |
| PC가 1시에 꺼져 있었음 | Windows/macOS 는 켜진 뒤 자동 실행. 하루 1편 중복 방지됨 |
