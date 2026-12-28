# 🎬 shorts-pipeline

> **주제 한 줄 → 유튜브 쇼츠 `final.mp4`까지** 로컬(Windows 11)에서 자동으로 만드는 AI 영상 제작 파이프라인
> 채널: **응원석 타임머신** — 1990년대 K리그 서포터즈 역사를 9:16 애니메이션풍 쇼츠로 복원

<p align="center">
  <img src="docs/demo.gif" width="240" alt="ep051 완성 영상 하이라이트">
  &nbsp;&nbsp;
  <img src="docs/scenes.jpg" width="560" alt="ep051 씬별 렌더 결과">
</p>
<p align="center"><sub>ep051 「열 번째로 태어난 천마 서포터」 — 10개 씬, 87초, 전 과정 자동 생성</sub></p>

---

## 목차
1. [한눈에 보기](#1-한눈에-보기)
2. [아키텍처](#2-아키텍처)
3. [AI 활용 방식](#3-ai-활용-방식)
4. [실행 방법](#4-실행-방법)
5. [실행 화면](#5-실행-화면)
6. [핵심 코드 발췌](#6-핵심-코드-발췌)
7. [트러블슈팅](#7-트러블슈팅)
8. [보안·저장소 정책](#8-보안저장소-정책)
9. [폴더 구조](#9-폴더-구조)

---

## 1. 한눈에 보기

| 항목 | 내용 |
|---|---|
| 입력 | 쇼츠 주제 한 줄 (예: "성남 서포터즈 창단 이야기") |
| 출력 | `episodes/epXXX/output/final.mp4` (1080×1920, 30fps, -14 LUFS) |
| 제작 단위 | 에피소드 1편 = `storyboard.json` 1개 + 씬 6~12개 |
| 오케스트레이터 | **Claude Code** (에이전트) + `CLAUDE.md` 작업 규칙 |
| 이미지 | **Nano Banana 3** (Gemini 이미지 모델) — 9:16 애니메이션풍 배경 |
| 영상 클립(선택) | **Higgsfield MCP** — 지정한 씬만 9:16 `.mp4` |
| 음성 | **ElevenLabs MCP** (`eleven_multilingual_v2`, 고정 보이스) / Edge-TTS 폴백 |
| 렌더링 | **Remotion** (React로 영상 레이아웃) |
| 합성 | **FFmpeg** — 나레이션 + BGM 믹싱, 음량 정규화 |
| 버전 관리 | `build.bat` 종료 시 자동 `git commit` + `push` |

제작 실적: `ep001` ~ `ep053` (53편)

---

## 2. 아키텍처

```mermaid
flowchart TD
    U["👤 사용자: 주제 입력"] --> C["🤖 Claude Code 에이전트<br/>(CLAUDE.md 규칙 + 메모리)"]

    subgraph A["① 기획 단계 — 에이전트가 직접 수행"]
        C --> R["자료 조사<br/>하이텔 원문 · 웹 출처"]
        R --> S["storyboard.json 작성<br/>대본 · 자막 · 요약 · 영문 이미지 프롬프트"]
        S --> V["ElevenLabs MCP<br/>씬별 한국어 음성 mp3"]
        S -.선택.-> H["Higgsfield MCP<br/>씬별 9:16 mp4"]
    end

    subgraph B["② 빌드 단계 — build.bat epXXX"]
        G["[0/3] generate_nb3.py<br/>Nano Banana 3 이미지 생성"] --> T1["[1/3] tts_merge.py<br/>음성 길이 측정 → durationSec 동기화"]
        T1 --> RM["[2/3] Remotion render<br/>9:16 video.mp4"]
        RM --> T2["[3/3] tts_merge.py<br/>나레이션 + BGM 믹싱 · loudnorm"]
        T2 --> F["🎞️ final.mp4"]
        F --> GH["git commit + push"]
    end

    V --> T1
    H --> RM
    S --> G
```

### 데이터 흐름의 중심: `storyboard.json`
모든 단계가 이 파일 하나를 읽고 쓴다. 단계 간 결합도가 낮아서 **어느 단계든 단독 재실행**이 가능하다.

| 필드 | 쓰는 쪽 | 읽는 쪽 | 역할 |
|---|---|---|---|
| `title` | 에이전트 | Remotion | 화면 상단 고정 제목 (2줄, 줄당 12자) |
| `visualStyle` | 에이전트(고정값) | generate_nb3 | 에피소드 전체 화풍 통일 |
| `scenes[].narration` | 에이전트 | ElevenLabs | TTS 원문 (한글만) |
| `scenes[].caption` | 에이전트 | Remotion | 하단 자막 (줄당 14자) |
| `scenes[].summaryPoints` | 에이전트 | Remotion | 중앙 요약 불릿 2~3개 |
| `scenes[].imagePrompt` | 에이전트 | generate_nb3 | 영문 장면 묘사 |
| `scenes[].mediaPath` | generate_nb3 / Higgsfield | Remotion | 배경 이미지·영상 경로 (자동 기입) |
| `scenes[].durationSec` | **tts_merge** | Remotion | 실제 음성 길이 + 0.3초 |

👉 실제 예시: [`showcase/04_storyboard.sample.json`](showcase/04_storyboard.sample.json)

### 화면 레이아웃 (1080×1920)
```
┌──────────────────────┐
│   TOP: 영상 제목 고정   │  ← title (노란색, 2줄)
│                      │
│  ① 요약 불릿           │  ← summaryPoints
│  ② 요약 불릿           │
│   [배경: 이미지/영상]    │  ← mediaPath + Ken Burns 모션
│                      │
│  ┌────────────────┐  │
│  │ BOTTOM: 자막     │  │  ← caption
│  └────────────────┘  │
└──────────────────────┘
```

---

## 3. AI 활용 방식

이 프로젝트에서 AI는 "코드를 대신 짜 주는 도구"가 아니라 **제작 공정 전체를 맡는 에이전트**로 쓰인다.

### 3-1. Claude Code = PD 겸 작가 겸 오퍼레이터
- **작업 규칙의 코드화 — `CLAUDE.md`**
  에피소드 번호 부여, 씬 수(6~8), 첫 씬 3초 훅, 자막 글자 수, 이미지 프롬프트 공식, 음성 ID까지 전부 문서로 고정했다. 에이전트는 매번 이 규칙을 읽고 같은 품질로 만든다.
- **장기 메모리 — 실수의 재발 방지**
  사용자 피드백과 시행착오를 메모리 파일로 남겨 다음 에피소드에 자동 반영한다. 예:
  - "나레이션의 숫자·영어는 ElevenLabs가 잘못 읽는다" → 나레이션은 한글로만 (`1998` → `천구백구십팔`)
  - "마지막 씬은 시청자 질문으로 끝낸다" → `여러분 팀의 …?`
  - 서포터즈 용어 표기 규칙, 역사적 사실관계 출처별 신뢰도
- **1차 사료 기반 대본**
  1990년대 PC통신(하이텔) 축구동 게시글 원문을 로컬에 두고, 에이전트가 날짜·작성자·게시글 번호로 사실을 확인한 뒤 대본을 쓴다. 출처가 약한 주장은 대본에서 뺀다.
- **MCP로 외부 AI 서비스 호출**
  ElevenLabs(음성)·Higgsfield(영상)를 에이전트가 MCP 도구로 직접 호출하고, 결과 파일을 정해진 경로에 저장한다.

### 3-2. 생성형 모델 역할 분담

| 단계 | 모델 / 서비스 | 활용 포인트 |
|---|---|---|
| 대본·프롬프트 | Claude (Claude Code) | 사료 → 35~90초 대본, 씬별 영문 프롬프트 |
| 배경 이미지 | Nano Banana 3 (Gemini Image) | `visualStyle` 접두어로 화풍 통일, **참고 이미지(ref)로 엠블럼·유니폼 재현** |
| 영상 클립 | Higgsfield (선택) | 혼합 모드: "1번 씬만 영상" 같은 씬 단위 지정 |
| 음성 | ElevenLabs `eleven_multilingual_v2` | 채널 고정 보이스로 톤 일관성 |
| 폴백 음성 | Edge-TTS `ko-KR-InJoonNeural` | MCP 음성이 없을 때 빌드가 멈추지 않도록 |

### 3-3. 프롬프트 설계
- **스타일 / 내용 분리**: 화풍은 `visualStyle` 하나로 고정하고, 씬 프롬프트는 `[인물·사물과 동작] + [햇살·바람 같은 낮 배경] + [카메라 구도]` 공식으로 쓴다.
- **저작권 필터 회피**: 특정 스튜디오 이름은 쓰지 않고, 화풍을 묘사어로 풀어 쓴다 (`1990s Japanese theatrical hand-drawn anime film still …`).
- **글자 금지**: 생성 이미지 속 한글은 잘 깨져서 `no text`가 기본이다. 꼭 필요한 글자는 후처리(PIL)로 직접 그린다.
- **참고 이미지 순서 지칭**: `scene_03_1_emblem.png`, `scene_03_2_uniform.png` → 프롬프트에서 "the first / second reference image"로 부른다.

---

## 4. 실행 방법

### 요구 사항
- Windows 11, Python 3.12, Node.js (Remotion), FFmpeg/ffprobe (PATH 등록)
- Python 패키지: `google-genai`, `pillow`, `edge-tts`
- 환경 변수: `GEMINI_API_KEY` (없으면 이미지 생성 단계만 건너뜀), 선택: `NB3_MODEL_ID`
- Claude Code + ElevenLabs MCP (+ 선택: Higgsfield MCP)

### 설치
```bat
cd engine
npm install
pip install google-genai pillow edge-tts
setx GEMINI_API_KEY "<your-key>"
```

### 사용
**A. 에이전트에게 맡기기 (권장)** — Claude Code에서:
```
성남 서포터즈 창단 이야기로 쇼츠 만들어줘
```
→ 폴더 생성 → 조사 → `storyboard.json` → 음성 생성 → `build.bat` → `final.mp4` 보고

**B. 직접 빌드** — `storyboard.json`과 음성이 준비된 경우:
```bat
build.bat ep051
```

**배경 미디어 모드**
| 지시 | 동작 |
|---|---|
| (기본) | 모든 씬 Nano Banana 3 이미지 |
| "전체 힉스필드" | 모든 씬 Higgsfield 9:16 영상 |
| "1번만 힉스필드" / "혼합" | 지정 씬만 영상, 나머지는 이미지 |

---

## 5. 실행 화면

### `build.bat ep051` 터미널 출력
<sub>실제 빌드 로그 (`episodes/ep051/build051.log`). 반복되는 진행률 줄만 접어서 표시함.</sub>

![build.bat 실행 화면](docs/build_log.png)

### 결과물
| 하이라이트 GIF | 씬별 렌더 결과 |
|---|---|
| <img src="docs/demo.gif" width="200"> | <img src="docs/scenes.jpg" width="520"> |

> `docs/` 이미지는 [`docs/make_docs.py`](docs/make_docs.py)로 실제 `final.mp4`와 빌드 로그에서 다시 만들 수 있다.
> `python docs/make_docs.py ep051`

---

## 6. 핵심 코드 발췌

전체 원본은 `engine/`에 있다. [`showcase/`](showcase/)에는 핵심 로직만 주석과 함께 정리했다.

| 파일 | 내용 |
|---|---|
| [`01_image_generation.py`](showcase/01_image_generation.py) | 씬별 참고 이미지 첨부, 재실행 안전(이미 있으면 건너뜀), 키가 없을 때의 처리 |
| [`02_audio_sync_and_mix.py`](showcase/02_audio_sync_and_mix.py) | ffprobe 길이 측정 → `durationSec` 동기화, BGM 믹싱 + loudnorm, 파일 잠금 우회 |
| [`03_remotion_template.tsx`](showcase/03_remotion_template.tsx) | 씬 누적 `<Sequence>` 배치, 이미지/영상 자동 분기, Ken Burns 모션, 길이 자동 계산 |
| [`04_storyboard.sample.json`](showcase/04_storyboard.sample.json) | 실제 에피소드(ep051) 스토리보드 앞 2개 씬 |

### 설계 포인트 요약
```python
# 씬 길이는 사람이 정하지 않는다 — 실제 음성 길이가 곧 씬 길이
scene["durationSec"] = round(audio_duration(mp3) + PADDING_SEC, 2)
```
```tsx
// 영상 전체 길이 = durationSec 합 (Remotion calculateMetadata)
const totalSec = props.scenes.reduce((acc, s) => acc + s.durationSec, 0);
```
```python
# 모든 생성 단계는 재실행 안전 — 이미 있으면 건너뛰어 API 크레딧 절약
if scene.get("mediaPath") or save_path.exists():
    return None
```

---

## 7. 트러블슈팅

실제 53편을 만들며 겪은 문제와 해결책이다.

### 파이프라인 / 빌드

| 증상 | 원인 | 해결 |
|---|---|---|
| 자막과 음성이 어긋나거나 씬이 일찍 끊김 | `durationSec`을 손으로 넣음 | `tts_merge.py`가 ffprobe로 실제 길이를 재서 덮어씀. 그래서 빌드 [1/3]에서 **렌더 전에** 먼저 실행 |
| [1/3]에서 "video.mp4 파일이 없어 합성을 건너뜁니다" | 정상 동작. 같은 스크립트가 [1/3] 동기화, [3/3] 합성에 두 번 쓰임 | 무시해도 됨. [3/3]에서 합성됨 |
| `final.mp4` 덮어쓰기 실패 (PermissionError) | 영상 플레이어가 파일을 열고 있음 (Windows 잠금) | `final_new.mp4`로 우회 저장. 빌드 후 어느 파일이 최신인지 확인 |
| 터미널 한글이 `ڵȭ` 처럼 깨짐 | cmd 기본 코드페이지(cp949) | `build.bat` 첫 줄 `chcp 65001`. 파일은 UTF-8(BOM 없음)으로 저장 |
| `storyboard.json` 파싱 오류 | 메모장이 BOM 붙여 저장 | UTF-8 **BOM 없음** 강제 (CLAUDE.md 규칙) |
| 하이텔 원문 TXT가 깨짐 | 1990년대 원문은 cp949 | 읽을 때 `encoding="cp949"` 지정 |
| 렌더마다 "Copying public dir 16.1 GB" | `--public-dir=../episodes` → 모든 에피소드 미디어 복사 | 알려진 한계. 개선 후보: 렌더할 에피소드만 임시 public 폴더로 연결 |
| 이미지 생성 단계 통째로 스킵 | `GEMINI_API_KEY` 미설정 | 의도된 동작(실패 대신 건너뜀). `setx GEMINI_API_KEY ...` 후 새 터미널 |
| 첫 업로드 때 `engine/`이 빈 링크로 올라갈 뻔함 | `engine/` 안에 Remotion 템플릿의 `.git`이 남아 있어 하위 저장소로 인식 | `engine/.git` → `engine/.git-remotion-template`로 이름 변경 후 다시 추가 |

### 음성 (ElevenLabs)

| 증상 | 해결 |
|---|---|
| 숫자·영어를 이상하게 읽음 (`1998`, `FC`, `XL`) | 나레이션은 **한글로만**: `천구백구십팔`, `에프씨`, `엑스라지`. 자막은 숫자 그대로 둠. TTS 전 정규식 `[0-9A-Za-z]` 검사 |
| 다시 빌드할 때마다 크레딧 소모 | `assets/audio/<scene_id>.mp3`가 있으면 재생성하지 않음 |
| 정확한 날짜가 어색하게 들림 | 나레이션은 "사월 말"처럼 월 + 초/중/말로, 정확한 날짜는 자막에만 |

### 이미지 (Nano Banana 3)

| 증상 | 해결 |
|---|---|
| 프롬프트가 거부됨 (저작권 필터) | 스튜디오·작품 이름 대신 화풍 묘사어 사용 |
| 구단 엠블럼이 엉뚱하게 그려짐 | `assets/ref/scene_XX_1_emblem.png` 참고 이미지 첨부 + "the first reference image" 지칭 |
| 깃발의 엠블럼이 **좌우 반전** | "not mirrored"로는 부족. "flat rectangular banner held with both hands, front side facing the viewer, lettering reading left to right"로 해결 |
| 별 개수·연도 같은 작은 숫자가 틀림 | 재생성으로는 안 고쳐짐. PIL로 영역을 채운 뒤 다각형·폰트로 직접 그림. **썸네일에서는 멀쩡해 보이므로 확대 검수 필수** |
| 이미지 속 한글이 깨짐 (`동` → `당`, `문`) | 모델이 글자를 지운 판을 만들게 하고, 글자는 PIL(맑은 고딕)로 각도에 맞춰 회전해 합성 |
| "football"이 미식축구공으로 나옴 | "round black-and-white association soccer ball (not an American football)" |
| 뒷모습인데 앞면 스폰서 로고가 등에 찍힘 | 뒷모습 프롬프트에 "plain shirt backs with numbers only, no lettering" |
| 기준 이미지 편집으로 구조 변경(찢기, 배치 이동)이 안 됨 | 편집은 **작은 국소 수정**에만 사용. 구조 변경은 처음부터 재생성 |
| 옷 갈아입히기 편집 시 일부 인물만 바뀜 | 기준 이미지 없이 유니폼 ref + "every single supporter wearing the same outfit"으로 재생성 |

---

## 8. 보안·저장소 정책

- **API 키는 코드·저장소에 없음.** `GEMINI_API_KEY` 등은 환경 변수로만 읽고 `.env`는 `.gitignore` 처리. 업로드 전 `sk-`, `AIza`, `ghp_`, `api_key=` 패턴을 스캔했다.
- **미디어는 업로드하지 않음.** 에피소드의 `mp4 / mp3 / wav / jpg / png`(약 15.7GB)는 제외하고 `storyboard.json` 등 텍스트만 올린다.
- **제3자 원문 아카이브 제외.** 하이텔 원문 TXT(191MB)는 로컬에만 둔다.
- `node_modules/`, `dist/`, `out/`, `__pycache__/`, `*.bak` 제외.
- 빌드 성공 시 자동 커밋·푸시 (`build.bat` 마지막 단계). 변경이 없으면 건너뛰고, 푸시가 실패해도 빌드는 성공으로 처리한다.

---

## 9. 폴더 구조

```
shorts-pipeline/
├── build.bat                  # 일괄 빌드: 이미지 → 음성 동기화 → 렌더 → 합성 → git push
├── CLAUDE.md                  # 에이전트 작업 규칙 (워크플로·스키마·프롬프트 규칙)
├── README.md
├── docs/                      # README 이미지 + 생성 스크립트
├── showcase/                  # 핵심 로직 발췌본
├── channel/                   # 채널 배너·프로필·워터마크·소개문
├── engine/
│   ├── scripts/
│   │   ├── generate_nb3.py    # Nano Banana 3 이미지 생성
│   │   └── tts_merge.py       # 음성 길이 동기화 + 최종 합성
│   ├── src/
│   │   ├── Root.tsx           # Composition 정의 (길이 자동 계산)
│   │   └── ShortsTemplate.tsx # 9:16 화면 템플릿
│   └── package.json
└── episodes/
    └── epXXX/
        ├── storyboard.json    # ← 저장소에 올라가는 것은 텍스트뿐
        ├── assets/            # (로컬) 씬 이미지·음성·BGM·ref
        └── output/            # (로컬) video.mp4, final.mp4
```
