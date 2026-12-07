from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

from models import AnnouncementState


ROOT = Path(__file__).resolve().parent
SANTA_SUNSHINE = ROOT / "assets" / "santa-sunshine.jpg"
CHRISTMAS_BACKGROUND = ROOT / "assets" / "christmas-training-background.jpg"

BG = "#050a12"
CARD = "#0d1724"
CARD_2 = "#111e2d"
TEXT = "#fff8e8"
MUTED = "#a8b8c9"
TEAL = "#22d3c5"
PINK = "#f472aa"
GOLD = "#ffd75e"
ICE = "#dffbff"


def _background(width: int, height: int) -> Image.Image:
    if CHRISTMAS_BACKGROUND.exists():
        source = Image.open(CHRISTMAS_BACKGROUND).convert("RGBA")
        return ImageOps.fit(source, (width, height), Image.Resampling.LANCZOS)
    return Image.new("RGBA", (width, height), BG)


def _place_mascot(canvas: Image.Image) -> None:
    if not SANTA_SUNSHINE.exists():
        return
    mascot = Image.open(SANTA_SUNSHINE).convert("RGBA")
    mascot.thumbnail((142, 142), Image.Resampling.LANCZOS)
    canvas.alpha_composite(mascot, (45, 35))


def _card(canvas: Image.Image, box: tuple[int, int, int, int], accent: str) -> None:
    # Supersample panel geometry so rounded edges and fine frost lines remain
    # smooth after Pillow renders the final 900×1200 announcement.
    scale = 3
    x1, y1, x2, y2 = box
    panel_width = x2 - x1 + 1
    panel_height = y2 - y1 + 1
    large = Image.new("RGBA", (panel_width * scale, panel_height * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(large)
    bounds = (2 * scale, 2 * scale, (panel_width - 3) * scale, (panel_height - 3) * scale)
    draw.rounded_rectangle(
        bounds,
        24 * scale,
        fill=(8, 15, 25, 226),
        outline=(110, 129, 150, 235),
        width=2 * scale,
    )

    # A second matching rounded outline is clipped to its upper section to
    # create frost without using a mismatched elliptical arc.
    frost = Image.new("RGBA", large.size, (0, 0, 0, 0))
    frost_draw = ImageDraw.Draw(frost)
    frost_draw.rounded_rectangle(
        (4 * scale, 4 * scale, (panel_width - 5) * scale, (panel_height - 5) * scale),
        22 * scale,
        outline=(223, 251, 255, 220),
        width=2 * scale,
    )
    frost_mask = Image.new("L", frost.size, 0)
    ImageDraw.Draw(frost_mask).rectangle((0, 0, frost.width, 34 * scale), fill=255)
    frost.putalpha(ImageChops.multiply(frost.getchannel("A"), frost_mask))
    large.alpha_composite(frost)
    draw = ImageDraw.Draw(large)
    draw.line(
        (28 * scale, 3 * scale, (panel_width - 28) * scale, 3 * scale),
        fill=accent,
        width=3 * scale,
    )

    panel = large.resize((panel_width, panel_height), Image.Resampling.LANCZOS)
    canvas.alpha_composite(panel, (x1, y1))


def render_training(state: AnnouncementState, destination: Path, width: int, height: int) -> None:
    from render_image import beveled_frame, event_stamp, fitted_font, font, gradient_text

    now = state.training_updated_at or state.generated_at or datetime.now(UTC)
    canvas = _background(width, height)
    draw = ImageDraw.Draw(canvas)

    _card(canvas, (38, 30, width - 38, 202), PINK)
    draw = ImageDraw.Draw(canvas)

    _place_mascot(canvas)
    draw = ImageDraw.Draw(canvas)
    draw.text((202, 53), "DELIGHTFUL ASSHOLES", font=font(18, True), fill=PINK)
    draw.text((202, 86), "TRAINING MONTH", font=font(47, True), fill=TEXT)
    started = state.training_started_at or now
    draw.text((204, 140), f"SINCE {started:%d %b %Y}".upper(), font=font(16, True), fill=GOLD)
    draw.line((45, 188, width - 45, 188), fill=TEAL, width=3)
    draw.line((45, 193, 535, 193), fill=PINK, width=3)

    _card(canvas, (38, 224, width - 38, 458), TEAL)
    draw = ImageDraw.Draw(canvas)
    draw.text((width // 2, 267), "ENERGY USED IN THE GYM", font=font(20, True), fill=MUTED, anchor="mm")
    total = f"{state.training_energy_used:,} E"
    total_face = fitted_font(draw, total, 82, 50, width - 140)
    gradient_text(canvas, (width // 2, 358), total, total_face, (34, 211, 197), (244, 114, 170), anchor="mm")
    draw = ImageDraw.Draw(canvas)
    draw.text((width // 2, 426), "SINCE THE TRAINING-MONTH SNAPSHOT", font=font(15, True), fill=ICE, anchor="mm")

    draw.text((48, 495), "TOP TRAINERS", font=font(25, True), fill=GOLD)
    draw.line((285, 512, width - 48, 512), fill=TEAL, width=4)

    medal_colors = (GOLD, "#d8e2ee", "#d79066")
    y = 530
    trainers = state.training_top_trainers[:3]
    if not trainers:
        _card(canvas, (38, y, width - 38, y + 108), PINK)
        draw = ImageDraw.Draw(canvas)
        draw.text((width // 2, y + 54), "Waiting for the first live contributor snapshot…", font=font(21), fill=MUTED, anchor="mm")
        y += 120
    else:
        for rank, trainer in enumerate(trainers, start=1):
            accent = (TEAL, PINK, GOLD)[rank - 1]
            _card(canvas, (38, y, width - 38, y + 108), accent)
            draw = ImageDraw.Draw(canvas)
            draw.ellipse((66, y + 23, 124, y + 81), fill="#08111c", outline=medal_colors[rank - 1], width=4)
            draw.text((95, y + 52), str(rank), font=font(25, True), fill=medal_colors[rank - 1], anchor="mm")
            name_face = fitted_font(draw, str(trainer.get("name", "Unknown")), 28, 19, 410)
            draw.text((150, y + 19), str(trainer.get("name", "Unknown")), font=name_face, fill=TEXT)
            draw.text((150, y + 62), f"{int(trainer.get('energy', 0)):,} E", font=font(22, True), fill=accent)
            top_stat = trainer.get("top_stat")
            if top_stat:
                stat_text = f"TOP STAT · {str(top_stat).upper()} · {int(trainer.get('top_stat_energy', 0)):,} E"
            else:
                stat_text = "STAT SPLIT INITIALIZING"
            stat_face = fitted_font(draw, stat_text, 16, 12, 275)
            draw.text((width - 62, y + 56), stat_text, font=stat_face, fill=MUTED, anchor="rm")
            y += 120

    if state.events:
        y = max(y + 6, 902)
        draw.text((48, y), "UPCOMING", font=font(20, True), fill=GOLD)
        draw.line((215, y + 14, width - 48, y + 14), fill=PINK, width=3)
        y += 35
        event = state.events[0]
        color = TEAL if event.source == "torn" else PINK
        _card(canvas, (38, y, width - 38, y + 88), color)
        draw = ImageDraw.Draw(canvas)
        title_face = fitted_font(draw, event.title, 20, 14, 500)
        draw.text((65, y + 20), event.title, font=title_face, fill=TEXT)
        draw.text((65, y + 55), "TORN" if event.source == "torn" else "FACTION", font=font(12, True), fill=MUTED)
        draw.text((width - 62, y + 45), event_stamp(event), font=font(15, True), fill=color, anchor="rm")

    draw.rounded_rectangle((30, height - 52, 280, height - 20), 14, fill="#34243a", outline=PINK, width=1)
    draw.text((45, height - 43), "AUTOMATED TRAINING UPDATE", font=font(12, True), fill=PINK)
    draw.text((width - 48, height - 35), f"Updated {now:%d %b %Y · %H:%M TCT}", font=font(14), fill=MUTED, anchor="rm")

    beveled_frame(canvas)
    destination.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(destination, format="PNG", optimize=True)

