"""[발췌] 나노바나나 3(Gemini 이미지) 씬별 배경 생성 — 원본: engine/scripts/generate_nb3.py

핵심 아이디어
- 에피소드 공통 화풍(visualStyle) + 씬 프롬프트(imagePrompt)를 합쳐 9:16 이미지 생성
- assets/ref/<scene_id>_* 참고 이미지를 함께 보내 엠블럼·유니폼 같은 디테일을 재현
- 이미 있는 결과물(.jpg / Higgsfield .mp4)은 건너뛰어 API 크레딧을 아낌
- API 키는 코드에 두지 않고 환경 변수(GEMINI_API_KEY)에서만 읽음
"""
import os
from io import BytesIO
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

MODEL_ID = os.environ.get("NB3_MODEL_ID", "gemini-2.5-flash-image")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


def load_scene_refs(ref_dir: Path, scene_id: str) -> list[Image.Image]:
    """scene_03_1_emblem.png, scene_03_2_uniform.png … 처럼 이름순으로 정렬된 참고 이미지.
    프롬프트에서는 'the first reference image', 'the second …'로 순서를 지칭한다."""
    return [Image.open(p) for p in sorted(ref_dir.glob(f"{scene_id}_*"))
            if p.suffix.lower() in IMAGE_EXT]


def generate_scene_image(client, scene: dict, style: str, ep_dir: Path) -> Path | None:
    scene_id = scene["id"]
    assets = ep_dir / "assets"
    save_path = assets / f"{scene_id}.jpg"

    # 재실행 안전성(idempotent): 결과물이 있으면 다시 만들지 않는다
    if scene.get("mediaPath") or save_path.exists() or (assets / f"{scene_id}.mp4").exists():
        return None

    prompt = f"{scene['imagePrompt']}. Style: {style}. Vertical 9:16 aspect ratio."
    refs = load_scene_refs(assets / "ref", scene_id)

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=[*refs, prompt] if refs else prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="9:16"),
        ),
    )
    for part in response.candidates[0].content.parts:
        if part.inline_data:
            Image.open(BytesIO(part.inline_data.data)).convert("RGB").save(save_path, "JPEG", quality=90)
            return save_path
    return None


def main(ep_dir: Path, storyboard: dict):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:  # 키가 없으면 실패 대신 건너뛰고 나머지 파이프라인은 계속 진행
        print("[안내] GEMINI_API_KEY가 없어 이미지 생성을 건너뜁니다.")
        return
    client = genai.Client(api_key=api_key)
    for scene in storyboard["scenes"]:
        try:
            path = generate_scene_image(client, scene, storyboard["visualStyle"], ep_dir)
            if path:  # Remotion이 읽을 상대 경로를 storyboard에 기록
                scene["mediaPath"] = f"{ep_dir.name}/assets/{path.name}"
        except Exception as e:  # 한 씬이 실패해도 다른 씬은 계속 생성
            print(f"[오류] {scene['id']} 생성 실패: {e}")
