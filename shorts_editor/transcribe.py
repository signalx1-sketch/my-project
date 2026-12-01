"""faster-whisper 음성 인식 (단어 단위 타임스탬프)."""
import logging

log = logging.getLogger(__name__)

_models: dict = {}

# 음성 인식 힌트: 피부과·한의원 용어를 미리 알려 주면 오타가 줄어듦 (더마허브 영상에 자주 나오는 말)
KO_PROMPT = ("피부과 한의원 진료 영상입니다. 아토피, 지루성 피부염, 주사피부염, 안면홍조, 접촉성 피부염, 모낭염, "
             "여드름, 이소티논, 이소트레티노인, 스테로이드, 엘리델, 프로토픽, 항생제, 한약재, 태선화, 각질, 홍반, "
             "가려움, 진물, 장벽, 보습제, 클렌징, 레이저, 혈관 확장, 재발, 부작용.")


def transcribe(path: str, model_name: str = "small", language: str | None = "ko") -> list[dict]:
    """[{start, end, text, words:[{start,end,text}]}] 반환. 실패하면 빈 리스트."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        log.warning("faster-whisper 미설치: 자막 없이 진행합니다.")
        return []
    try:
        model = _models.get(model_name)
        if model is None:
            model = _models[model_name] = WhisperModel(model_name, device="auto", compute_type="int8")
        # PyAV 버전 차이 문제를 피하려고 ffmpeg로 직접 디코딩해서 넘김
        from .media import load_audio
        segments, _ = model.transcribe(load_audio(path), language=language, word_timestamps=True,
                                       vad_filter=True, beam_size=5,
                                       initial_prompt=KO_PROMPT if language == "ko" else None)
        result = []
        for s in segments:
            words = [{"start": round(float(w.start), 2), "end": round(float(w.end), 2), "text": w.word.strip()}
                     for w in (s.words or []) if w.word.strip()]
            result.append({"start": round(float(s.start), 2), "end": round(float(s.end), 2),
                           "text": s.text.strip(), "words": words})
        return result
    except Exception:  # 음성 인식 실패해도 편집은 계속
        log.exception("음성 인식 실패")
        return []
