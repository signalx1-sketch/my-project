#!/bin/bash
# 영상 편집 도구를 설치한다. 클라우드 컨테이너는 세션마다 새로 만들어져서 설치한 도구가 사라지므로
# 새 세션에서 한 번 돌린다 (환경의 Setup script나 세션 시작 훅에 등록해 두면 자동).
# 이미 설치돼 있으면 건너뛰고, 하나가 실패해도 나머지는 계속 설치한다.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="$HOME/tools"
HF_VERSION="0.8.191"
mkdir -p "$TOOLS"
export DO_NOT_TRACK=1 HYPERFRAMES_NO_TELEMETRY=1

step() { echo "[setup] $*" >&2; }

step "파이썬 패키지 (음성 인식, 슬라이드 읽기, 폰트 변환)"
pip install -q -r "$ROOT/requirements.txt" >&2 || step "pip 설치 실패"

if ! command -v soffice >/dev/null || ! command -v pdftoppm >/dev/null; then
  step "LibreOffice / poppler (슬라이드 그리기)"
  (apt-get update -qq && apt-get install -y -qq libreoffice-impress poppler-utils) >&2 || step "LibreOffice 설치 실패"
fi

step "HyperFrames $HF_VERSION + 렌더용 크롬 + 스킬"
(cd "$TOOLS" && npx -y "hyperframes@$HF_VERSION" browser ensure) >&2 || step "HyperFrames 크롬 준비 실패"
(cd "$TOOLS" && npx -y "hyperframes@$HF_VERSION" skills update) >&2 || step "HyperFrames 스킬 설치 실패"

if [ ! -f "$ROOT/assets/vendor/gsap.min.js" ]; then
  step "GSAP (CDN이 막혀 있어 npm에서 받는다)"
  tmp=$(mktemp -d)
  (cd "$tmp" && npm pack gsap@3.14.2 --silent && tar xzf gsap-3.14.2.tgz package/dist/gsap.min.js \
    && mkdir -p "$ROOT/assets/vendor" && cp package/dist/gsap.min.js "$ROOT/assets/vendor/") >&2 || step "GSAP 실패"
  rm -rf "$tmp"
fi

step "Remotion"
(cd "$ROOT/remotion" && npm install --silent --no-audit --no-fund) >&2 || step "Remotion 설치 실패"

if [ ! -d "$TOOLS/OpenMontage/.git" ]; then
  step "OpenMontage"
  git clone --depth 1 https://github.com/calesthio/OpenMontage "$TOOLS/OpenMontage" >&2 || step "OpenMontage 받기 실패"
fi
pip install -q pyyaml pydantic jsonschema python-dotenv >&2 || step "OpenMontage 의존성 실패"

# earshot: 코드로 만드는 효과음 252개(sfx render)와 소리 분석. 무거워서(torch 약 1GB, 5~10분) 따로 켠다:
# EARSHOT=1 bash scripts/setup_tools.sh
EARSHOT_DIR="$TOOLS/earshot"
if [ "${EARSHOT:-0}" = "1" ] && [ ! -x "$EARSHOT_DIR/.venv/bin/earshot" ]; then
  step "earshot (효과음)"
  [ -d "$EARSHOT_DIR/.git" ] || GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 https://github.com/Leonxlnx/earshot "$EARSHOT_DIR" >&2
  (python3 -m venv "$EARSHOT_DIR/.venv" \
    && "$EARSHOT_DIR/.venv/bin/pip" install -q torch --index-url https://download.pytorch.org/whl/cpu \
    && "$EARSHOT_DIR/.venv/bin/pip" install -q -e "$EARSHOT_DIR[mcp]") >&2 || step "earshot 설치 실패"
fi

if [ ! -d "$HOME/.claude/skills/real-sfx" ]; then
  step "real-sfx 스킬 (진짜 녹음 효과음 배치, Clipwing/skills)"
  tmp=$(mktemp -d)
  (GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/Clipwing/skills "$tmp/skills" \
    && mkdir -p "$HOME/.claude/skills" && cp -r "$tmp/skills/skills/real-sfx" "$HOME/.claude/skills/real-sfx" \
    && python3 "$HOME/.claude/skills/real-sfx/scripts/setup.py" init --uisfx --index) >&2 || step "real-sfx 설치 실패"
  rm -rf "$tmp"
fi

if [ ! -f "$TOOLS/kiwi_model/sj.morph" ]; then
  step "Kiwi 형태소 분석기 (자막 줄바꿈)"
  tmp=$(mktemp -d)
  (cd "$tmp" && pip download -q kiwipiepy --no-deps --only-binary :all: -d . && pip install -q --no-deps ./kiwipiepy-*.whl \
    && pip download -q "kiwipiepy_model>=0.24,<0.25" --no-deps --no-binary :all: -d . && tar xzf kiwipiepy_model-*.tar.gz \
    && mkdir -p "$TOOLS/kiwi_model" && cp -r kiwipiepy_model-*/kiwipiepy_model/* "$TOOLS/kiwi_model/") >&2 || step "Kiwi 설치 실패 (줄바꿈은 낱말 규칙만)"
  rm -rf "$tmp"
fi

if [ ! -f "$TOOLS/mediapipe/face_landmarker.task" ] || [ ! -f "$TOOLS/mediapipe/selfie_multiclass.tflite" ] || ! python3 -c "import mediapipe" 2>/dev/null; then
  step "MediaPipe 얼굴 랜드마크 (실눈 장면 찾기)"
  (pip install -q mediapipe && (ldconfig -p | grep -q libEGL.so.1 || (apt-get update -qq && apt-get install -y -q libegl1 libgles2) >/dev/null) \
    && mkdir -p "$TOOLS/mediapipe" && curl -sSfL -o "$TOOLS/mediapipe/face_landmarker.task" \
    https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task \
    && curl -sSfL -o "$TOOLS/mediapipe/selfie_multiclass.tflite" \
    https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite) >&2 \
    || step "MediaPipe 설치 실패 (실눈 장면도 얼굴로 둔다)"
fi

# 외부 영상 스킬 (2026-12-11 사용자 요청, 검사한 커밋에 고정):
# ghost-editor(세로 릴스 편집·19가지 스타일·레퍼런스 따라 하기), claude-shorts(긴 영상→쇼츠 점수·자르기),
# viral-video-replicator(레퍼런스 영상 구조 분석→재현 프롬프트)
for spec in "ghost-editor kurbaitaev/ghost-editor 68584c7f4eb73690bb9f5b63c4039149222f16fc" \
            "claude-shorts AgriciDaniel/claude-shorts a369fad9d84287edbb8fa3ab515f268e770f683b" \
            "viral-video-replicator dingtom336-gif/viral-video-replicator dde67e034b3dbe681fa31d6ccdb8d7d038b4e8e7"; do
  set -- $spec
  if [ ! -d "$HOME/.claude/skills/$1" ]; then
    step "$1 스킬"
    (git clone -q https://github.com/$2 "$HOME/.claude/skills/$1" && git -C "$HOME/.claude/skills/$1" checkout -q "$3") >&2 || step "$1 설치 실패"
  fi
done
if [ -d "$HOME/.claude/skills/ghost-editor" ] && ! python3 -c "import whisper, google.genai" 2>/dev/null; then
  step "ghost-editor 의존성 (whisper, google-genai, 효과음·음악 라이브러리)"
  (pip install -q openai-whisper google-genai faster-whisper \
    && python3 "$HOME/.claude/skills/ghost-editor/scripts/library_restore.py") >&2 || step "ghost-editor 의존성 실패"
fi
if [ -d "$HOME/.claude/skills/claude-shorts/remotion" ] && [ ! -d "$HOME/.claude/skills/claude-shorts/remotion/node_modules" ]; then
  (cd "$HOME/.claude/skills/claude-shorts/remotion" && npm install --silent) >&2 || step "claude-shorts Remotion 설치 실패"
fi

# 영상 편집에 안 쓰는 웹·앱 UI 스킬은 꺼 둔다 (매 대화 목록에 들어가 토큰만 쓴다, 2026-12-11). 되살리려면 skills-off에서 다시 옮긴다.
mkdir -p "$HOME/.claude/skills-off"
for s in animate animate-expo animation-performance animation-vocabulary apple-design ask-emil ask-sonner awesome-design break-ui choreograph emil-design-eng find-animation-opportunities fix-layout-shift gestures impeccable improve-animations interrupt-ui learn-taste mobile-native pick-ui-library prototype remove-animations review-animations session-start-hook taste-skill write-swift; do
  [ -d "$HOME/.claude/skills/$s" ] && { rm -rf "$HOME/.claude/skills-off/$s"; mv "$HOME/.claude/skills/$s" "$HOME/.claude/skills-off/$s"; }
done

step "끝"
