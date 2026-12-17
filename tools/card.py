from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

img = Image.new("RGB", (1000, 470), "#fbf8ef")
d = ImageDraw.Draw(img)


def label(x, y, txt, size=36, color="#213f35"):
    d.text((x, y), txt, font=ImageFont.truetype("segoeui.ttf", size), fill=color)


label(54, 32, "FIELD NOTES    /    01", 24)
label(54, 92, "Water temperature", 49)
for i, (name, deg) in enumerate([("Morning", 16), ("Evening", 22)]):
    y = 210 + i * 105
    label(54, y, name)
    d.rounded_rectangle(
        (250, y, 250 + deg * 24, y + 52), radius=10, fill=["#7da998", "#c87949"][i]
    )
    label(275 + deg * 24, y, str(deg) + " °C")
img.save(Path(__file__).resolve().parents[1] / "examples" / "temperature.png")
