"""앱 아이콘 생성. 지도 위 3개 브랜드 핀 모양."""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BG = (13, 17, 23)
PINS = [  # (상대 중심 x, y, 반지름, 색)
    (0.50, 0.33, 0.145, (226, 35, 26)),    # CGV
    (0.31, 0.60, 0.125, (176, 111, 216)),  # 메가박스
    (0.69, 0.60, 0.125, (75, 155, 255)),   # 롯데시네마
]

def pin(d, cx, cy, r, color, S):
    """원 + 아래로 뾰족한 꼬리 + 가운데 구멍."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    d.polygon([(cx - r * .62, cy + r * .70),
               (cx + r * .62, cy + r * .70),
               (cx, cy + r * 1.95)], fill=color)
    h = r * .36
    d.ellipse([cx - h, cy - h, cx + h, cy + h], fill=BG)

def render(size, pad=0.0):
    S = size * 4  # 4배로 그린 뒤 축소 = 안티에일리어싱
    img = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(img)
    scale = 1.0 - pad
    for fx, fy, fr, color in PINS:
        cx = (0.5 + (fx - 0.5) * scale) * S
        cy = (0.5 + (fy - 0.5) * scale) * S
        pin(d, cx, cy, fr * scale * S, color, S)
    return img.resize((size, size), Image.LANCZOS)

for name, size, pad in [("icon-192.png", 192, 0.0),
                        ("icon-512.png", 512, 0.0),
                        ("apple-touch-icon.png", 180, 0.06),
                        ("icon-maskable-512.png", 512, 0.26)]:
    render(size, pad).save(os.path.join(OUT, name), optimize=True)
    print("wrote", name)
