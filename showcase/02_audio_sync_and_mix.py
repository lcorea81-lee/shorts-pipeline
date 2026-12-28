"""[발췌] 음성 길이 ↔ 씬 길이 동기화 + 최종 믹싱 — 원본: engine/scripts/tts_merge.py

핵심 아이디어
- 씬 길이를 사람이 정하지 않는다. 실제 TTS 음성 길이(ffprobe) + 0.3초 여백 = durationSec
- 음성 소스 우선순위: ElevenLabs MCP로 미리 만든 mp3 → 없으면 Edge-TTS 폴백
- BGM은 15%로 깔고 유튜브 권장 음량 -14 LUFS로 정규화
- 플레이어가 final.mp4를 잡고 있으면(Windows 파일 잠금) final_new.mp4로 우회 저장
"""
import subprocess
from pathlib import Path

PADDING_SEC = 0.3


def audio_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def sync_scene(scene: dict, audio_dir: Path, assets: Path) -> Path:
    """씬 음성을 44.1kHz 스테레오 WAV(+여백)로 통일하고 durationSec을 실제 길이로 갱신."""
    mp3 = audio_dir / f"{scene['id']}.mp3"          # ElevenLabs MCP 결과
    if not mp3.exists():
        mp3 = assets / f"{scene['id']}_raw.mp3"      # Edge-TTS 폴백 결과 (생성 코드는 원본 참고)
    total = round(audio_duration(mp3) + PADDING_SEC, 2)
    wav = assets / f"{scene['id']}.wav"
    subprocess.run(["ffmpeg", "-y", "-i", str(mp3), "-af", f"apad=pad_dur={PADDING_SEC}",
                    "-ar", "44100", "-ac", "2", "-t", str(total), str(wav)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    scene["durationSec"] = total   # → storyboard.json에 저장 → Remotion이 이 값으로 타임라인 계산
    return wav


def writable_output(final_mp4: Path) -> Path:
    """Windows에서 영상 플레이어가 열어 둔 파일은 덮어쓸 수 없으므로 미리 확인."""
    if final_mp4.exists():
        try:
            open(final_mp4, "ab").close()
        except PermissionError:
            return final_mp4.with_name("final_new.mp4")
    return final_mp4


def mix_final(video: Path, narration: Path, bgm: Path, final_mp4: Path):
    final_mp4 = writable_output(final_mp4)
    cmd = ["ffmpeg", "-y", "-i", str(video), "-i", str(narration),
           "-stream_loop", "-1", "-i", str(bgm),             # BGM이 짧으면 반복
           "-filter_complex",
           "[2:a]volume=0.15[bgm];[1:a][bgm]amix=inputs=2:duration=first[a];"
           "[a]loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
           "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-shortest", str(final_mp4)]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return final_mp4
