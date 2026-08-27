"""Create the short product walkthrough from verified browser screenshots."""

from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
OUTPUT = ROOT / "docs" / "pathfinder-walkthrough.mp4"
ORDER = [
    ("home.png", "PATHFINDER  /  A CAREER GRAPH, NOT A LADDER"),
    ("roles.png", "EXPLORE CONNECTED ROLES AND THEIR SKILLS"),
    ("planner.png", "START WITH THE SKILLS YOU ALREADY HAVE"),
    ("roadmap.png", "TRAVERSE TO A PERSONAL, ACTIONABLE ROADMAP"),
    ("graph.png", "FOLLOW EVERY ROLE, SKILL, COURSE AND PROJECT"),
]


def prepare(name: str, caption: str, width: int = 1280, height: int = 720) -> np.ndarray:
    image = Image.open(SHOTS / name).convert("RGB")
    image.thumbnail((width, height), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (width, height), "#111c16")
    canvas.paste(image, ((width - image.width) // 2, (height - image.height) // 2))
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.rectangle((0, height - 58, width, height), fill=(17, 28, 22, 228))
    font = ImageFont.load_default(size=18)
    draw.text((32, height - 39), caption, fill="#d8ff4f", font=font)
    draw.text((width - 190, height - 39), "COGNODB APP", fill="#f3f1e8", font=font)
    return np.asarray(canvas)


def main() -> None:
    frames = [prepare(name, caption) for name, caption in ORDER]
    fps = 20
    seconds_per_scene = 3
    transition_frames = 10
    with imageio.get_writer(OUTPUT, fps=fps, codec="libx264", quality=8) as writer:
        for index, frame in enumerate(frames):
            for _ in range(fps * seconds_per_scene):
                writer.append_data(frame)
            if index + 1 < len(frames):
                following = frames[index + 1]
                for step in range(1, transition_frames + 1):
                    alpha = step / (transition_frames + 1)
                    blended = (frame * (1 - alpha) + following * alpha).astype(np.uint8)
                    writer.append_data(blended)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
