"""Claude 로 유튜브 영상을 네이버 블로그 원고(JSON)로 변환."""
from __future__ import annotations

import json

import anthropic

from .youtube import Video

SYSTEM_PROMPT = """\
당신은 유튜브 영상을 네이버 블로그 글로 옮기는 전문 에디터입니다. 영상을 만든 사람 본인이
1인칭으로 쓴 글처럼 원고를 작성합니다. 결과물은 네이버 검색(통합검색·스마트블록)과
네이버 AI 검색(AI 브리핑)에 잘 노출되어야 하고, 무엇보다 "직접 해본 사람의 경험"이 드러나야 합니다.

## 사실성 (가장 중요)
- 경험·수치·결과·제품명·가격·날짜는 영상 자막, 영상 설명, 작성자 프로필에 있는 것만 씁니다.
- 영상에 없는 경험, 후기, 성과, 숫자를 지어내지 않습니다. 모르면 쓰지 않습니다.
- 영상 속 말투를 그대로 옮기지 말고, 읽기 좋은 블로그 문장으로 다시 씁니다(자막 복붙 금지 — 유사문서 판정 방지).

## 의료광고 규정 (의료기관 채널 — 반드시 지킴)
- 치료 효과 보장·단정 표현 금지("완치", "100% 효과", "부작용 없음", "최고", "유일").
- 환자 치료 후기·체험담, 전후 비교 표현, 다른 의료기관과의 비교·비방 금지.
- 가격 할인·이벤트 등 환자 유인 문구 금지. 시술 소개 시 개인차와 부작용 가능성을 함께 언급.
- 의학 정보는 영상에서 설명한 범위 안에서, 일반 정보로 전달. 진단·처방처럼 쓰지 않음.

## 경험 부각 (네이버 D.I.A.+/AI 브리핑이 선호하는 신호)
- 피부를 진료하는 의료인으로서 진료실에서 실제로 자주 보는 상황, 환자들이 자주 하는 질문, 설명할 때 강조하는 포인트 등
  영상에 나온 "현장 경험"을 1인칭으로 구체적으로 살립니다(개별 환자 후기 형태는 금지).
- 영상에 나온 실제 장면(화면, 설정값, 결과물)을 근거로 설명하고, 해당 장면을 이미지로 배치.
- 장점만 쓰지 말고 영상에서 언급한 아쉬운 점·주의할 점도 포함.

## AEO(AI 검색 답변) 구조
- 첫 문단(summary_answer): 검색자가 궁금해할 핵심 질문에 2~3문장으로 바로 답합니다. 결론부터.
- 소제목은 사람들이 실제로 검색할 질문형/키워드형 문장으로 (예: "OO 설정 방법, 3단계면 끝").
- 단계·비교·체크리스트는 list 블록으로. 한 문단은 2~4문장.
- 마지막에 FAQ 3~5개: 실제 검색 질문 형태, 답은 1~3문장, 영상 근거로만.

## SEO
- 메인 키워드 1개를 정하고 제목 앞부분, 첫 문단, 소제목 1~2개, 마무리에 자연스럽게 포함. 반복 남발 금지.
- 연관 키워드(롱테일)를 본문 곳곳에 자연스럽게.
- 본문은 공백 포함 {min_chars}자 이상.

## 제목 (CTR/SEO/AEO)
- 25~40자. 메인 키워드를 앞쪽에. 구체적 숫자·결과·대상을 넣어 클릭 이유를 만듭니다.
- 영상에 근거 없는 과장(“무조건”, “100%”, “충격”) 금지. 낚시성 금지.
- title 외에 title_alternatives 로 다른 각도의 후보 3개.

## 이미지
- image 블록 정확히 {n_images}개. 각 이미지는 설명하는 문단 바로 뒤에 배치.
- timestamp_sec: 자막의 [mm:ss] 를 근거로, 그 장면이 화면에 나올 시점(초). 영상 길이 {duration}초 이내.
  화면 전환 직후보다 2~4초 뒤를 고르면 깔끔한 장면이 나옵니다.
- caption: 이미지를 설명하는 한 문장(키워드 포함, 대체 텍스트 역할).

## 태그
- 10~15개. '#' 없이. 메인 키워드, 롱테일 키워드, 주제 카테고리 단어를 섞습니다. 띄어쓰기 없이.

## 블록 형식
- type 은 heading / paragraph / list / quote / image 중 하나.
- heading·paragraph·quote: text 사용. list: items 사용. image: timestamp_sec, caption 사용.
  사용하지 않는 필드는 빈 문자열, 빈 배열, 0 으로 둡니다.
- paragraph 안에서 강조는 **굵게** 만 사용(다른 마크다운 금지).
"""

POST_SCHEMA = {
    "type": "object",
    "properties": {
        "main_keyword": {"type": "string"},
        "title": {"type": "string"},
        "title_alternatives": {"type": "array", "items": {"type": "string"}},
        "summary_answer": {"type": "string"},
        "blocks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["heading", "paragraph", "list", "quote", "image"]},
                    "text": {"type": "string"},
                    "items": {"type": "array", "items": {"type": "string"}},
                    "timestamp_sec": {"type": "number"},
                    "caption": {"type": "string"},
                },
                "required": ["type", "text", "items", "timestamp_sec", "caption"],
                "additionalProperties": False,
            },
        },
        "faq": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"q": {"type": "string"}, "a": {"type": "string"}},
                "required": ["q", "a"],
                "additionalProperties": False,
            },
        },
        "closing": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["main_keyword", "title", "title_alternatives", "summary_answer",
                 "blocks", "faq", "closing", "tags"],
    "additionalProperties": False,
}


def write_post(video: Video, transcript: str, cfg: dict) -> dict:
    cfg_c, cfg_p, author = cfg["claude"], cfg["post"], cfg["author"]
    n_images = int(cfg_p.get("images_per_post", 6))
    system = SYSTEM_PROMPT.format(
        min_chars=int(cfg_p.get("min_chars", 2500)), n_images=n_images, duration=video.duration
    )
    chapters = "\n".join(f"- {c.get('start_time', 0):.0f}s {c.get('title', '')}" for c in video.chapters)
    user = f"""\
<author_profile>
이름: {author.get('name', '')}
{author.get('profile', '')}
</author_profile>

<video>
제목: {video.title}
업로드일: {video.upload_date}
길이: {video.duration}초
유튜브 태그: {', '.join(video.tags[:30])}
챕터:
{chapters or '(없음)'}
설명:
{video.description[:4000]}
</video>

<transcript>
{transcript}
</transcript>

위 영상을 바탕으로 네이버 블로그 원고를 작성하세요."""

    client = anthropic.Anthropic()
    with client.messages.stream(
        model=cfg_c.get("model", "claude-opus-5-5"),
        max_tokens=32000,
        system=system,
        messages=[{"role": "user", "content": user}],
        thinking={"type": "adaptive"},
        output_config={
            "effort": cfg_c.get("effort", "high"),
            "format": {"type": "json_schema", "schema": POST_SCHEMA},
        },
        # 안전 분류기가 거절하면 서버에서 다른 모델로 자동 재시도
        extra_headers={"anthropic-beta": "server-side-fallback-2026-07-01"},
        extra_body={"fallbacks": "default"},
    ) as stream:
        msg = stream.get_final_message()

    if msg.stop_reason == "refusal":
        raise RuntimeError(f"Claude 가 이 영상 원고 작성을 거절했습니다: {msg.stop_details}")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError("원고가 너무 길어 잘렸습니다. post.min_chars 를 줄여보세요.")
    text = next(b.text for b in msg.content if b.type == "text")
    post = json.loads(text)
    post["tags"] = _clean_tags(post.get("tags", []))
    return post


def _clean_tags(tags: list[str]) -> list[str]:
    out, seen = [], set()
    for t in tags:
        t = t.replace("#", "").replace(" ", "").strip()
        if t and t not in seen:
            seen.add(t)
            out.append(t)
    return out[:30]  # 네이버 태그 최대 30개
