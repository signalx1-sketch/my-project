# 원장님 클론 목소리 (ElevenLabs) 사용법

다른 세션·다른 편집기(쇼츠 등)에서 원장님 목소리로 내레이션을 만들 때 이 설정을 그대로 쓴다.
기준 코드: `scripts/tts_voice.py` (이 레포, 브랜치 `claude/video-editor-dev-bxjigr`). 이 파일이 바뀌면 이 문서도 함께 고친다.

## 목소리와 설정 (2026-12-03 사용자 확정)
- voice_id: `Cztc2D2ngONkUIli32BE` (전문가 클론 PVC, 한국어)
- 모델: `eleven_multilingual_v2`
  - 2026-12-04: 샘플을 22개(약 3시간)로 늘려 다시 학습하는 중이다. 학습이 끝나면 v4와 비교해서 기본 모델을 다시 정한다. 정해지면 이 줄을 고친다.
- voice_settings: `stability 0.7, similarity_boost 1.0, style 0, use_speaker_boost true, speed 1.1`
  - 속도는 API의 speed로만 1.1배로 맞춘다. 만든 뒤에 소리를 빠르게 돌리지 않는다.
- 앞뒤 문장을 `previous_text` / `next_text`에 같이 넣는다. 문장끼리 억양이 자연스럽게 이어진다.
- 출력 형식: `output_format=mp3_44100_192`
  - 지금 요금제(creator)에서는 PCM이 막혀 있다.
- **먹먹함 보정 EQ는 항상 건다.** 생성 목소리는 실제 녹음보다 3~4kHz가 약 5dB, 8~10kHz가 약 2.5dB 약하다. EQ를 건 뒤 실제 목소리와 닮은 정도가 0.932에서 0.947로 올랐다.
  ```
  ffmpeg -i in.mp3 -af "equalizer=f=3500:width_type=o:w=1:g=4.5,equalizer=f=9000:width_type=o:w=1.2:g=2.5,equalizer=f=800:width_type=o:w=1:g=-1.5,equalizer=f=16000:width_type=o:w=1:g=-2" -ar 44100 -ac 1 out.wav
  ```

## 호출 방법
```
POST https://api.elevenlabs.io/v1/text-to-speech/Cztc2D2ngONkUIli32BE?output_format=mp3_44100_192
xi-api-key: proxy-injected
{"text": "...", "model_id": "eleven_multilingual_v2",
 "voice_settings": {"stability":0.7,"similarity_boost":1.0,"style":0,"use_speaker_boost":true,"speed":1.1},
 "previous_text": "앞 문장", "next_text": "뒤 문장"}
```
- 이 레포가 있으면: `python3 scripts/tts_voice.py "문장" -o out.wav --prev "앞 문장" --next "뒤 문장"`

## 쇼츠·이야기체 대본 (2026-12-04)
- 쇼츠는 `speed 1.0`으로 읽는다. 1.1로 문장을 몰아 읽으면 초당 6.9글자가 되는데, 원장님 실제 빠르기는 5.7글자라 숨 돌릴 틈이 없다.
- 문장 하나씩 만들고 문장 사이에 쉼을 0.4~0.7초 넣는다. 반전·질문 뒤에는 0.6~0.7초를 쉰다.
- 생성할 때마다 목소리 높이가 문장마다 110~196Hz로 들쭉날쭉하다. 문장마다 3번 만들어 원장님 높이(약 155Hz, 가편 22개 중간값)에 가장 가까운 것을 고른다:
  `python3 scripts/tts_voice.py "문장" -o s01.wav --prev "앞 문장" --next "뒤 문장" --takes 3 --speed 1.0`
  (`tts_voice.tts_best`). 글자 사용량은 3배가 된다.
- 보정 EQ는 `tts_voice`가 한 번 건다. 편집기에서 목소리 압축·고음 강조를 또 걸지 않는다.
- 안정성(stability)이나 style을 바꿔도 짧은 이야기 문장의 높이는 올라가지 않았다 (0.5, style 0.3 모두 시험). 설정은 그대로 둔다.

## API 키
- 키는 채팅이나 코드에 쓰지 않는다. 클라우드 환경의 네트워크 시크릿(호스트 `api.elevenlabs.io`, 헤더 `xi-api-key`)에 저장해 두면 프록시가 넣어 준다. 그래서 코드에는 `proxy-injected`라고만 적는다.
- 다른 환경에서 401/403이 나면 그 환경에 시크릿이 없는 것이다. `request_credential`로 사용자에게 저장을 부탁한다.

## 주의
- 0.05처럼 끝이 5인 소수는 '영쩜 영 오'로 띄어 적는다. '영 점 영오'는 '영구(0.09)'로 들렸다 (2026-12-27 코메닥 롱폼03). 숫자가 든 문단은 만든 뒤 음성 인식으로 숫자를 확인한다.
- 클론 목소리로 만든 음성 파일(mp3/wav)은 git에 올리지 않는다.
- 목소리 학습 샘플을 추가하거나 지우면 학습이 다시 시작되고, 사용자가 일레븐랩스 사이트에서 인증을 다시 해야 한다.
- 사용량은 월 131,000자 한도다. 긴 대본은 문단 단위로 나눠 만든다.
