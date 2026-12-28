import json
import os
import sys
from io import BytesIO
from pathlib import Path
from google import genai
from google.genai import types
from PIL import Image

# Google AI Studio에서 확인한 Nano Banana 3 최신 모델 ID를 입력하세요
MODEL_ID = os.environ.get("NB3_MODEL_ID", "gemini-2.5-flash-image")


def process_episode(episode_name: str):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("[안내] GEMINI_API_KEY가 없어 나노바나나3 이미지 생성을 건너뜁니다.")
        return

    client = genai.Client(api_key=api_key)
    root_dir = Path(__file__).resolve().parents[2]
    ep_dir = root_dir / "episodes" / episode_name
    storyboard_path = ep_dir / "storyboard.json"
    assets_dir = ep_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    with open(storyboard_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 에피소드 전체 화풍 통일용 스타일 접두어
    style_prefix = data.get("visualStyle", "Cinematic photorealistic, clean lighting, 9:16 vertical")
    updated = False

    print(f"[{episode_name}] 나노바나나 3 이미지 생성 시작...")
    for scene in data.get("scenes", []):
        scene_id = scene["id"]

        # Higgsfield MCP로 만든 .mp4가 있거나 mediaPath가 이미 채워져 있으면 건너뜀
        if scene.get("mediaPath") or (assets_dir / f"{scene_id}.mp4").exists():
            print(f"  - {scene_id}: 기존 미디어 유지 ({scene.get('mediaPath') or f'{scene_id}.mp4'})")
            continue

        prompt = scene.get("imagePrompt", "").strip()
        save_path = assets_dir / f"{scene_id}.jpg"
        rel_media_path = f"{episode_name}/assets/{scene_id}.jpg"

        if save_path.exists():
            if scene.get("mediaPath") != rel_media_path:
                scene["mediaPath"] = rel_media_path
                updated = True
            print(f"  - {scene_id}: 기존 이미지 유지")
            continue

        if not prompt:
            continue

        full_prompt = f"{prompt}. Style: {style_prefix}. Vertical 9:16 aspect ratio."
        # 씬 전용 참고 이미지(assets/ref/<scene_id>_*.png|jpg)가 있으면 함께 전달 (엠블럼 등 재현용)
        refs = [Image.open(p) for p in sorted((ep_dir / "assets" / "ref").glob(f"{scene_id}_*"))
                if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
        try:
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=[*refs, full_prompt] if refs else full_prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(aspect_ratio="9:16"),
                ),
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data:
                    img = Image.open(BytesIO(part.inline_data.data)).convert("RGB")
                    img.save(save_path, "JPEG", quality=90)
                    scene["mediaPath"] = rel_media_path
                    updated = True
                    print(f"  - {scene_id}: 생성 완료 ({save_path.name})")
                    break
        except Exception as e:
            print(f"  [오류] {scene_id} 생성 실패: {e}")

    if updated:
        with open(storyboard_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    ep = sys.argv[1] if len(sys.argv) > 1 else "ep001"
    process_episode(ep)
	
	