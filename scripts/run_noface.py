"""얼굴 없는 TTS 편: 얼굴 관련 규칙을 끄고 편집기를 돌린다 (2026-12-03~04, 피부장벽 경고 편).

편집기와 같은 인자를 받는다. 예:
  python3 scripts/run_noface.py 작업/raw.mp4 -o 작업/out.mp4 --work 작업/work --plan examples/장벽_경고.plan.json \
    --assets 자료 --broll examples/장벽_경고.broll.json --slides 작업/slides.pptx --cards examples/장벽_경고.cards.json \
    --interviews 인터뷰 --face 0 --keep-squint --no-beauty --no-ai
"""
import sys, runpy
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autoedit import broll, cuts
broll.INTRO_FACE = 0.0          # 맨 앞 얼굴 3.5초 없음
broll.INTRO_FACE_AFTER_HOOK = 0.0  # 하이라이트가 없는 편은 이 값이 맨 앞을 비웠다 (코메닥 롱폼03: 첫 4.5초가 빈 배경)
broll.MAX_NO_FACE = 1e9         # 얼굴 없이 이어지는 구간 제한 없음
broll.AVOID_AFTER_CHAPTER = 0.0  # 챕터 제목 뒤 얼굴 자리가 없으니 빈 배경이 된다 (환절기 편: 본편 첫 3.5초가 빔)
broll.START_FACE = 0.0
broll.OUTRO_WORDS = ()          # 얼굴이 없으니 끝인사도 자료로 덮는다 (v4: 끝 7초가 빈 배경)
cuts.mark_repeats = lambda w: 0  # 낭독이라 말 반복·끊김·군말이 없다
cuts.mark_restarts = lambda w: 0
cuts.detect_drawls = lambda *a, **k: []
cuts.detect_fillers_asr = lambda *a, **k: []
if "--raw-voice" in sys.argv:  # 쉼 있는 낭독(tts_voice.CALM): 쉼을 숨소리로 보고 지우지 않고, 잡음 제거·압축 없이 생성된 소리 그대로 쓴다
    sys.argv.remove("--raw-voice")  # (2026-12-27 코메닥 롱폼03: 쉼 68곳이 지워져 '음성이 이질감이 든다')
    from autoedit import render, timeline
    timeline.JOIN_GAP = 1.0  # 문장 사이 0.2초 자투리도 자르지 않는다
    cuts.detect_nonspeech = lambda *a, **k: []
    render.clean_mouth_noise = lambda speech, out: speech
    render.enhance_voice = lambda speech, out: speech
_init = broll._Board.__init__
def _init_full(self, tl, assets):  # 얼굴 영상이 없으니 마지막 6.5초(구독 안내 얼굴 자리)도 자료로 덮는다
    _init(self, tl, assets); self.end = tl.duration
broll._Board.__init__ = _init_full
runpy.run_module("autoedit", run_name="__main__")
