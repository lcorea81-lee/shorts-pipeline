"""README용 docs/ 이미지 생성: demo.gif, scenes.jpg, build_log.png (ep051 실제 결과물·로그 사용)."""
import json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\shorts-pipeline")
EP = sys.argv[1] if len(sys.argv) > 1 else "ep051"
ep = ROOT / "episodes" / EP
out = ROOT / "docs"
out.mkdir(exist_ok=True)
final = ep / "output" / "final.mp4"

scenes = json.loads((ep / "storyboard.json").read_text(encoding="utf-8"))["scenes"]
starts, t = [], 0.0
for s in scenes:
    starts.append(t)
    t += s["durationSec"]
assert len(starts) == len(scenes) and t > 0

# 1) demo.gif: 씬마다 1.2초씩 이어 붙인 하이라이트 (320px, 10fps)
sel = "+".join(f"between(t,{a + 1:.2f},{a + 2.0:.2f})" for a in starts)
vf = (f"select='{sel}',setpts=N/8/TB,fps=8,scale=240:-1:flags=lanczos,"
      "split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(final), "-an", "-vf", vf,
                str(out / "demo.gif")], check=True)

# 2) scenes.jpg: 각 씬 중간 프레임 5x2 콘택트 시트 (렌더 결과 = 제목/요약/자막 레이아웃 포함)
thumbs = []
for i, (a, s) in enumerate(zip(starts, scenes)):
    f = out / f"_t{i}.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a + s['durationSec'] * 0.6:.2f}",
                    "-i", str(final), "-frames:v", "1", "-vf", "scale=216:384", str(f)], check=True)
    thumbs.append(Image.open(f).convert("RGB"))
    f.unlink()
cols = 5
rows = -(-len(thumbs) // cols)
sheet = Image.new("RGB", (cols * 216 + (cols + 1) * 8, rows * 384 + (rows + 1) * 8), (15, 23, 42))
for i, im in enumerate(thumbs):
    sheet.paste(im, (8 + (i % cols) * 224, 8 + (i // cols) * 392))
sheet.save(out / "scenes.jpg", quality=85)

# 3) build_log.png: 실제 build 로그에서 반복 진행률 줄만 접어서 터미널 화면처럼 렌더
log = (ep / f"build{EP[2:]}.log").read_text(encoding="utf-8", errors="replace").splitlines()
lines, prev = [], None
for ln in log:
    key = re.match(r"(Bundling|Copying public dir|Rendered|Encoded)", ln)
    k = key.group(1) if key else None
    if k and k == prev:
        lines[-1] = ln  # 같은 진행률 줄은 마지막 값만 남김
    else:
        lines.append(ln)
    prev = k
lines = [ln.replace(str(ROOT), "C:\\shorts-pipeline") for ln in lines if ln.strip() != "+"]
font = ImageFont.truetype(r"C:\Windows\Fonts\malgun.ttf", 17)
bold = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 17)
lh, pad = 25, 22
W, H = 1250, pad * 2 + 34 + lh * len(lines)
img = Image.new("RGB", (W, H), (12, 12, 12))
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 34], fill=(32, 32, 32))
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    d.ellipse([14 + i * 22, 11, 26 + i * 22, 23], fill=c)
d.text((90, 7), f"C:\\shorts-pipeline> build.bat {EP}", font=font, fill=(200, 200, 200))
for i, ln in enumerate(lines):
    color = (204, 204, 204)
    f = font
    if ln.startswith("[") and "/3]" in ln: color, f = (97, 214, 214), bold
    elif "[완료]" in ln: color, f = (120, 220, 120), bold
    elif "[안내]" in ln: color = (230, 200, 90)
    elif ln.startswith("=="): color = (110, 110, 110)
    d.text((pad, 34 + pad + i * lh), ln, font=f, fill=color)
img.save(out / "build_log.png", optimize=True)

for p in sorted(out.iterdir()):
    print(p.name, round(p.stat().st_size / 1024), "KB")
