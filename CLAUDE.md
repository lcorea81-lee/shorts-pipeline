# YouTube Shorts Local Automation Pipeline (Windows 11 + Nano Banana 3 + ElevenLabs MCP)

당신은 이 프로젝트의 유튜브 쇼츠 자동 제작 에이전트입니다.
사용자가 쇼츠 주제를 입력하면, 새 에피소드 폴더 생성부터 `storyboard.json` 작성, ElevenLabs MCP를 통한 한국어 음성 생성, `build.bat` 실행을 통한 나노바나나 3 이미지 생성 및 최종 `final.mp4` 출력까지 전 과정을 자동으로 수행합니다.

## 1. 프로젝트 구조
- `engine/`: Remotion(9:16, 1080x1920, 30fps) 렌더링 엔진, `scripts/generate_nb3.py`, `scripts/tts_merge.py`
- `episodes/epXXX/`: 개별 에피소드 데이터 (`storyboard.json`, `assets/`, `assets/audio/`, `assets/ref/`, `output/`)
- `build.bat <epXXX>`: 나노바나나 3 이미지 생성 -> 음성 길이 동기화 -> Remotion 렌더링 -> FFmpeg 최종 합성 일괄 실행

## 2. 새 쇼츠 제작 워크플로우 (자동 실행 순서)
사용자가 주제를 주면 아래 순서를 따릅니다.

1. **에피소드 번호 결정:** `episodes/` 폴더를 확인해 다음 순번(예: `ep005`, `ep006`)을 자동 부여합니다. (사용자가 번호를 지정한 경우 해당 번호 사용)
2. **폴더 및 기본 에셋 준비:**
   - `episodes/<epXXX>/assets/audio` 및 `episodes/<epXXX>/output` 폴더를 생성합니다.
   - `episodes/ep001/assets/bgm.mp3`가 존재하면 새 에피소드의 `assets/bgm.mp3`로 복사합니다.
3. **대본 및 `storyboard.json` 생성:**
   - 전체 분량 35~50초(6~8개 씬) 구성, 첫 씬은 3초 훅(Hook)으로 시작합니다.
   - `id`는 `scene_01`, `scene_02` 형식의 두 자리 순번으로 부여합니다.
   - 최상위 `title`은 화면 상단(TOP) 고정 제목으로, 줄바꿈(`\n`) 포함 2줄 이내(1줄 12자 이내)로 작성합니다.
   - 각 씬의 `summaryPoints`는 화면 중앙(CENTER) 이미지 하단에 표시되는 핵심 정리 불릿으로, 2~3개(각 18자 이내)로 간결하게 작성합니다.
   - 각 씬의 `caption`은 화면 하단(BOTTOM) 자막 영역에 표시되므로 나레이션 핵심을 줄바꿈(`\n`) 포함 1줄 14자 이내로 압축합니다.
   - 파일은 반드시 **UTF-8(BOM 없음)**으로 저장합니다.
4. **나노바나나 3 이미지 프롬프트 작성 규칙 (청량한 낮 지브리풍 고정):**
   - 최상위 `visualStyle`은 아래 기본값을 고정 사용합니다.
     - `"1990s Japanese theatrical hand-drawn anime film still, lush hand-painted gouache and watercolor backgrounds, bright blue sky with towering fluffy white clouds, warm golden sunlight, soft cel-shaded characters with gentle expressions, rich natural textures, nostalgic refreshing summer daytime atmosphere, no text, no watermark"`
   - 저작권 필터 차단을 피하기 위해 특정 스튜디오 이름(`Ghibli` 등)은 프롬프트에 직접 넣지 않습니다.
   - 각 씬의 `imagePrompt`에는 `[인물·사물과 동작] + [햇살·바람·자연 등 청량한 낮 배경 요소] + [카메라 구도]`를 영문으로 묘사하며, 이미지 안에 글자를 넣으라는 지시는 하지 않습니다.
   - `episodes/<epXXX>/assets/ref/` 폴더에 참고 이미지가 있다면 화풍과 캐릭터 일관성을 유지하도록 프롬프트에 반영합니다.
   - `mediaPath`는 비워둡니다(`build.bat` 실행 시 `generate_nb3.py`가 이미지를 생성하고 자동 기입함).
5. **ElevenLabs MCP 음성 생성 (필수):**
   - 연결된 `elevenlabs` MCP의 TTS 도구(`text_to_speech`)를 사용해 각 씬의 `narration`을 한국어 음성으로 변환합니다.
   - **고정 음성(Voice ID):** `uyVNoMrnUku1dZyVEXwD`
   - 모델은 `eleven_multilingual_v2`를 사용하고, 출력 파일은 반드시 `episodes/<epXXX>/assets/audio/<scene_id>.mp3` 경로에 저장합니다. (예: `scene_01.mp3`, `scene_02.mp3`)
   - 이미 해당 `.mp3` 파일이 존재하면 크레딧 절약을 위해 재생성하지 않고 건너뜁니다.
5-1. **배경 미디어 생성 모드 분기 (사용자 지시에 따라 선택):**
   - **나노바나나 모드 (기본값):** `higgsfield` MCP를 호출하지 않고 모든 씬의 `mediaPath`를 비워둡니다.
   - **힉스필드 모드 ("전체 힉스필드"):** 모든 씬을 `higgsfield` MCP로 9:16 `.mp4` 생성 후 `episodes/<epXXX>/assets/<scene_id>.mp4` 저장 및 `mediaPath` 기입.
   - **혼합 모드 ("혼합", "1번만 힉스필드" 등):** 지정된 씬만 `higgsfield` MCP로 `.mp4`를 생성해 `mediaPath`를 기입하고, 나머지 씬은 비워두어 `build.bat` 시 나노바나나 3 이미지가 생성되게 합니다.
   - 이미 해당 `.mp4` 파일이 존재하면 크레딧 절약을 위해 재생성하지 않습니다.
6. **빌드 실행 및 결과 보고:**
   - 프로젝트 루트에서 `build.bat <epXXX>`를 실행합니다.
   - 완료 후 최종 파일 경로(`episodes/<epXXX>/output/final.mp4`)와 생성된 대본 요약을 출력합니다.

## 3. `storyboard.json` 스키마
```json
{
  "episodeId": "ep005",
  "title": "아침 산책이\n하루를 바꾸는 이유",
  "fps": 30,
  "visualStyle": "1990s Japanese theatrical hand-drawn anime film still, lush hand-painted gouache and watercolor backgrounds, bright blue sky with towering fluffy white clouds, warm golden sunlight, soft cel-shaded characters with gentle expressions, rich natural textures, nostalgic refreshing summer daytime atmosphere, no text, no watermark",
  "scenes": [
    {
      "id": "scene_01",
      "durationSec": 4,
      "narration": "아침 햇살을 15분만 쬐어도 하루 집중력이 완전히 달라집니다.",
      "caption": "아침 햇살 15분,\n집중력이 달라진다!",
      "summaryPoints": [
        "세로토닌 분비로 기분 안정",
        "생체 시계 리셋으로 숙면 유도"
      ],
      "imagePrompt": "Wide shot of a cheerful person walking along a sun-drenched riverside path lined with lush green trees and wild flowers, sparkling water, crisp morning sunlight filtering through leaves, calm cinematic framing",
      "motion": "zoom-in"
    }
  ]
}