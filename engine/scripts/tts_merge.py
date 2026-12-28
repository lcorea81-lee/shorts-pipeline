import asyncio
import json
import subprocess
import sys
from pathlib import Path
import edge_tts

# Edge-TTS 폴백용 설정 (ElevenLabs MCP 음성이 없을 때만 사용)
VOICE = "ko-KR-InJoonNeural"
RATE = "+10%"  # 쇼츠용 약간 빠른 속도 (기본값: "+0%")
PADDING_SEC = 0.3  # 씬 끝 짧은 여백(초)


def get_audio_duration(file_path: Path) -> float:
    """ffprobe로 오디오 파일의 정확한 길이(초)를 측정합니다."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(file_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


async def generate_tts(text: str, output_path: Path):
    """Edge-TTS로 텍스트를 mp3 음성으로 변환합니다."""
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE)
    await communicate.save(str(output_path))


async def process_episode(episode_name: str):
    root_dir = Path(__file__).resolve().parents[2]  # C:\shorts-pipeline
    ep_dir = root_dir / "episodes" / episode_name
    storyboard_path = ep_dir / "storyboard.json"
    assets_dir = ep_dir / "assets"
    audio_dir = assets_dir / "audio"  # ElevenLabs MCP 음성 저장 폴더
    output_dir = ep_dir / "output"

    assets_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not storyboard_path.exists():
        print(f"[오류] 파일이 없습니다: {storyboard_path}")
        sys.exit(1)

    # 1. storyboard.json 읽기 (UTF-8)
    with open(storyboard_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    audio_files = []
    print(f"[{episode_name}] 씬별 음성 확인 및 길이 동기화 시작...")

    # 2. 씬별 음성 확인(ElevenLabs MCP 우선 -> Edge-TTS 폴백) 및 길이 측정
    for scene in data.get("scenes", []):
        scene_id = scene["id"]
        narration = scene.get("narration", "").strip()

        mcp_mp3 = audio_dir / f"{scene_id}.mp3"
        raw_mp3 = assets_dir / f"{scene_id}_raw.mp3"
        padded_wav = assets_dir / f"{scene_id}.wav"

        if narration:
            if mcp_mp3.exists():
                target_mp3 = mcp_mp3
                source_label = "ElevenLabs MCP"
            else:
                if not raw_mp3.exists():
                    await generate_tts(narration, raw_mp3)
                target_mp3 = raw_mp3
                source_label = "Edge-TTS"

            dur = get_audio_duration(target_mp3)
            total_dur = round(dur + PADDING_SEC, 2)

            # 씬 끝에 여백(무음)을 붙이고 44.1kHz 스테레오 WAV로 규격 통일
            subprocess.run([
                "ffmpeg", "-y", "-i", str(target_mp3),
                "-af", f"apad=pad_dur={PADDING_SEC}",
                "-ar", "44100", "-ac", "2",
                "-t", str(total_dur),
                str(padded_wav)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

            scene["durationSec"] = total_dur
            audio_files.append(padded_wav)
            print(f"  - {scene_id}: {total_dur}초 준비 완료 ({source_label})")
        else:
            # 나레이션이 없는 씬은 무음 생성
            total_dur = scene.get("durationSec", 3)
            subprocess.run([
                "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-t", str(total_dur), str(padded_wav)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            audio_files.append(padded_wav)

    # 3. 업데이트된 durationSec을 storyboard.json에 저장
    with open(storyboard_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("storyboard.json의 씬 길이(durationSec)가 실제 음성에 맞춰 업데이트되었습니다.")

    # 4. 씬별 음성을 하나의 narration.wav로 이어 붙이기
    concat_list = assets_dir / "concat_list.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for af in audio_files:
            safe_path = str(af.resolve()).replace("\\", "/")
            f.write(f"file '{safe_path}'\n")

    narration_wav = assets_dir / "narration.wav"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list), "-c", "copy", str(narration_wav)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"통합 나레이션 생성 완료: {narration_wav}")

    # 5. video.mp4와 오디오(나레이션 + 선택적 BGM) 합성
    video_mp4 = output_dir / "video.mp4"
    final_mp4 = output_dir / "final.mp4"
    bgm_mp3 = assets_dir / "bgm.mp3"

    if not video_mp4.exists():
        print(f"\n[안내] {video_mp4} 파일이 없어 합성을 건너뜁니다. Remotion 렌더링 후 다시 실행해 주세요.")
        return

    # 플레이어가 final.mp4를 열고 있으면 덮어쓰기가 막히므로 final_new.mp4로 대신 저장
    if final_mp4.exists():
        try:
            open(final_mp4, "ab").close()
        except PermissionError:
            final_mp4 = output_dir / "final_new.mp4"
            print(f"[안내] final.mp4가 다른 프로그램에서 열려 있어 {final_mp4.name}로 저장합니다.")

    print("FFmpeg 영상 + 오디오 최종 합성 중...")
    if bgm_mp3.exists():
        # BGM이 있으면 볼륨 15%로 믹싱 + 유튜브 권장 음량(-14 LUFS) 정규화
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_mp4),
            "-i", str(narration_wav),
            "-stream_loop", "-1", "-i", str(bgm_mp3),
            "-filter_complex",
            "[2:a]volume=0.15[bgm];[1:a][bgm]amix=inputs=2:duration=first[a];[a]loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-shortest", str(final_mp4)
        ]
    else:
        # BGM이 없으면 나레이션만 정규화하여 합성
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_mp4),
            "-i", str(narration_wav),
            "-filter_complex", "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-shortest", str(final_mp4)
        ]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"\n[완료] 최종 쇼츠 영상 생성됨: {final_mp4}")


if __name__ == "__main__":
    ep = sys.argv[1] if len(sys.argv) > 1 else "ep001"
    asyncio.run(process_episode(ep))