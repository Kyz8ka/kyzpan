#!/usr/bin/env python3

import sys
import os
import math
import random
import shutil
import colorsys
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional, List, Tuple, Dict, Any

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageChops

from PyQt6.QtCore import (
    Qt, QTimer, QPointF, QPoint, QSize, QRectF,
    QPropertyAnimation, QVariantAnimation, QEasingCurve, pyqtProperty,
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QLinearGradient, QRadialGradient,
    QFont, QFontDatabase, QFontMetrics, QPixmap, QPainterPath, QImage,
    QIcon, QImageReader, QPalette, QKeySequence, QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QFrame,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QScrollArea,
    QLineEdit, QFileDialog, QMessageBox, QColorDialog,
    QSizePolicy, QButtonGroup,
    QDialog, QSlider, QSpinBox, QToolButton, QCheckBox, QStackedLayout, QMenu,
)

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(APP_DIR, "assets")
ICONS_DIR = os.path.join(ASSETS_DIR, "icons")
USER_DIR = os.path.join(APP_DIR, "user_assets")
HOME_USER_DIR = os.path.join(os.path.expanduser("~"), "kyzpan_assets")

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")
IMAGE_FILTER = "Изображения (*.png *.jpg *.jpeg *.webp *.gif *.bmp);;Все файлы (*)"

ICON_DISPLAY_NAMES = {
    "telegram": "Telegram",
    "monero": "Monero XMR",
    "tor_browser": "Tor Browser",
    "mullvad": "Mullvad VPN",
    "4chan": "4chan",
    "linux": "Linux",
    "signal": "Signal",
    "bitcoin": "Bitcoin",
    "archlinux": "Arch Linux",
    "element": "Element",
    "protonmail": "Proton Mail",
    "youtube": "YouTube",
    "i2p": "I2P",
    "simplex": "Web RAT",
    "tails": "Tails",
}

DARK_TRIAD_ORDER = ("tor_browser", "i2p")

PURPLE = QColor(159, 119, 255)
PINK = QColor(255, 115, 190)
BLUE = QColor(104, 190, 255)
CORAL = QColor(255, 96, 122)

ARROW_COLOR = (255, 45, 65, 255)
ARROW_OUTLINE_COLOR = (0, 0, 0, 255)
ARROW_OUTLINE_SIZE = 9

DEFAULT_TEXT_STYLE = {
    "font_size": 96,
    "stroke": 6,
    "fill": (255, 255, 255, 255),
    "stroke_color": (230, 0, 0, 255),
    "rotation": 0,
    "rainbow": False,
}

DEFAULT_SHAPE_STYLE = {
    "fill": (159, 119, 255, 255),
    "outline": (20, 20, 28, 255),
    "outline_width": 10,
}

DEFAULT_IMAGE_STYLE = {
    "round_pct": 0,
}

DEFAULT_LASER_STYLE = {
    "size": 420,
    "angle": 0,
    "opacity": 100,
}

DEFAULT_LIGHTNING_STYLE = {
    "size": 480,
    "opacity": 100,
}

DEFAULT_FIRE_STYLE = {
    "size": 480,
    "opacity": 100,
}

CONTEXT_MENU_QSS = """
QMenu {
    background-color: #1b1738;
    color: #ffffff;
    border: 1px solid rgba(255,255,255,70);
    border-radius: 10px;
    padding: 6px;
}
QMenu::item {
    padding: 7px 22px 7px 12px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
}
QMenu::item:selected { background: rgba(159,119,255,150); }
QMenu::item:disabled { color: rgba(255,255,255,90); }
QMenu::separator { height: 1px; background: rgba(255,255,255,40); margin: 5px 8px; }
"""

TEXT_PRESETS = [
    ("Белый + красный", (255, 255, 255, 255), (230, 0, 0, 255)),
    ("Белый + чёрный", (255, 255, 255, 255), (0, 0, 0, 255)),
    ("Красный + белый", (235, 35, 45, 255), (255, 255, 255, 255)),
]

FONT_CANDIDATES = [
    "/usr/share/fonts/noto/NotoSans-Black.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/gsfonts/NimbusSans-Bold.otf",
    "C:/Windows/Fonts/impact.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
]

_font_cache: Dict[int, Any] = {}
_bold_font_path: Optional[str] = None
_ui_font_family: Optional[str] = None

def get_bold_font_path() -> Optional[str]:
    global _bold_font_path
    if _bold_font_path is None:
        for p in FONT_CANDIDATES:
            if os.path.exists(p):
                _bold_font_path = p
                break
        if _bold_font_path is None:
            _bold_font_path = ""
    return _bold_font_path or None

def get_pil_font(size: int):
    size = max(8, int(size))
    font = _font_cache.get(size)
    if font is not None:
        return font
    path = get_bold_font_path()
    try:
        if path:
            font = ImageFont.truetype(path, size)
        else:
            font = ImageFont.load_default(size=size)
    except Exception:
        font = ImageFont.load_default()
    _font_cache[size] = font
    return font

def get_ui_font_family() -> str:
    global _ui_font_family
    if _ui_font_family is None:
        fams = set(QFontDatabase.families())
        for cand in ("Segoe UI", "Noto Sans", "Inter", "DejaVu Sans", "Liberation Sans", "Arial"):
            if cand in fams:
                _ui_font_family = cand
                break
        else:
            _ui_font_family = QApplication.font().family() if QApplication.instance() else "Sans Serif"
    return _ui_font_family

def rgba_css(color) -> str:
    r, g, b = int(color[0]), int(color[1]), int(color[2])
    a = int(color[3]) if len(color) > 3 else 255
    return f"rgba({r},{g},{b},{a})"

def qcolor_from_tuple(color) -> QColor:
    return QColor(int(color[0]), int(color[1]), int(color[2]), int(color[3]) if len(color) > 3 else 255)

GLOBAL_QSS = """
QWidget { color: #ffffff; font-size: 13px; }
QLabel { background: transparent; }
QToolTip { background: #241f46; color: white; border: 1px solid rgba(255,255,255,70); padding: 5px 8px; border-radius: 6px; }

QStackedWidget#stack { background: transparent; }
QWidget#scrollInner { background: transparent; }
QDialog { background-color: #17142e; }

QFrame#card {
    background: rgba(255,255,255,14);
    border: 1px solid rgba(255,255,255,38);
    border-radius: 16px;
}

QLineEdit {
    background: rgba(255,255,255,22);
    border: 1px solid rgba(255,255,255,55);
    border-radius: 11px;
    padding: 10px 13px;
    color: white;
    font-size: 15px;
    selection-background-color: #9f77ff;
}
QLineEdit:focus { border: 1px solid #ff73be; background: rgba(255,255,255,30); }

QSpinBox {
    background: rgba(255,255,255,22);
    border: 1px solid rgba(255,255,255,55);
    border-radius: 11px;
    padding: 8px 10px;
    color: white;
    font-size: 15px;
    font-weight: 700;
    selection-background-color: #9f77ff;
}
QSpinBox:focus { border: 1px solid #ff73be; }
QSpinBox::up-button, QSpinBox::down-button {
    width: 22px;
    background: rgba(255,255,255,18);
    border: none;
    border-radius: 5px;
    margin: 2px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover { background: rgba(159,119,255,140); }

QCheckBox { color: #e8e3ff; font-size: 12px; font-weight: 600; spacing: 8px; }
QCheckBox::indicator {
    width: 18px; height: 18px; border-radius: 5px;
    border: 1px solid rgba(255,255,255,90);
    background: rgba(255,255,255,22);
}
QCheckBox::indicator:checked {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #9f77ff, stop:1 #ff73be);
    border: 1px solid #ff73be;
}

QSlider { min-height: 26px; }
QSlider::groove:horizontal {
    height: 8px;
    background: rgba(255,255,255,34);
    border-radius: 4px;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #9f77ff, stop:1 #ff73be);
    border-radius: 4px;
}
QSlider::handle:horizontal {
    background: white;
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 10px;
    border: 2px solid #9f77ff;
}
QSlider::handle:horizontal:hover { border: 2px solid #ff73be; }

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical {
    background: rgba(255,255,255,10);
    width: 8px;
    border-radius: 4px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: rgba(255,255,255,85);
    border-radius: 4px;
    min-height: 26px;
}
QScrollBar::handle:vertical:hover { background: rgba(255,255,255,140); }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { height: 0; }

QPushButton#tabBtn {
    background: rgba(255,255,255,14);
    color: #e8e3ff;
    border: 1px solid rgba(255,255,255,38);
    border-radius: 12px;
    padding: 8px 4px;
    font-weight: 800;
    font-size: 13px;
}
QPushButton#tabBtn:hover { background: rgba(255,255,255,28); }
QPushButton#tabBtn:checked {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #9f77ff, stop:1 #ff73be);
    color: white;
    border: 1px solid rgba(255,255,255,130);
}

QPushButton#actionBtn {
    background: rgba(255,255,255,16);
    border: 1px solid rgba(255,255,255,38);
    border-radius: 11px;
    color: #f2eeff;
    font-weight: 700;
    font-size: 12px;
    padding: 7px 4px;
}
QPushButton#actionBtn:hover { background: rgba(159,119,255,90); border-color: rgba(255,255,255,90); }
QPushButton#actionBtn:pressed { background: rgba(159,119,255,150); }
QPushButton#actionBtn:disabled { color: rgba(255,255,255,85); background: rgba(255,255,255,6); }

QPushButton#smallBtn {
    background: rgba(255,255,255,18);
    border: 1px solid rgba(255,255,255,42);
    border-radius: 9px;
    padding: 5px 11px;
    color: white;
    font-weight: 700;
    font-size: 11px;
}
QPushButton#smallBtn:hover { background: rgba(159,119,255,100); border-color: rgba(255,255,255,100); }

QPushButton#toggleBtn {
    background: rgba(255,255,255,16);
    border: 1px solid rgba(255,255,255,42);
    border-radius: 11px;
    padding: 7px 4px;
    color: #ece8ff;
    font-weight: 700;
    font-size: 12px;
}
QPushButton#toggleBtn:hover { background: rgba(255,255,255,30); }
QPushButton#toggleBtn:checked {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #9f77ff, stop:1 #ff73be);
    color: white;
    border: 1px solid rgba(255,255,255,130);
}

QPushButton#dialogBtn {
    background: rgba(255,255,255,22);
    color: white;
    border: 1px solid rgba(255,255,255,50);
    border-radius: 11px;
    padding: 11px 18px;
    font-weight: 700;
    font-size: 13px;
}
QPushButton#dialogBtn:hover { background: rgba(255,255,255,42); }
QPushButton#dialogPrimary {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #9f77ff, stop:1 #ff73be);
    color: white;
    border: 1px solid rgba(255,255,255,120);
    border-radius: 11px;
    padding: 11px 22px;
    font-weight: 800;
    font-size: 13px;
}
QPushButton#dialogPrimary:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #b192ff, stop:1 #ff8ecb);
}

QToolButton#assetCard {
    background: rgba(255,255,255,14);
    border: 1px solid rgba(255,255,255,36);
    border-radius: 14px;
    color: #f2eeff;
    font-weight: 700;
    font-size: 11px;
    padding: 6px;
}
QToolButton#assetCard:hover {
    background: rgba(159,119,255,75);
    border: 1px solid rgba(255,255,255,120);
}

QMessageBox { background-color: #17142e; }
QMessageBox QLabel { color: white; font-size: 13px; }
QMessageBox QPushButton {
    background: rgba(255,255,255,25);
    color: white;
    border: 1px solid rgba(255,255,255,45);
    border-radius: 10px;
    padding: 8px 18px;
    font-weight: 700;
    min-width: 84px;
}
QMessageBox QPushButton:hover { background: #9f77ff; }
"""

@dataclass
class Layer:
    name: str
    image: Image.Image
    offset_x: int = 0
    offset_y: int = 0
    visible: bool = True
    kind: str = "image"
    meta: Dict[str, Any] = field(default_factory=dict)

    def clone(self) -> "Layer":
        return Layer(
            self.name, self.image.copy(), int(self.offset_x), int(self.offset_y),
            self.visible, self.kind, dict(self.meta),
        )

def load_thumbnail_pixmap(path: str, max_w: int, max_h: int) -> QPixmap:
    try:
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        sz = reader.size()
        if sz.isValid() and sz.width() > 0 and sz.height() > 0:
            factor = min(max_w / sz.width(), max_h / sz.height())
            tw = max(1, int(round(sz.width() * factor)))
            th = max(1, int(round(sz.height() * factor)))
            reader.setScaledSize(QSize(tw, th))
            img = reader.read()
            if not img.isNull():
                return QPixmap.fromImage(img)
        pm = QPixmap(path)
        if pm.isNull():
            return QPixmap()
        return pm.scaled(max_w, max_h, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    except Exception:
        return QPixmap()

def pil_to_qpixmap(im: Image.Image) -> QPixmap:
    im = im.convert("RGBA")
    data = im.tobytes("raw", "RGBA")
    qimg = QImage(data, im.width, im.height, im.width * 4,
                  QImage.Format.Format_RGBA8888).copy()
    return QPixmap.fromImage(qimg)

def load_pil_image(path: str) -> Image.Image:
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    return im

def scale_to_fit(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    if im.width <= max_w and im.height <= max_h:
        return im
    factor = min(max_w / im.width, max_h / im.height)
    nw = max(1, int(round(im.width * factor)))
    nh = max(1, int(round(im.height * factor)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)

def composite_layers(layers: List[Layer], width: int, height: int,
                     background: Optional[Tuple[int, int, int, int]] = (255, 255, 255, 255)) -> Image.Image:
    fill = background if background is not None else (0, 0, 0, 0)
    base = Image.new("RGBA", (int(width), int(height)), fill)
    for layer in layers:
        if not layer.visible or layer.image is None:
            continue
        im = layer.image
        x = int(round(layer.offset_x))
        y = int(round(layer.offset_y))
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(base.width, x + im.width)
        y1 = min(base.height, y + im.height)
        if x1 <= x0 or y1 <= y0:
            continue
        crop = im.crop((x0 - x, y0 - y, x1 - x, y1 - y))
        base.alpha_composite(crop, (x0, y0))
    return base

def _clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.deleteLater()
        else:
            child = item.layout()
            if child is not None:
                _clear_layout(child)
                child.deleteLater()

def clean_asset_name(filename: str) -> str:
    stem = os.path.splitext(os.path.basename(filename))[0]
    low = stem.lower()
    for prefix in ("meme_", "tg_"):
        if low.startswith(prefix):
            stem = stem[len(prefix):]
            break
    name = " ".join(stem.replace("_", " ").replace("-", " ").split())
    if not name:
        return "Картинка"
    return name[0].upper() + name[1:]

def display_asset_name(path: str) -> str:
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    if os.path.abspath(os.path.dirname(path)) == os.path.abspath(ICONS_DIR):
        if stem in ICON_DISPLAY_NAMES:
            return ICON_DISPLAY_NAMES[stem]
    return clean_asset_name(path)

@lru_cache(maxsize=32)
def _rainbow_gradient(width: int, height: int) -> Image.Image:
    width = max(1, int(width))
    height = max(1, int(height))
    strip = Image.new("RGB", (width, 1))
    px = strip.load()
    for x in range(width):
        hue = (x / max(1, width - 1)) * 0.88 if width > 1 else 0.0
        r, g, b = colorsys.hsv_to_rgb(hue, 0.95, 1.0)
        px[x, 0] = (int(r * 255), int(g * 255), int(b * 255))
    strip = strip.resize((width, height), Image.Resampling.NEAREST)
    return strip.convert("RGBA")

def render_text_image(text: str, font_size: int = 96, fill=(255, 255, 255, 255),
                      stroke_color=(230, 0, 0, 255), stroke_width: int = 6,
                      rainbow: bool = False) -> Image.Image:
    text = text.strip("\n")
    if not text.strip():
        text = "Текст"
    font_size = max(8, int(font_size))
    stroke_width = max(0, int(stroke_width))
    font = get_pil_font(font_size)
    spacing = max(2, int(font_size * 0.12))

    dummy = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dummy)
    try:
        bbox = dd.multiline_textbbox((0, 0), text, font=font, stroke_width=stroke_width,
                                     spacing=spacing, align="center")
    except Exception:
        bbox = dd.multiline_textbbox((0, 0), text, font=font, spacing=spacing, align="center")

    pad = max(10, stroke_width + 6)
    w = max(1, int(bbox[2] - bbox[0]) + pad * 2)
    h = max(1, int(bbox[3] - bbox[1]) + pad * 2)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = pad - bbox[0]
    y = pad - bbox[1]

    if not rainbow:
        if stroke_width > 0:
            d.multiline_text((x, y), text, font=font, fill=fill,
                             stroke_width=stroke_width, stroke_fill=stroke_color,
                             spacing=spacing, align="center")
        else:
            d.multiline_text((x, y), text, font=font, fill=fill,
                             spacing=spacing, align="center")
        return img

    if stroke_width > 0:
        d.multiline_text((x, y), text, font=font, fill=(0, 0, 0, 0),
                         stroke_width=stroke_width, stroke_fill=stroke_color,
                         spacing=spacing, align="center")
    mask_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    md = ImageDraw.Draw(mask_img)
    md.multiline_text((x, y), text, font=font, fill=(255, 255, 255, 255),
                      spacing=spacing, align="center")
    grad = _rainbow_gradient(w, h).copy()
    grad.putalpha(mask_img.getchannel("A"))
    img.alpha_composite(grad)
    return img

def _regular_polygon_points(cx: float, cy: float, rx: float, ry: float,
                            sides: int = 6, rotation_deg: float = 0.0):
    pts = []
    for i in range(sides):
        ang = math.radians(rotation_deg + i * 360.0 / sides)
        pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
    return pts

def shape_display_name(shape: str) -> str:
    return {
        "circle": "Круг",
        "rectangle": "Прямоугольник",
        "hexagon": "Шестиугольник",
    }.get(shape, "Фигура")

def render_shape_image(shape: str = "circle", width: int = 520, height: int = 520,
                       fill=(159, 119, 255, 255), outline=(20, 20, 28, 255),
                       outline_width: int = 10) -> Image.Image:
    width = max(16, int(width))
    height = max(16, int(height))
    scale = 2
    W, H = width * scale, height * scale
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ow = max(0, int(round(float(outline_width) * scale)))
    margin = max(1, scale)
    box = (margin, margin, W - margin - 1, H - margin - 1)
    inner = (margin + ow, margin + ow, W - margin - 1 - ow, H - margin - 1 - ow)
    has_outline = ow > 0 and inner[2] > inner[0] and inner[3] > inner[1]
    base_color = outline if has_outline else fill
    if shape == "circle":
        d.ellipse(box, fill=base_color)
        if has_outline:
            d.ellipse(inner, fill=fill)
    elif shape == "hexagon":
        cx = (box[0] + box[2]) / 2.0
        cy = (box[1] + box[3]) / 2.0
        rx = (box[2] - box[0]) / 2.0
        ry = (box[3] - box[1]) / 2.0
        if has_outline:
            outer_pts = _regular_polygon_points(cx, cy, rx, ry)
            d.polygon(outer_pts, fill=outline)
            cos30 = math.cos(math.radians(30))
            apothem_x = rx * cos30
            apothem_y = ry * cos30
            if apothem_x > ow and apothem_y > ow:
                irx = rx - ow / cos30
                iry = ry - ow / cos30
                inner_pts = _regular_polygon_points(cx, cy, irx, iry)
                d.polygon(inner_pts, fill=fill)
        else:
            outer_pts = _regular_polygon_points(cx, cy, rx, ry)
            d.polygon(outer_pts, fill=fill)
    else:
        radius = max(2, int(min(W, H) * 0.06))
        d.rounded_rectangle(box, radius=radius, fill=base_color)
        if has_outline:
            d.rounded_rectangle(inner, radius=max(1, radius - ow), fill=fill)
    return img.resize((width, height), Image.Resampling.LANCZOS)

def _expand_triangle(tip, b1, b2, margin: float):
    cx = (tip[0] + b1[0] + b2[0]) / 3.0
    cy = (tip[1] + b1[1] + b2[1]) / 3.0
    side_a = math.hypot(b1[0] - b2[0], b1[1] - b2[1])
    side_b = math.hypot(tip[0] - b1[0], tip[1] - b1[1])
    side_c = math.hypot(tip[0] - b2[0], tip[1] - b2[1])
    area = abs((tip[0] - b1[0]) * (b2[1] - b1[1]) - (b2[0] - b1[0]) * (tip[1] - b1[1])) / 2.0
    semi = max(1e-6, (side_a + side_b + side_c) / 2.0)
    inradius = max(1.0, area / semi)
    k = 1.0 + (margin * 1.25) / inradius
    return (
        (cx + (tip[0] - cx) * k, cy + (tip[1] - cy) * k),
        (cx + (b1[0] - cx) * k, cy + (b1[1] - cy) * k),
        (cx + (b2[0] - cx) * k, cy + (b2[1] - cy) * k),
    )

@lru_cache(maxsize=8)
def _arrow_base(style: str = "straight", outline: bool = True) -> Image.Image:
    color = ARROW_COLOR
    out_color = ARROW_OUTLINE_COLOR
    S = 3
    o = 7.0 if outline else 0.0

    if style == "curved":
        W, H = 640, 470
        img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        p0 = (80.0, 390.0)
        p1 = (150.0, 30.0)
        p2 = (480.0, 260.0)

        def bez(t: float):
            u = 1.0 - t
            return (
                u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
            )

        thick = 46.0
        steps = 40
        pts = [(bez(i / steps)[0] * S, bez(i / steps)[1] * S) for i in range(steps + 1)]

        tx = 2.0 * (p2[0] - p1[0])
        ty = 2.0 * (p2[1] - p1[1])
        ln = math.hypot(tx, ty) or 1.0
        dx, dy = tx / ln, ty / ln
        nx, ny = -dy, dx
        head_len = 132.0
        head_half = 84.0
        tip = (p2[0] + dx * head_len, p2[1] + dy * head_len)
        b1 = (p2[0] + nx * head_half, p2[1] + ny * head_half)
        b2 = (p2[0] - nx * head_half, p2[1] - ny * head_half)

        if outline:
            d.line(pts, fill=out_color, width=int((thick + 2 * o) * S), joint="curve")
            r = (thick / 2.0 + o) * S
            for (px, py) in (pts[0], pts[-1]):
                d.ellipse((px - r, py - r, px + r, py + r), fill=out_color)
            et, eb1, eb2 = _expand_triangle(tip, b1, b2, o)
            d.polygon([(et[0] * S, et[1] * S), (eb1[0] * S, eb1[1] * S),
                       (eb2[0] * S, eb2[1] * S)], fill=out_color)

        d.line(pts, fill=color, width=int(thick * S), joint="curve")
        r = thick * S / 2.0
        for (px, py) in (pts[0], pts[-1]):
            d.ellipse((px - r, py - r, px + r, py + r), fill=color)
        d.polygon([
            (tip[0] * S, tip[1] * S),
            (b1[0] * S, b1[1] * S),
            (b2[0] * S, b2[1] * S),
        ], fill=color)
    else:
        W, H = 640, 240
        img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cy = H // 2
        x0, x1 = 70, 400
        thick = 52.0
        head_len = 150.0
        head_half = 86.0
        tip = (x1 + head_len, cy)
        b1 = (x1, cy - head_half)
        b2 = (x1, cy + head_half)

        if outline:
            d.line([(x0 * S, cy * S), (x1 * S, cy * S)], fill=out_color,
                   width=int((thick + 2 * o) * S))
            r = (thick / 2.0 + o) * S
            d.ellipse((x0 * S - r, cy * S - r, x0 * S + r, cy * S + r), fill=out_color)
            et, eb1, eb2 = _expand_triangle(tip, b1, b2, o)
            d.polygon([(et[0] * S, et[1] * S), (eb1[0] * S, eb1[1] * S),
                       (eb2[0] * S, eb2[1] * S)], fill=out_color)

        d.line([(x0 * S, cy * S), (x1 * S, cy * S)], fill=color, width=int(thick * S))
        r = thick * S / 2.0
        d.ellipse((x0 * S - r, cy * S - r, x0 * S + r, cy * S + r), fill=color)
        d.polygon([
            (tip[0] * S, tip[1] * S),
            (b1[0] * S, b1[1] * S),
            (b2[0] * S, b2[1] * S),
        ], fill=color)

    img = img.resize((W, H), Image.Resampling.LANCZOS)
    bbox = img.getbbox()
    if bbox:
        pad = 4
        img = img.crop((
            max(0, bbox[0] - pad), max(0, bbox[1] - pad),
            min(W, bbox[2] + pad), min(H, bbox[3] + pad),
        ))
    return img

def _arrow_sheet(style: str = "straight", angle: int = 0, flip: bool = False,
                 outline: bool = True) -> Image.Image:
    img = _arrow_base(style, bool(outline)).copy()
    angle = int(angle) % 360
    if angle:
        img = img.rotate(-angle, expand=True, resample=Image.Resampling.BICUBIC)
        bbox = img.getbbox()
        if bbox:
            pad = 4
            img = img.crop((
                max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(img.width, bbox[2] + pad), min(img.height, bbox[3] + pad),
            ))
    if flip:
        img = ImageOps.mirror(img)
    return img

def render_arrow_image(style: str = "straight", angle: int = 0,
                       flip: bool = False, scale: float = 1.0,
                       outline: bool = True) -> Image.Image:
    img = _arrow_sheet(style, angle, flip, outline=outline)
    scale = float(scale)
    if abs(scale - 1.0) > 0.01:
        nw = max(8, int(round(img.width * scale)))
        nh = max(8, int(round(img.height * scale)))
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
    return img

@lru_cache(maxsize=12)
def _radial_falloff(res: int = 128, power: float = 2.0, inner: float = 0.0) -> Image.Image:
    res = max(16, int(res))
    img = Image.new("L", (res, res), 0)
    px = img.load()
    c = (res - 1) / 2.0
    inner = max(0.0, min(0.9, float(inner)))
    for y in range(res):
        dy = y - c
        for x in range(res):
            d = math.hypot(x - c, dy) / c
            if d >= 1.0:
                v = 0
            else:
                tt = max(0.0, (d - inner) / (1.0 - inner))
                v = int(255.0 * ((1.0 - tt) ** power))
            px[x, y] = max(0, min(255, v))
    return img

def _tint_alpha(mask: Image.Image, color, alpha: int = 255) -> Image.Image:
    r, g, b = int(color[0]), int(color[1]), int(color[2])
    k = max(0, min(255, int(alpha))) / 255.0
    out = Image.new("RGBA", mask.size, (r, g, b, 0))
    out.putalpha(mask.point(lambda v: int(v * k)))
    return out

def _laser_beam_mask(res: int, angle: float, thin: float = 1.0) -> Image.Image:
    res = max(32, int(res))
    img = Image.new("L", (res, res), 0)
    d = ImageDraw.Draw(img)
    cx = cy = res / 2.0
    hl = res * 0.495
    ht = res * 0.030 * thin
    d.polygon([
        (cx - hl, cy), (cx - res * 0.08, cy - ht), (cx + res * 0.08, cy - ht),
        (cx + hl, cy), (cx + res * 0.08, cy + ht), (cx - res * 0.08, cy + ht),
    ], fill=255)
    vl = res * 0.370
    vt = res * 0.022 * thin
    d.polygon([
        (cx, cy - vl), (cx - vt, cy - res * 0.06), (cx - vt, cy + res * 0.06),
        (cx, cy + vl), (cx + vt, cy + res * 0.06), (cx + vt, cy - res * 0.06),
    ], fill=255)
    if thin >= 0.99:
        dl = res * 0.255
        dt = res * 0.009
        for sign in (1.0, -1.0):
            d.polygon([
                (cx - dl, cy - dl * sign), (cx, cy - dt), (cx + dl, cy + dl * sign),
                (cx, cy + dt),
            ], fill=170)
            d.polygon([
                (cx - dl, cy + dl * sign), (cx, cy - dt), (cx + dl, cy - dl * sign),
                (cx, cy + dt),
            ], fill=170)
    if angle:
        img = img.rotate(-angle, resample=Image.Resampling.BICUBIC, center=(cx, cy))
    return img

@lru_cache(maxsize=64)
def _laser_cached(size: int, angle: int, opacity: int, flip: bool) -> Image.Image:
    size = max(48, min(1600, int(size)))
    angle = int(angle) % 360
    opacity = max(5, min(100, int(opacity)))
    S = 2 if size <= 800 else 1
    R = size * S

    out = Image.new("RGBA", (R, R), (0, 0, 0, 0))

    halo = _radial_falloff(96, 2.6, 0.0).resize((R, R), Image.Resampling.LANCZOS)
    out.alpha_composite(_tint_alpha(halo, (255, 18, 26), 190))

    beam = _laser_beam_mask(R, angle, 1.0)
    beam_glow = beam.filter(ImageFilter.GaussianBlur(R * 0.024))
    out.alpha_composite(_tint_alpha(beam_glow, (255, 22, 28), 235))
    beam_mid = beam.filter(ImageFilter.GaussianBlur(max(1.0, R * 0.005)))
    out.alpha_composite(_tint_alpha(beam_mid, (255, 58, 52), 250))

    beam_hot = _laser_beam_mask(R, angle, 0.40).filter(
        ImageFilter.GaussianBlur(max(1.0, R * 0.0035)))
    out.alpha_composite(_tint_alpha(beam_hot, (255, 205, 212), 240))

    core_outer = _radial_falloff(96, 5.2, 0.0).resize((R, R), Image.Resampling.LANCZOS)
    out.alpha_composite(_tint_alpha(core_outer, (255, 108, 135), 240))
    core_mid = _radial_falloff(96, 6.5, 0.0).resize((R, R), Image.Resampling.LANCZOS)
    out.alpha_composite(_tint_alpha(core_mid, (255, 225, 232), 250))
    core_white = _radial_falloff(96, 9.0, 0.0).resize((R, R), Image.Resampling.LANCZOS)
    out.alpha_composite(_tint_alpha(core_white, (255, 255, 255), 255))

    if flip:
        out = ImageOps.mirror(out)
    if S != 1:
        out = out.resize((size, size), Image.Resampling.LANCZOS)
    if opacity < 100:
        a = out.getchannel("A").point(lambda v: int(v * opacity / 100.0))
        out.putalpha(a)
    return out

def render_laser_flare(size: int = 420, angle: int = 0, opacity: int = 100,
                       flip: bool = False) -> Image.Image:
    return _laser_cached(int(size), int(angle) % 360, int(opacity), bool(flip)).copy()

def _jagged_bolt_points(x0, y0, x1, y1, segments=9, jag=0.18, seed=0):
    rnd = random.Random(seed)
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    pts = [(x0, y0)]
    for i in range(1, segments):
        t = i / segments
        base_x = x0 + dx * t
        base_y = y0 + dy * t
        off = rnd.uniform(-jag, jag) * ln
        pts.append((base_x + nx * off, base_y + ny * off))
    pts.append((x1, y1))
    return pts

@lru_cache(maxsize=24)
def _lightning_cached(size: int, opacity: int, flip: bool) -> Image.Image:
    size = max(64, min(1600, int(size)))
    opacity = max(5, min(100, int(opacity)))
    S = 2 if size <= 900 else 1
    R = size * S
    w = int(R * 0.72)
    h = R
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)

    def draw_bolt(seed, x_top, x_bot, sway, width_main):
        pts = _jagged_bolt_points(x_top, h * 0.04, x_bot, h * 0.96, 10, sway, seed)
        for extra, alpha, col in [(width_main*4.2, 55, (120,170,255)), (width_main*2.4, 95, (150,200,255)), (width_main*1.2, 170, (210,235,255))]:
            glow = Image.new("RGBA", (w, h), (0,0,0,0))
            gd = ImageDraw.Draw(glow)
            gd.line(pts, fill=(*col, alpha), width=max(1,int(extra)), joint="curve")
            glow = glow.filter(ImageFilter.GaussianBlur(R*0.018))
            out.alpha_composite(glow)
        core = Image.new("RGBA", (w, h), (0,0,0,0))
        cd = ImageDraw.Draw(core)
        cd.line(pts, fill=(255,255,255,255), width=max(1,int(width_main)), joint="curve")
        core = core.filter(ImageFilter.GaussianBlur(max(0.5, R*0.002)))
        out.alpha_composite(core)
        hot = Image.new("RGBA", (w, h), (0,0,0,0))
        hd = ImageDraw.Draw(hot)
        hd.line(pts, fill=(245,252,255,255), width=max(1,int(width_main*0.45)), joint="curve")
        out.alpha_composite(hot)
        rnd = random.Random(seed + 99)
        for i in range(2, len(pts)-2):
            if rnd.random() < 0.35:
                px, py = pts[i]
                ang = rnd.uniform(-0.9, 0.9)
                length = rnd.uniform(h*0.10, h*0.24)
                ex = px + math.sin(ang) * length * (1 if rnd.random()<0.5 else -1) + rnd.uniform(-20,20)
                ey = py + math.cos(abs(ang)) * length
                bpts = _jagged_bolt_points(px, py, ex, min(h*0.98, ey), 5, 0.14, seed+i*17)
                br = Image.new("RGBA",(w,h),(0,0,0,0))
                bd = ImageDraw.Draw(br)
                bd.line(bpts, fill=(170,215,255,150), width=max(1,int(width_main*0.35)), joint="curve")
                br = br.filter(ImageFilter.GaussianBlur(max(0.8,R*0.004)))
                out.alpha_composite(br)

    draw_bolt(7, w*0.52, w*0.46, 0.11, max(2, R*0.018))
    draw_bolt(23, w*0.58, w*0.38, 0.08, max(1, R*0.008))

    amb = _radial_falloff(96, 2.2, 0.0).resize((w, h), Image.Resampling.LANCZOS)
    out.alpha_composite(_tint_alpha(amb, (90,150,255), 55))

    bbox = out.getbbox()
    if bbox:
        pad = int(R * 0.04)
        out = out.crop((max(0,bbox[0]-pad), max(0,bbox[1]-pad), min(w,bbox[2]+pad), min(h,bbox[3]+pad)))
    if flip:
        out = ImageOps.mirror(out)
    target_h = size
    target_w = max(24, int(round(out.width * target_h / max(1, out.height))))
    out = out.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if opacity < 100:
        a = out.getchannel("A").point(lambda v: int(v * opacity / 100.0))
        out.putalpha(a)
    return out

def render_lightning(size: int = 480, opacity: int = 100, flip: bool = False) -> Image.Image:
    return _lightning_cached(int(size), int(opacity), bool(flip)).copy()

@lru_cache(maxsize=24)
def _fire_cached(size: int, opacity: int, flip: bool) -> Image.Image:
    size = max(64, min(1600, int(size)))
    opacity = max(5, min(100, int(opacity)))
    S = 2 if size <= 900 else 1
    R = size * S
    w = int(R * 0.82)
    h = R
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    def flame(mask_w, mask_h, seed, wobble=0.18):
        img = Image.new("L", (mask_w, mask_h), 0)
        d = ImageDraw.Draw(img)
        rnd = random.Random(seed)
        cx = mask_w / 2
        base_y = mask_h * 0.92
        top_y = mask_h * 0.06
        left = []
        right = []
        steps = 18
        for i in range(steps+1):
            t = i/steps
            y = base_y - (base_y-top_y)*t
            width = (1-t)**0.55 * (mask_w*0.44) * (0.75 + 0.25*math.sin(t*math.pi))
            off = math.sin(t*5.2 + seed*0.3) * wobble * mask_w * (0.15 + 0.45*t) + rnd.uniform(-1,1)*mask_w*0.01
            left.append((cx - width + off, y))
            right.append((cx + width + off, y))
        pts = left + list(reversed(right))
        d.polygon(pts, fill=255)
        img = img.filter(ImageFilter.GaussianBlur(max(1.0, mask_w*0.025)))
        return img

    m_outer = flame(w, h, 11, 0.20)
    out.alpha_composite(_tint_alpha(m_outer, (255, 55, 10), 210))
    m_mid = flame(int(w*0.78), int(h*0.86), 21, 0.16).resize((w,h), Image.Resampling.LANCZOS)
    mid_layer = Image.new("RGBA",(w,h),(0,0,0,0))
    mid_tinted = _tint_alpha(m_mid, (255, 130, 20), 235)
    mid_layer.alpha_composite(mid_tinted, (0, int(h*0.04)))
    out.alpha_composite(mid_layer)
    m_in = flame(int(w*0.52), int(h*0.68), 31, 0.12).resize((w,h), Image.Resampling.LANCZOS)
    in_layer = Image.new("RGBA",(w,h),(0,0,0,0))
    in_layer.alpha_composite(_tint_alpha(m_in,(255,220,70),245), (0, int(h*0.16)))
    out.alpha_composite(in_layer)
    m_core = flame(int(w*0.30), int(h*0.46), 41, 0.08).resize((w,h), Image.Resampling.LANCZOS)
    core_layer = Image.new("RGBA",(w,h),(0,0,0,0))
    core_layer.alpha_composite(_tint_alpha(m_core,(255,255,225),245), (0, int(h*0.34)))
    out.alpha_composite(core_layer)

    glow = _radial_falloff(96, 1.8, 0.0).resize((w, int(h*0.45)), Image.Resampling.LANCZOS)
    gl = Image.new("RGBA",(w,h),(0,0,0,0))
    gl.alpha_composite(_tint_alpha(glow,(255,120,20),120), (0, int(h*0.58)))
    out = Image.alpha_composite(gl, out)

    bbox = out.getbbox()
    if bbox:
        pad = int(R * 0.03)
        out = out.crop((max(0,bbox[0]-pad), max(0,bbox[1]-pad), min(w,bbox[2]+pad), min(h,bbox[3]+pad)))
    if flip:
        out = ImageOps.mirror(out)
    target_h = size
    target_w = max(24, int(round(out.width * target_h / max(1, out.height))))
    out = out.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if opacity < 100:
        a = out.getchannel("A").point(lambda v: int(v * opacity / 100.0))
        out.putalpha(a)
    return out

def render_fire(size: int = 480, opacity: int = 100, flip: bool = False) -> Image.Image:
    return _fire_cached(int(size), int(opacity), bool(flip)).copy()

def render_effect_image(kind: str, size: int = 480, opacity: int = 100, flip: bool = False) -> Image.Image:
    if kind == "lightning":
        return render_lightning(size, opacity, flip)
    if kind == "fire":
        return render_fire(size, opacity, flip)
    return render_laser_flare(size, 0, opacity, flip)

def app_icon_path() -> Optional[str]:
    for name in ("icon.png", "kyzpan.png", "kyzpan_icon.png",
                 "icon.ico", "kyzpan.ico", "boykisser.png"):
        p = os.path.join(APP_DIR, name)
        if os.path.exists(p):
            return p
    return None

def background_photo_path() -> Optional[str]:
    for p in (
        os.path.join(APP_DIR, "boykisser.png"),
        os.path.join(USER_DIR, "boykisser.png"),
    ):
        if os.path.exists(p):
            return p
    return None

class WinterBackground(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.photo = QPixmap()
        path = background_photo_path()
        if path:
            self.photo = QPixmap(path)
        self.static_cache = QPixmap()

    def _rebuild_cache(self):
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            return
        cache = QPixmap(w, h)
        cache.fill(QColor("#17122e"))
        p = QPainter(cache)
        if not self.photo.isNull():
            scaled = self.photo.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                       Qt.TransformationMode.SmoothTransformation)
            x = max(0, (scaled.width() - w) // 2)
            y = max(0, (scaled.height() - h) // 2)
            p.drawPixmap(-x, -y, scaled)
        else:
            g = QLinearGradient(0, 0, w, h)
            g.setColorAt(0, QColor("#17122e"))
            g.setColorAt(0.5, QColor("#1c1838"))
            g.setColorAt(1, QColor("#241432"))
            p.fillRect(0, 0, w, h, g)

        p.fillRect(0, 0, w, h, QColor(7, 9, 28, 128))

        r = w * 0.72
        cx = w * 0.5
        cy = h * 0.28
        glow = QRadialGradient(QPointF(cx, cy), r)
        glow.setColorAt(0, QColor(125, 82, 230, 62))
        glow.setColorAt(0.45, QColor(85, 75, 180, 24))
        glow.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(cx - r, cy - r, 2 * r, 2 * r), glow)

        r2 = w * 0.42
        cx2 = w * 0.82
        cy2 = h * 0.62
        glow2 = QRadialGradient(QPointF(cx2, cy2), r2)
        glow2.setColorAt(0, QColor(255, 90, 185, 34))
        glow2.setColorAt(0.5, QColor(255, 90, 185, 12))
        glow2.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(cx2 - r2, cy2 - r2, 2 * r2, 2 * r2), glow2)

        vg = QRadialGradient(QPointF(w / 2.0, h / 2.0), max(w, h) * 0.75)
        vg.setColorAt(0, QColor(0, 0, 0, 0))
        vg.setColorAt(1, QColor(3, 4, 15, 105))
        p.fillRect(0, 0, w, h, vg)
        p.end()
        self.static_cache = cache

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rebuild_cache()

    def showEvent(self, event):
        super().showEvent(event)
        if self.static_cache.isNull() or self.static_cache.size() != self.size():
            self._rebuild_cache()

    def paintEvent(self, event):
        if self.static_cache.isNull() or self.static_cache.size() != self.size():
            self._rebuild_cache()
        p = QPainter(self)
        if not self.static_cache.isNull():
            p.drawPixmap(0, 0, self.static_cache)
        else:
            p.fillRect(self.rect(), QColor("#17122e"))
        p.end()

class GlassPanel(QWidget):
    def __init__(self, parent=None, radius: float = 24.0, variant: str = "default"):
        super().__init__(parent)
        self.radius = float(radius)
        self.variant = variant
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)

        if self.variant == "header":
            g = QLinearGradient(rect.topLeft(), rect.bottomRight())
            g.setColorAt(0.0, QColor(124, 92, 255, 96))
            g.setColorAt(0.35, QColor(170, 108, 255, 66))
            g.setColorAt(0.7, QColor(255, 112, 190, 76))
            g.setColorAt(1.0, QColor(86, 160, 255, 92))
            p.fillPath(path, g)

            p.save()
            p.setClipPath(path)
            glow1 = QRadialGradient(QPointF(rect.left() + rect.width() * 0.16, rect.top()), 320)
            glow1.setColorAt(0.0, QColor(159, 119, 255, 120))
            glow1.setColorAt(1.0, QColor(159, 119, 255, 0))
            p.fillRect(rect, glow1)
            glow2 = QRadialGradient(QPointF(rect.left() + rect.width() * 0.84, rect.bottom()), 340)
            glow2.setColorAt(0.0, QColor(255, 115, 190, 105))
            glow2.setColorAt(1.0, QColor(255, 115, 190, 0))
            p.fillRect(rect, glow2)
            p.restore()
        else:
            g = QLinearGradient(rect.topLeft(), rect.bottomRight())
            g.setColorAt(0, QColor(255, 255, 255, 46))
            g.setColorAt(0.45, QColor(155, 165, 255, 20))
            g.setColorAt(1, QColor(255, 125, 205, 30))
            p.fillPath(path, g)

        hl = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.top() + 70)
        hl.setColorAt(0, QColor(255, 255, 255, 38 if self.variant == "header" else 26))
        hl.setColorAt(0.5, QColor(255, 255, 255, 10 if self.variant == "header" else 8))
        hl.setColorAt(1, QColor(255, 255, 255, 32 if self.variant == "header" else 24))
        p.fillPath(path, hl)

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 130 if self.variant == "header" else 95), 1.3))
        p.drawPath(path)
        p.setPen(QPen(QColor(255, 255, 255, 85 if self.variant == "header" else 60), 1.0))
        p.drawLine(QPointF(rect.left() + 28, rect.top() + 1),
                   QPointF(rect.right() - 28, rect.top() + 1))
        p.end()

class AppIconBadge(QWidget):

    def __init__(self, icon_path: Optional[str], size: int = 46, parent=None):
        super().__init__(parent)
        self.icon_path = icon_path
        self.badge_size = int(size)
        self.setFixedSize(int(size) + 8, int(size) + 8)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(4, 4, self.badge_size, self.badge_size)
        path = QPainterPath()
        path.addRoundedRect(rect, 14, 14)

        p.fillPath(path, QColor(20, 16, 42, 165))
        pm = QPixmap(self.icon_path) if self.icon_path else QPixmap()
        if not pm.isNull():
            p.save()
            p.setClipPath(path)
            iw, ih = pm.width(), pm.height()
            side = max(1, min(iw, ih))
            sx = (iw - side) / 2.0
            sy = (ih - side) / 2.0
            p.drawPixmap(rect, pm, QRectF(sx, sy, side, side))
            p.restore()
        else:
            p.fillPath(path, QColor(159, 119, 255, 210))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 180), 1.6))
        p.drawPath(path)
        p.end()

class UiLayer(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.shadow_cache = QPixmap()
        self._shadow_timer = QTimer(self)
        self._shadow_timer.setSingleShot(True)
        self._shadow_timer.setInterval(60)
        self._shadow_timer.timeout.connect(self.rebuild_shadows)

    def schedule_shadow_rebuild(self):
        self._shadow_timer.start()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.schedule_shadow_rebuild()

    def rebuild_shadows(self):
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            self.shadow_cache = QPixmap()
            return
        panels = [p for p in self.findChildren(GlassPanel) if p.parentWidget() is self]
        if not panels:
            self.shadow_cache = QPixmap()
            return

        dpr = max(1.0, float(self.devicePixelRatioF()))
        sw = max(1, int(round(w * dpr)))
        sh = max(1, int(round(h * dpr)))
        mask = Image.new("L", (sw, sh), 0)
        md = ImageDraw.Draw(mask)
        for panel in panels:
            g = panel.geometry()
            r = g.adjusted(4, 4, -4, -4)
            if r.width() <= 0 or r.height() <= 0:
                continue
            box = [r.x() * dpr, r.y() * dpr,
                   (r.x() + r.width()) * dpr, (r.y() + r.height()) * dpr]
            md.rounded_rectangle(box, radius=max(1.0, panel.radius * dpr), fill=255)

        blurred = mask.filter(ImageFilter.GaussianBlur(radius=max(1.0, 15.0 * dpr)))
        shifted = Image.new("L", (sw, sh), 0)
        shifted.paste(blurred, (0, int(round(8 * dpr))))
        shadow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        shadow.putalpha(shifted.point(lambda v: int(v * 0.48)))

        data = shadow.tobytes("raw", "RGBA")
        qimg = QImage(data, sw, sh, sw * 4, QImage.Format.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg)
        pix.setDevicePixelRatio(dpr)
        self.shadow_cache = pix
        self.update()

    def paintEvent(self, event):
        if self.shadow_cache.isNull():
            return
        p = QPainter(self)
        p.drawPixmap(0, 0, self.shadow_cache)
        p.end()

class GlassButton(QPushButton):
    def __init__(self, text: str, accent: QColor = PURPLE, parent=None,
                 height: int = 46, font_size: int = 11):
        super().__init__(text, parent)
        self.accent = QColor(accent)
        self.font_size = int(font_size)
        self._hover = 0.0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(int(height))
        self.setFont(QFont(get_ui_font_family(), self.font_size, QFont.Weight.Bold))
        fm = QFontMetrics(self.font())
        self.setMinimumWidth(fm.horizontalAdvance(text) + 46)
        self.setStyleSheet("background: transparent; border: none;")
        self.animation = QPropertyAnimation(self, b"hover")
        self.animation.setDuration(220)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    @pyqtProperty(float)
    def hover(self):
        return self._hover

    @hover.setter
    def hover(self, value):
        self._hover = value
        self.update()

    def enterEvent(self, event):
        if self.isEnabled():
            self.animation.stop()
            self.animation.setStartValue(self._hover)
            self.animation.setEndValue(1.0)
            self.animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.animation.stop()
        self.animation.setStartValue(self._hover)
        self.animation.setEndValue(0.0)
        self.animation.start()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        radius = min(16.0, rect.height() / 2.0)
        h = float(self._hover) if self.isEnabled() else 0.0
        enabled = self.isEnabled()
        alpha_mul = 1.0 if enabled else 0.42

        glow = QColor(self.accent)
        glow.setAlpha(int((18 + h * 55) * alpha_mul))
        p.setPen(QPen(glow, 5 + h * 3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, radius, radius)

        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0, QColor(
            self.accent.red(), self.accent.green(), self.accent.blue(),
            int((108 + h * 58) * alpha_mul),
        ))
        grad.setColorAt(1, QColor(255, 255, 255, int((24 + h * 34) * alpha_mul)))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawRoundedRect(rect, radius, radius)

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, int((105 + h * 90) * alpha_mul)), 1.2))
        p.drawRoundedRect(rect, radius, radius)

        p.setPen(QColor(255, 255, 255, int(255 * alpha_mul)))
        p.setFont(QFont(get_ui_font_family(), self.font_size, QFont.Weight.Bold))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())
        p.end()

class ColorSwatchButton(QPushButton):

    def __init__(self, label: str, color=(159, 119, 255, 255), parent=None):
        super().__init__(label, parent)
        self.label_text = label
        self.swatch = QColor(int(color[0]), int(color[1]), int(color[2]))
        self._hover = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(42)
        self.setMinimumWidth(10)
        self.setStyleSheet("background: transparent; border: none;")

    def set_color(self, color):
        self.swatch = QColor(int(color[0]), int(color[1]), int(color[2]))
        self.update()

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        hover = self._hover
        p.setPen(QPen(QColor(255, 255, 255, 150 if hover else 85), 1.4))
        p.setBrush(QColor(255, 255, 255, 34 if hover else 18))
        p.drawRoundedRect(rect, 11, 11)
        d = 20.0
        sw = QRectF(11.0, (rect.height() - d) / 2.0 + 0.5, d, d)
        p.setPen(QPen(QColor(255, 255, 255, 235), 1.6))
        p.setBrush(self.swatch)
        p.drawEllipse(sw)
        f = QFont(get_ui_font_family(), 10, QFont.Weight.Bold)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 240))
        text_left = sw.right() + 7.0
        text_rect = QRectF(text_left, 0.0, max(10.0, rect.right() - text_left - 6.0), self.height())
        fm = QFontMetrics(f)
        elided = fm.elidedText(self.label_text, Qt.TextElideMode.ElideRight, int(text_rect.width()))
        p.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elided)
        p.end()

class TextInputDialog(QDialog):
    def __init__(self, parent=None, initial: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Добавить текст")
        self.setModal(True)
        self.setFixedWidth(430)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(12)

        title = QLabel("Текст на фото")
        title.setStyleSheet("color: white; font-size: 19px; font-weight: 800;")
        hint = QLabel("Введи текст. Размер, цвет и обводка настраиваются справа.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #cfc6f5; font-size: 12px;")
        self.edit = QLineEdit(initial)
        self.edit.setPlaceholderText("Например: КОГДА МЕМ УЖЕ ГОТОВ")
        self.edit.setMinimumHeight(42)
        self.edit.selectAll()

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addStretch()
        cancel = QPushButton("Отмена")
        cancel.setObjectName("dialogBtn")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        ok = QPushButton("Добавить")
        ok.setObjectName("dialogPrimary")
        ok.setCursor(Qt.CursorShape.PointingHandCursor)
        ok.setDefault(True)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(ok)

        lay.addWidget(title)
        lay.addWidget(hint)
        lay.addWidget(self.edit)
        lay.addSpacing(4)
        lay.addLayout(row)
        self.edit.setFocus()

    def value(self) -> str:
        return self.edit.text().strip()

class CanvasDialog(QDialog):
    def __init__(self, parent=None, width: int = 1280, height: int = 720,
                 edit_mode: bool = False):
        super().__init__(parent)
        self.edit_mode = bool(edit_mode)
        self.setWindowTitle("Холст" if self.edit_mode else "Новый холст")
        self.setModal(True)
        self.setFixedWidth(440)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(12)

        title = QLabel("Редактировать холст" if self.edit_mode else "Размер холста")
        title.setStyleSheet("color: white; font-size: 19px; font-weight: 800;")
        hint = QLabel(
            "Измени размер холста — слои останутся и сдвинутся по центру."
            if self.edit_mode else
            "Выбери готовый формат или впиши свой размер в пикселях."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #cfc6f5; font-size: 12px;")

        sizes = QHBoxLayout()
        sizes.setSpacing(10)
        self.w_spin = QSpinBox()
        self.w_spin.setRange(64, 4096)
        self.w_spin.setValue(int(width))
        self.w_spin.setMinimumHeight(40)
        self.h_spin = QSpinBox()
        self.h_spin.setRange(64, 4096)
        self.h_spin.setValue(int(height))
        self.h_spin.setMinimumHeight(40)
        x_lbl = QLabel("×")
        x_lbl.setStyleSheet("color: #d7ceff; font-size: 18px; font-weight: 800;")
        sizes.addWidget(self.w_spin, 1)
        sizes.addWidget(x_lbl)
        sizes.addWidget(self.h_spin, 1)

        grid = QGridLayout()
        grid.setSpacing(8)
        presets = [
            ("Обложка 1280 × 720", 1280, 720),
            ("Full HD 1920 × 1080", 1920, 1080),
            ("Квадрат 1080 × 1080", 1080, 1080),
            ("Сторис 1080 × 1920", 1080, 1920),
        ]
        for i, (label, w, h) in enumerate(presets):
            b = QPushButton(label)
            b.setObjectName("dialogBtn")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setMinimumHeight(38)
            b.clicked.connect(lambda checked=False, ww=w, hh=h: self._set_size(ww, hh))
            grid.addWidget(b, i // 2, i % 2)

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addStretch()
        cancel = QPushButton("Отмена")
        cancel.setObjectName("dialogBtn")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        ok = QPushButton("Применить" if self.edit_mode else "Создать")
        ok.setObjectName("dialogPrimary")
        ok.setCursor(Qt.CursorShape.PointingHandCursor)
        ok.setDefault(True)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(ok)

        lay.addWidget(title)
        lay.addWidget(hint)
        lay.addLayout(sizes)
        lay.addLayout(grid)
        lay.addSpacing(4)
        lay.addLayout(row)

    def _set_size(self, w: int, h: int):
        self.w_spin.setValue(w)
        self.h_spin.setValue(h)

    def get_size(self) -> Tuple[int, int]:
        return int(self.w_spin.value()), int(self.h_spin.value())

class LayerRow(QFrame):
    def __init__(self, index: int, layer: Layer, selected: bool, on_click):
        super().__init__()
        self.index = index
        self.on_click = on_click
        self.selected = selected
        self.setObjectName("layerRow")
        self.setFixedHeight(60)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 6, 10, 6)
        lay.setSpacing(10)

        self.thumb_lbl = QLabel()
        self.thumb_lbl.setFixedSize(44, 44)
        self.thumb_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_lbl.setPixmap(self._make_thumb(layer))
        self.thumb_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self.thumb_lbl)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)
        display_name = layer.name + ("  (скрыт)" if not layer.visible else "")
        name_lbl = QLabel()
        fm = QFontMetrics(QFont(get_ui_font_family(), 11, QFont.Weight.Bold))
        name_lbl.setText(fm.elidedText(display_name, Qt.TextElideMode.ElideRight, 230))
        name_lbl.setToolTip(display_name)
        name_lbl.setStyleSheet(
            "color: %s; font-size: 13px; font-weight: 700;"
            % ("#ffffff" if layer.visible else "rgba(255,255,255,130)")
        )
        name_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        kind_txt = "скрыт" if not layer.visible else {
            "text": "текст", "arrow": "стрелка", "shape": "фигура",
            "laser": "лазерный блик",
        }.get(layer.kind, "изображение")
        sub_lbl = QLabel(kind_txt)
        sub_lbl.setStyleSheet("color: #cfc4ff; font-size: 11px;")
        sub_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text_col.addWidget(name_lbl)
        text_col.addWidget(sub_lbl)
        lay.addLayout(text_col, 1)

        self.set_selected(selected)

    def _make_thumb(self, layer: Layer) -> QPixmap:
        size = 44
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(18, 15, 42, 190))
        p.drawRoundedRect(QRectF(0, 0, size, size), 9, 9)
        try:
            p.setOpacity(1.0 if layer.visible else 0.35)
            src = pil_to_qpixmap(layer.image)
            scaled = src.scaled(size - 8, size - 8, Qt.AspectRatioMode.KeepAspectRatio,
                                Qt.TransformationMode.SmoothTransformation)
            x = (size - scaled.width()) // 2
            y = (size - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
        except Exception:
            pass
        p.end()
        return pm

    def set_selected(self, flag: bool):
        self.selected = bool(flag)
        if self.selected:
            self.setStyleSheet(
                "QFrame#layerRow { background: rgba(159,119,255,95);"
                " border: 1px solid rgba(255,255,255,150); border-radius: 12px; }"
            )
        else:
            self.setStyleSheet(
                "QFrame#layerRow { background: rgba(255,255,255,12);"
                " border: 1px solid rgba(255,255,255,28); border-radius: 12px; }"
                "QFrame#layerRow:hover { background: rgba(255,255,255,26); }"
            )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.on_click(self.index)
        super().mousePressEvent(event)

class EditorCanvas(QWidget):
    HANDLE_SIZE = 10.0
    MIN_LAYER_SIZE = 12

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(420, 320)
        self.zoom = 1.0
        self.pan = QPointF(0.0, 0.0)

        self.drag_mode: Optional[str] = None
        self.drag_handle: Optional[str] = None
        self.drag_start_canvas = (0.0, 0.0)
        self.drag_start_screen = QPointF(0.0, 0.0)
        self.drag_start_offset = (0, 0)
        self.drag_start_size = (0, 0)
        self.drag_orig_image: Optional[Image.Image] = None
        self.pan_start = QPointF(0.0, 0.0)
        self.drag_below_pixmap = QPixmap()
        self.drag_above_pixmap = QPixmap()
        self.drag_layer_pixmap = QPixmap()
        self._right_press_screen: Optional[QPointF] = None
        self._right_moved = False
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

        self._zoom_start = 1.0
        self._zoom_target = 1.0
        self._zoom_anchor_screen = QPointF(0.0, 0.0)
        self._zoom_anchor_canvas = (0.0, 0.0)
        self._zoom_anim = QVariantAnimation(self)
        self._zoom_anim.setDuration(110)
        self._zoom_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._zoom_anim.valueChanged.connect(self._on_zoom_anim)

    def fit_to_view(self):
        if hasattr(self, "_zoom_anim"):
            self._zoom_anim.stop()
        w = self.width()
        h = self.height()
        cw = max(1, self.app.canvas_width)
        ch = max(1, self.app.canvas_height)
        margin = 34
        zoom = min((w - margin * 2) / cw, (h - margin * 2) / ch)
        self.zoom = max(0.05, min(8.0, zoom))
        self.pan = QPointF(0.0, 0.0)
        self.update()

    def _origin(self) -> QPointF:
        cw = self.app.canvas_width * self.zoom
        ch = self.app.canvas_height * self.zoom
        return QPointF(self.width() / 2.0 - cw / 2.0 + self.pan.x(),
                       self.height() / 2.0 - ch / 2.0 + self.pan.y())

    def screen_to_canvas(self, sx: float, sy: float) -> Tuple[float, float]:
        o = self._origin()
        return ((sx - o.x()) / self.zoom, (sy - o.y()) / self.zoom)

    def canvas_to_screen(self, cx: float, cy: float) -> QPointF:
        o = self._origin()
        return QPointF(o.x() + cx * self.zoom, o.y() + cy * self.zoom)

    def _layer_screen_rect(self, layer: Layer) -> QRectF:
        tl = self.canvas_to_screen(layer.offset_x, layer.offset_y)
        return QRectF(tl.x(), tl.y(),
                      layer.image.width * self.zoom, layer.image.height * self.zoom)

    def _handle_positions(self, rect: QRectF) -> Dict[str, QPointF]:
        cx = rect.center().x()
        cy = rect.center().y()
        return {
            "nw": QPointF(rect.left(), rect.top()),
            "ne": QPointF(rect.right(), rect.top()),
            "sw": QPointF(rect.left(), rect.bottom()),
            "se": QPointF(rect.right(), rect.bottom()),
            "n": QPointF(cx, rect.top()),
            "s": QPointF(cx, rect.bottom()),
            "w": QPointF(rect.left(), cy),
            "e": QPointF(rect.right(), cy),
        }

    def _hit_handle(self, pos: QPointF) -> Optional[str]:
        idx = self.app.selected_layer_idx
        if idx is None or not (0 <= idx < len(self.app.layers)):
            return None
        layer = self.app.layers[idx]
        if not layer.visible:
            return None
        rect = self._layer_screen_rect(layer)
        tol = self.HANDLE_SIZE / 2 + 4
        for name in ("nw", "ne", "sw", "se", "n", "s", "w", "e"):
            pt = self._handle_positions(rect)[name]
            if abs(pos.x() - pt.x()) <= tol and abs(pos.y() - pt.y()) <= tol:
                return name
        return None

    def _layer_at(self, cx: float, cy: float) -> Optional[int]:
        for idx in range(len(self.app.layers) - 1, -1, -1):
            layer = self.app.layers[idx]
            if not layer.visible:
                continue
            lx = int(round(cx - layer.offset_x))
            ly = int(round(cy - layer.offset_y))
            if 0 <= lx < layer.image.width and 0 <= ly < layer.image.height:
                try:
                    if layer.image.getpixel((lx, ly))[3] > 10:
                        return idx
                except Exception:
                    return idx
        return None

    def _begin_drag_preview(self):
        idx = self.app.selected_layer_idx
        if idx is None or not (0 <= idx < len(self.app.layers)):
            self._clear_drag_preview()
            return
        layers = self.app.layers
        w, h = self.app.canvas_width, self.app.canvas_height
        self.drag_below_pixmap = pil_to_qpixmap(composite_layers(layers[:idx], w, h))
        if idx + 1 < len(layers):
            above = composite_layers(layers[idx + 1:], w, h, background=None)
            self.drag_above_pixmap = pil_to_qpixmap(above)
        else:
            self.drag_above_pixmap = QPixmap()
        self.drag_layer_pixmap = pil_to_qpixmap(layers[idx].image)

    def _clear_drag_preview(self):
        self.drag_below_pixmap = QPixmap()
        self.drag_above_pixmap = QPixmap()
        self.drag_layer_pixmap = QPixmap()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w = self.width()
        h = self.height()

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(8, 10, 28, 86))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 17, 17)

        o = self._origin()
        cw = self.app.canvas_width * self.zoom
        ch = self.app.canvas_height * self.zoom

        p.setBrush(QColor(0, 0, 0, 95))
        p.drawRoundedRect(QRectF(o.x() - 5, o.y() - 3, cw + 10, ch + 11), 9, 9)

        target = QRectF(o.x(), o.y(), cw, ch)
        idx = self.app.selected_layer_idx
        dragging = (self.drag_mode in ("move", "resize") and
                    not self.drag_below_pixmap.isNull() and
                    idx is not None and 0 <= idx < len(self.app.layers))
        if dragging:
            p.drawPixmap(target, self.drag_below_pixmap, QRectF(self.drag_below_pixmap.rect()))
            layer = self.app.layers[idx]
            if layer.visible and not self.drag_layer_pixmap.isNull():
                lr = self._layer_screen_rect(layer)
                p.save()
                p.setClipRect(target)
                p.drawPixmap(lr, self.drag_layer_pixmap, QRectF(self.drag_layer_pixmap.rect()))
                p.restore()
            if not self.drag_above_pixmap.isNull():
                p.drawPixmap(target, self.drag_above_pixmap, QRectF(self.drag_above_pixmap.rect()))
        else:
            pix = self.app.get_composite_pixmap()
            if not pix.isNull():
                p.drawPixmap(target, pix, QRectF(pix.rect()))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 80), 1.0))
        p.drawRect(target)

        show_hint = self.app.canvas_hint and bool(self.app.layers)
        if not self.app.layers:
            show_hint = True
        if show_hint:
            hint = "Открой фото или добавь текст" if self.app.layers else "Холст пуст — добавь фото или текст"
            p.setPen(QColor(95, 99, 120))
            p.setFont(QFont(get_ui_font_family(), 19, QFont.Weight.Bold))
            p.drawText(target, Qt.AlignmentFlag.AlignCenter, hint)

        idx = self.app.selected_layer_idx
        if idx is not None and 0 <= idx < len(self.app.layers):
            layer = self.app.layers[idx]
            if layer.visible:
                rect = self._layer_screen_rect(layer)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(190, 165, 255), 2.0))
                p.drawRect(rect)
                hs = self.HANDLE_SIZE
                p.setPen(QPen(QColor(145, 105, 245), 1.6))
                p.setBrush(QColor(255, 255, 255))
                for pt in self._handle_positions(rect).values():
                    p.drawRoundedRect(QRectF(pt.x() - hs / 2, pt.y() - hs / 2, hs, hs), 2.5, 2.5)
        p.end()

    def _on_zoom_anim(self, value):
        t = float(value)
        z = self._zoom_start + (self._zoom_target - self._zoom_start) * t
        self.zoom = z
        base_x = self.width() / 2.0 - self.app.canvas_width * z / 2.0
        base_y = self.height() / 2.0 - self.app.canvas_height * z / 2.0
        self.pan = QPointF(
            self._zoom_anchor_screen.x() - self._zoom_anchor_canvas[0] * z - base_x,
            self._zoom_anchor_screen.y() - self._zoom_anchor_canvas[1] * z - base_y,
        )
        self.update()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = 1.12 if delta > 0 else 1 / 1.12
        pos = event.position()
        start_zoom = self.zoom
        target = max(0.05, min(8.0, start_zoom * factor))
        if abs(target - start_zoom) < 1e-5:
            return
        self._zoom_start = float(start_zoom)
        self._zoom_target = float(target)
        self._zoom_anchor_screen = QPointF(pos)
        self._zoom_anchor_canvas = self.screen_to_canvas(pos.x(), pos.y())
        self._zoom_anim.stop()
        self._zoom_anim.setStartValue(0.0)
        self._zoom_anim.setEndValue(1.0)
        self._zoom_anim.start()
        event.accept()

    def mousePressEvent(self, event):
        self.setFocus()
        pos = event.position()
        btn = event.button()

        if btn == Qt.MouseButton.LeftButton and self.app._placing_laser:
            cx, cy = self.screen_to_canvas(pos.x(), pos.y())
            self.app.place_laser_at_canvas(cx, cy)
            event.accept()
            return

        if btn in (Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            self.drag_mode = "pan"
            self.drag_start_screen = QPointF(pos)
            self.pan_start = QPointF(self.pan)
            if btn == Qt.MouseButton.RightButton:
                self._right_press_screen = QPointF(pos)
                self._right_moved = False
            else:
                self._right_press_screen = None
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return

        if btn != Qt.MouseButton.LeftButton:
            return

        handle = self._hit_handle(pos)
        if handle and self.app.selected_layer_idx is not None:
            layer = self.app.layers[self.app.selected_layer_idx]
            self.drag_mode = "resize"
            self.drag_handle = handle
            self.drag_start_screen = QPointF(pos)
            self.drag_start_canvas = self.screen_to_canvas(pos.x(), pos.y())
            self.drag_start_offset = (int(layer.offset_x), int(layer.offset_y))
            self.drag_start_size = (layer.image.width, layer.image.height)
            self.drag_orig_image = layer.image.copy()
            self._begin_drag_preview()
            event.accept()
            return

        cx, cy = self.screen_to_canvas(pos.x(), pos.y())
        clicked = self._layer_at(cx, cy)
        if clicked is not None:
            self.app.select_layer(clicked)
            layer = self.app.layers[clicked]
            self.drag_mode = "move"
            self.drag_start_screen = QPointF(pos)
            self.drag_start_canvas = (cx, cy)
            self.drag_start_offset = (int(layer.offset_x), int(layer.offset_y))
            self._begin_drag_preview()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.app.update_status(f"Выбран слой: {layer.name}")
        else:
            self.app.select_layer(None)
        event.accept()

    def mouseMoveEvent(self, event):
        pos = event.position()

        if self.drag_mode == "pan":
            if self._right_press_screen is not None:
                d0 = pos - self._right_press_screen
                if abs(d0.x()) + abs(d0.y()) > 5:
                    self._right_moved = True
            d = pos - self.drag_start_screen
            self.pan = QPointF(self.pan_start.x() + d.x(), self.pan_start.y() + d.y())
            self.update()
            return

        if self.app._placing_laser:
            self.setCursor(Qt.CursorShape.CrossCursor)
            return

        if self.drag_mode == "move" and self.app.selected_layer_idx is not None:
            idx = self.app.selected_layer_idx
            if 0 <= idx < len(self.app.layers):
                layer = self.app.layers[idx]
                cx, cy = self.screen_to_canvas(pos.x(), pos.y())
                dx = cx - self.drag_start_canvas[0]
                dy = cy - self.drag_start_canvas[1]
                layer.offset_x = int(round(self.drag_start_offset[0] + dx))
                layer.offset_y = int(round(self.drag_start_offset[1] + dy))
                self.update()
            return

        if self.drag_mode == "resize" and self.app.selected_layer_idx is not None and self.drag_orig_image is not None:
            idx = self.app.selected_layer_idx
            if 0 <= idx < len(self.app.layers):
                layer = self.app.layers[idx]
                cx, cy = self.screen_to_canvas(pos.x(), pos.y())
                dx = cx - self.drag_start_canvas[0]
                dy = cy - self.drag_start_canvas[1]
                sx, sy = self.drag_start_offset
                sw, sh = self.drag_start_size
                left, top, right, bottom = float(sx), float(sy), float(sx + sw), float(sy + sh)
                h = self.drag_handle or ""
                mn = self.MIN_LAYER_SIZE
                if "w" in h:
                    left = min(right - mn, left + dx)
                if "e" in h:
                    right = max(left + mn, right + dx)
                if "n" in h:
                    top = min(bottom - mn, top + dy)
                if "s" in h:
                    bottom = max(top + mn, bottom + dy)
                nw = max(mn, int(round(right - left)))
                nh = max(mn, int(round(bottom - top)))
                layer.image = self.drag_orig_image.resize((nw, nh), Image.Resampling.BILINEAR)
                layer.offset_x = int(round(left))
                layer.offset_y = int(round(top))
                self.drag_layer_pixmap = pil_to_qpixmap(layer.image)
                self.update()
            return

        if self._hit_handle(pos):
            hcur = {
                "nw": Qt.CursorShape.SizeFDiagCursor,
                "se": Qt.CursorShape.SizeFDiagCursor,
                "ne": Qt.CursorShape.SizeBDiagCursor,
                "sw": Qt.CursorShape.SizeBDiagCursor,
                "n": Qt.CursorShape.SizeVerCursor,
                "s": Qt.CursorShape.SizeVerCursor,
                "w": Qt.CursorShape.SizeHorCursor,
                "e": Qt.CursorShape.SizeHorCursor,
            }.get(self._hit_handle(pos), Qt.CursorShape.ArrowCursor)
            self.setCursor(hcur)
        else:
            cx, cy = self.screen_to_canvas(pos.x(), pos.y())
            if self._layer_at(cx, cy) is not None:
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if self.drag_mode == "pan":
            was_right = self._right_press_screen is not None
            moved = self._right_moved
            press_pos = self._right_press_screen
            self.drag_mode = None
            self._right_press_screen = None
            self._right_moved = False
            if was_right and not moved and press_pos is not None:
                self.pan = QPointF(self.pan_start)
                self.setCursor(Qt.CursorShape.ArrowCursor)
                self.update()
                self._show_context_menu(press_pos)
                return
            self.setCursor(Qt.CursorShape.CrossCursor if self.app._placing_laser
                           else Qt.CursorShape.ArrowCursor)
            return

        mode = self.drag_mode
        idx = self.app.selected_layer_idx
        changed = False
        if mode in ("move", "resize") and idx is not None and 0 <= idx < len(self.app.layers):
            layer = self.app.layers[idx]
            now = (int(layer.offset_x), int(layer.offset_y), layer.image.width, layer.image.height)
            before = (self.drag_start_offset[0], self.drag_start_offset[1],
                      self.drag_start_size[0], self.drag_start_size[1])
            changed = now != before

            if mode == "resize" and self.drag_orig_image is not None:
                if layer.kind == "text" and changed:
                    old_h = max(1, self.drag_start_size[1])
                    ratio = layer.image.height / old_h
                    fs = int(round(float(layer.meta.get("font_size", 96)) * ratio))
                    layer.meta["font_size"] = max(14, min(400, fs))
                    self.app.regenerate_text_layer(layer)
                elif layer.kind == "arrow" and changed:
                    old_w = max(1, self.drag_start_size[0])
                    factor = layer.image.width / old_w
                    layer.meta["scale"] = max(0.05, float(layer.meta.get("scale", 1.0)) * factor)
                elif layer.kind == "laser" and changed:
                    layer.meta["size"] = max(80, min(1200, max(layer.image.width, layer.image.height)))
                    self.app.regenerate_laser_layer(layer)
                elif layer.kind not in ("text", "arrow", "laser"):
                    layer.image = self.drag_orig_image.resize(
                        (max(1, layer.image.width), max(1, layer.image.height)),
                        Image.Resampling.LANCZOS,
                    )
                    if layer.kind == "image" and layer.meta.get("_src_image") is not None:
                        src = layer.meta["_src_image"]
                        if src.size != layer.image.size:
                            layer.meta["_src_image"] = src.resize(
                                layer.image.size, Image.Resampling.LANCZOS)
                        self.app.apply_image_rounding(layer)

            if changed:
                self.app.save_history()
                self.app.invalidate_composite()
                self.app.update_layer_list()
                if layer.kind == "text":
                    self.app.sync_text_controls()
                elif layer.kind == "arrow":
                    self.app.sync_arrow_controls()
                elif layer.kind == "shape":
                    self.app.sync_shape_controls()
                    self.app.sync_image_controls()
                    self.app.sync_laser_controls()
                    self.app.sync_effect_controls()
                elif layer.kind == "laser":
                    self.app.sync_laser_controls()
                    self.app.sync_effect_controls()
                elif layer.kind == "image":
                    self.app.sync_image_controls()
                self.app.update_status(f"Слой: {layer.name} — {layer.image.width}×{layer.image.height}")

        self.drag_mode = None
        self.drag_handle = None
        self.drag_orig_image = None
        self._clear_drag_preview()
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def mouseDoubleClickEvent(self, event):
        if self.app._placing_laser:
            return
        pos = event.position()
        cx, cy = self.screen_to_canvas(pos.x(), pos.y())
        if self.app.selected_layer_idx is None or self._layer_at(cx, cy) is None:
            self.fit_to_view()

    def _show_context_menu(self, pos: QPointF):
        app = self.app
        if app._placing_laser:
            app._placing_laser = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
        cx, cy = self.screen_to_canvas(pos.x(), pos.y())
        idx = self._layer_at(cx, cy)
        menu = QMenu(self)
        menu.setStyleSheet(CONTEXT_MENU_QSS)
        if idx is not None:
            app.select_layer(idx)
            app.populate_layer_menu(menu, idx)
        else:
            app.populate_canvas_menu(menu)
        menu.exec(self.mapToGlobal(pos.toPoint()))

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Escape and self.app._placing_laser:
            self.app.cancel_laser_placement()
            return
        if key == Qt.Key.Key_Escape and self.drag_mode in ("move", "resize"):
            idx = self.app.selected_layer_idx
            if idx is not None and 0 <= idx < len(self.app.layers):
                layer = self.app.layers[idx]
                if self.drag_orig_image is not None and self.drag_mode == "resize":
                    layer.image = self.drag_orig_image
                layer.offset_x, layer.offset_y = self.drag_start_offset
                self.app.invalidate_composite()
            self.drag_mode = None
            self.drag_handle = None
            self.drag_orig_image = None
            self._clear_drag_preview()
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.update()
            return
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.app.delete_layer()
            return
        super().keyPressEvent(event)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("kyzpan")
        self.resize(1400, 900)
        self.setMinimumSize(1100, 720)

        self.canvas_width = 1280
        self.canvas_height = 720
        self.layers: List[Layer] = [
            Layer("Фон", Image.new("RGBA", (1280, 720), (255, 255, 255, 255)))
        ]
        self.selected_layer_idx: Optional[int] = None
        self.current_tab = 0
        self.canvas_hint = True
        self.pristine = True

        self.history: List[Dict[str, Any]] = []
        self.history_index = -1
        self._composite_cache: Optional[QPixmap] = None

        self._building = True
        self._syncing_controls = False
        self.text_style: Dict[str, Any] = dict(DEFAULT_TEXT_STYLE)
        self.shape_style: Dict[str, Any] = dict(DEFAULT_SHAPE_STYLE)
        self.arrow_style: Dict[str, Any] = {"style": "straight", "angle": 0, "outline": True}
        self.image_style: Dict[str, Any] = dict(DEFAULT_IMAGE_STYLE)
        self.laser_style: Dict[str, Any] = dict(DEFAULT_LASER_STYLE)
        self.lightning_style: Dict[str, Any] = dict(DEFAULT_LIGHTNING_STYLE)
        self.fire_style: Dict[str, Any] = dict(DEFAULT_FIRE_STYLE)
        self._placing_laser = False
        self.assets: List[str] = []
        self.builtin_assets: List[str] = []
        self.icon_assets: List[str] = []
        self.dark_triad_assets: List[str] = []
        self.user_assets: List[str] = []
        self.layer_rows: List[LayerRow] = []
        self._did_initial_fit = False
        self._shortcuts = []

        _icon_path = app_icon_path()
        if _icon_path:
            self.setWindowIcon(QIcon(_icon_path))

        self._setup_ui()
        self._setup_shortcuts()
        self._building = False

        self.save_history(mark_dirty=False)
        self.refresh_assets()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.update_history_buttons()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._did_initial_fit:
            self._did_initial_fit = True
            QTimer.singleShot(0, self.canvas.fit_to_view)

    def _setup_ui(self):
        container = QWidget()
        container.setObjectName("rootContainer")
        container.setStyleSheet("QWidget#rootContainer { background: transparent; }")
        self.setCentralWidget(container)
        self._stack = QStackedLayout(container)
        self._stack.setContentsMargins(0, 0, 0, 0)
        self._stack.setStackingMode(QStackedLayout.StackingMode.StackAll)

        self.bg = WinterBackground()
        self._stack.addWidget(self.bg)

        self.ui_layer = UiLayer()
        self.ui_layer.setObjectName("uiLayer")
        self.ui_layer.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._stack.addWidget(self.ui_layer)
        self._stack.setCurrentWidget(self.ui_layer)

        root = QVBoxLayout(self.ui_layer)
        root.setContentsMargins(22, 16, 22, 14)
        root.setSpacing(12)

        header = GlassPanel(radius=22, variant="header")
        header.setFixedHeight(74)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 8, 16, 10)
        hl.setSpacing(10)

        logo_col = QVBoxLayout()
        logo_col.setSpacing(0)
        logo_col.setContentsMargins(0, 0, 0, 0)
        logo = QLabel("kyzpan")
        logo.setStyleSheet("color: white; font-size: 25px; font-weight: 900;")
        logo_sub = QLabel("мем-редактор")
        logo_sub.setStyleSheet("color: #d7ceff; font-size: 10px; font-weight: 600;")
        logo_col.addWidget(logo)
        logo_col.addWidget(logo_sub)
        self.app_icon_path = app_icon_path()
        self.header_icon = AppIconBadge(self.app_icon_path, size=46)
        hl.addWidget(self.header_icon)
        hl.addSpacing(2)
        hl.addLayout(logo_col)
        hl.addSpacing(16)

        self.open_btn = GlassButton("Открыть фото", BLUE, height=46, font_size=11)
        self.open_btn.clicked.connect(self.load_image)
        self.top_photo_btn = GlassButton("Добавить фото", BLUE, height=46, font_size=11)
        self.top_photo_btn.setToolTip("Наложить другое фото слоем на текущий холст")
        self.top_photo_btn.clicked.connect(self.add_photo_layer)
        self.top_text_btn = GlassButton("Добавить текст", PURPLE, height=46, font_size=11)
        self.top_text_btn.clicked.connect(self.add_text_layer)
        self.save_btn = GlassButton("Сохранить", PINK, height=46, font_size=11)
        self.save_btn.clicked.connect(self.export_image)
        hl.addWidget(self.open_btn)
        hl.addWidget(self.top_photo_btn)
        hl.addWidget(self.top_text_btn)
        hl.addStretch(1)
        hl.addWidget(self.save_btn)
        root.addWidget(header)

        body = QHBoxLayout()
        body.setSpacing(14)

        canvas_panel = GlassPanel(radius=24)
        cl = QVBoxLayout(canvas_panel)
        cl.setContentsMargins(10, 10, 10, 10)
        cl.setSpacing(0)
        self.canvas = EditorCanvas(canvas_panel, self)
        cl.addWidget(self.canvas)
        body.addWidget(canvas_panel, 1)

        right_panel = GlassPanel(radius=24)
        right_panel.setFixedWidth(394)
        self._build_right_panel(right_panel)
        body.addWidget(right_panel)
        root.addLayout(body, 1)

        bottom = GlassPanel(radius=20)
        bottom.setFixedHeight(56)
        bl = QHBoxLayout(bottom)
        bl.setContentsMargins(18, 6, 14, 8)
        bl.setSpacing(8)

        self.status_lbl = QLabel("Открой фото или добавь текст")
        self.status_lbl.setStyleSheet("color: #d7ceff; font-size: 12px; font-weight: 600;")
        self.status_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        bl.addWidget(self.status_lbl, 1)

        self.undo_btn = GlassButton("Отменить", QColor(140, 155, 235), height=38, font_size=9)
        self.undo_btn.clicked.connect(self.undo)
        self.redo_btn = GlassButton("Повторить", PURPLE, height=38, font_size=9)
        self.redo_btn.clicked.connect(self.redo)
        self.canvas_size_btn = GlassButton("Холст", PINK, height=38, font_size=9)
        self.canvas_size_btn.clicked.connect(self.edit_canvas)
        bl.addWidget(self.undo_btn)
        bl.addWidget(self.redo_btn)
        bl.addWidget(self.canvas_size_btn)
        root.addWidget(bottom)
        self.ui_layer.schedule_shadow_rebuild()

    def _setup_shortcuts(self):
        def add(key: str, cb):
            sc = QShortcut(QKeySequence(key), self)
            sc.activated.connect(cb)
            self._shortcuts.append(sc)

        add("Ctrl+O", self.load_image)
        add("Ctrl+Shift+O", self.add_photo_layer)
        add("Ctrl+S", self.export_image)
        add("Ctrl+Z", self.undo)
        add("Ctrl+Shift+Z", self.redo)
        add("Ctrl+Y", self.redo)
        add("Ctrl+T", self.add_text_layer)

    def _build_right_panel(self, panel):
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        tab_grid = QGridLayout()
        tab_grid.setSpacing(8)
        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        self.tab_buttons = []
        names = ("Ассеты", "Иконки", "Эффекты", "Слои", "Текст")
        for i, title in enumerate(names):
            b = QPushButton(title)
            b.setObjectName("tabBtn")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFixedHeight(40)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.tab_group.addButton(b, i)
            b.clicked.connect(lambda checked=False, idx=i: self.switch_tab(idx))
            tab_grid.addWidget(b, i // 3, i % 3)
            self.tab_buttons.append(b)
        self.tab_buttons[0].setChecked(True)
        lay.addLayout(tab_grid)

        self.pages = QStackedWidget()
        self.pages.setObjectName("stack")
        self.pages.addWidget(self._build_assets_page())
        self.pages.addWidget(self._build_icons_page())
        self.pages.addWidget(self._build_effects_page())
        self.pages.addWidget(self._build_layers_page())
        self.pages.addWidget(self._build_text_page())
        lay.addWidget(self.pages, 1)

    def switch_tab(self, idx: int):
        if not (0 <= idx < self.pages.count()):
            return
        self.current_tab = idx
        self.pages.setCurrentIndex(idx)
        if 0 <= idx < len(self.tab_buttons):
            self.tab_buttons[idx].setChecked(True)
        if idx in (0, 1):
            self.refresh_assets()
        elif idx == 3:
            self.update_layer_list()
        elif idx == 4:
            self.sync_text_controls()

    def _build_assets_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        inner = QWidget()
        inner.setObjectName("scrollInner")
        v = QVBoxLayout(inner)
        v.setContentsMargins(0, 0, 4, 4)
        v.setSpacing(10)

        card = QFrame(); card.setObjectName("card")
        cl = QVBoxLayout(card); cl.setContentsMargins(14, 11, 14, 12); cl.setSpacing(7)
        title = QLabel("СТРЕЛКА"); title.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        cl.addWidget(title)
        style_row = QHBoxLayout(); style_row.setSpacing(8)
        self.arrow_straight_btn = QPushButton("Прямая"); self.arrow_straight_btn.setObjectName("toggleBtn")
        self.arrow_curved_btn = QPushButton("Закруглённая"); self.arrow_curved_btn.setObjectName("toggleBtn")
        self.arrow_group = QButtonGroup(self); self.arrow_group.setExclusive(True)
        for b in (self.arrow_straight_btn, self.arrow_curved_btn):
            b.setCheckable(True); b.setCursor(Qt.CursorShape.PointingHandCursor); b.setFixedHeight(38)
            self.arrow_group.addButton(b); style_row.addWidget(b, 1)
        self.arrow_straight_btn.setChecked(True)
        self.arrow_straight_btn.clicked.connect(lambda checked=False: self.on_arrow_style_changed("straight"))
        self.arrow_curved_btn.clicked.connect(lambda checked=False: self.on_arrow_style_changed("curved"))
        cl.addLayout(style_row)
        rot_row = QHBoxLayout(); rot_row.setSpacing(8)
        rot_lbl = QLabel("Поворот"); rot_lbl.setStyleSheet("color: #e8e3ff; font-size: 12px; font-weight: 600;")
        self.arrow_angle_lbl = QLabel("0°"); self.arrow_angle_lbl.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        rot_row.addWidget(rot_lbl); rot_row.addStretch(1); rot_row.addWidget(self.arrow_angle_lbl)
        cl.addLayout(rot_row)
        self.arrow_slider = QSlider(Qt.Orientation.Horizontal); self.arrow_slider.setRange(0, 23)
        self.arrow_slider.setSingleStep(1); self.arrow_slider.setPageStep(3); self.arrow_slider.setValue(0)
        self.arrow_slider.valueChanged.connect(self.on_arrow_angle_changed)
        self.arrow_slider.sliderReleased.connect(self.on_arrow_slider_released)
        cl.addWidget(self.arrow_slider)
        self.arrow_outline_cb = QCheckBox("Чёрная обводка"); self.arrow_outline_cb.setChecked(True)
        self.arrow_outline_cb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.arrow_outline_cb.toggled.connect(self.on_arrow_outline_toggled)
        cl.addWidget(self.arrow_outline_cb)
        self.add_arrow_btn = GlassButton("Добавить стрелку", CORAL, height=44, font_size=10)
        self.add_arrow_btn.clicked.connect(self.add_arrow_layer)
        cl.addWidget(self.add_arrow_btn)
        hint = QLabel("Выбери стрелку на холсте — настройки изменят её.")
        hint.setWordWrap(True); hint.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;")
        cl.addWidget(hint)
        v.addWidget(card)

        shape_card = QFrame(); shape_card.setObjectName("card")
        shl = QVBoxLayout(shape_card); shl.setContentsMargins(14, 11, 14, 12); shl.setSpacing(7)
        shape_title = QLabel("ФИГУРЫ"); shape_title.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        shl.addWidget(shape_title)
        shape_colors = QHBoxLayout(); shape_colors.setSpacing(8)
        self.shape_fill_btn = ColorSwatchButton("Заливка", DEFAULT_SHAPE_STYLE["fill"])
        self.shape_fill_btn.setToolTip("Цвет заливки фигуры")
        self.shape_fill_btn.clicked.connect(self.choose_shape_fill_color)
        self.shape_outline_btn = ColorSwatchButton("Обводка", DEFAULT_SHAPE_STYLE["outline"])
        self.shape_outline_btn.setToolTip("Цвет обводки фигуры")
        self.shape_outline_btn.clicked.connect(self.choose_shape_outline_color)
        shape_colors.addWidget(self.shape_fill_btn, 1); shape_colors.addWidget(self.shape_outline_btn, 1)
        shl.addLayout(shape_colors)
        shape_row = QHBoxLayout(); shape_row.setSpacing(8)
        self.circle_btn = GlassButton("Круг", BLUE, height=40, font_size=10)
        self.circle_btn.clicked.connect(lambda checked=False: self.add_shape_layer("circle"))
        self.rect_btn = GlassButton("Прямоугольник", PINK, height=40, font_size=10)
        self.rect_btn.clicked.connect(lambda checked=False: self.add_shape_layer("rectangle"))
        shape_row.addWidget(self.circle_btn, 1); shape_row.addWidget(self.rect_btn, 1)
        shl.addLayout(shape_row)
        self.hex_btn = GlassButton("Шестиугольник", QColor(74, 196, 178), height=40, font_size=10)
        self.hex_btn.clicked.connect(lambda checked=False: self.add_shape_layer("hexagon"))
        shl.addWidget(self.hex_btn)
        shape_hint = QLabel("Фигуру можно двигать, растягивать и крутить как обычный слой.")
        shape_hint.setWordWrap(True); shape_hint.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;")
        shl.addWidget(shape_hint)
        v.addWidget(shape_card)

        row = QHBoxLayout(); row.setSpacing(6)
        assets_title = QLabel("МЕМЫ / МОИ АССЕТЫ"); assets_title.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        row.addWidget(assets_title); row.addStretch(1)
        refresh_btn = QPushButton("Обновить"); refresh_btn.setObjectName("smallBtn"); refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.refresh_assets)
        import_btn = QPushButton("Импорт"); import_btn.setObjectName("smallBtn"); import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        import_btn.clicked.connect(self.import_assets)
        row.addWidget(refresh_btn); row.addWidget(import_btn)
        v.addLayout(row)

        self.assets_list_layout = QVBoxLayout(); self.assets_list_layout.setContentsMargins(0, 0, 0, 0); self.assets_list_layout.setSpacing(6)
        v.addLayout(self.assets_list_layout)
        v.addStretch(1)
        scroll.setWidget(inner)
        self.assets_scroll = scroll
        self._paint_shape_color_buttons()
        return scroll

    def _build_icons_page(self) -> QWidget:
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        inner = QWidget(); inner.setObjectName("scrollInner")
        v = QVBoxLayout(inner); v.setContentsMargins(0, 0, 4, 4); v.setSpacing(10)
        head = QHBoxLayout(); head.setSpacing(6)
        t = QLabel("ИКОНКИ"); t.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        head.addWidget(t); head.addStretch(1)
        refresh_btn = QPushButton("Обновить"); refresh_btn.setObjectName("smallBtn"); refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.refresh_assets); head.addWidget(refresh_btn)
        v.addLayout(head)
        hint = QLabel("Клик по иконке добавит её на холст как слой.")
        hint.setWordWrap(True); hint.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;")
        v.addWidget(hint)
        self.icons_list_layout = QVBoxLayout(); self.icons_list_layout.setContentsMargins(0,0,0,0); self.icons_list_layout.setSpacing(6)
        v.addLayout(self.icons_list_layout)
        v.addStretch(1)
        scroll.setWidget(inner)
        self.icons_scroll = scroll
        return scroll

    def _build_effects_page(self) -> QWidget:
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        inner = QWidget(); inner.setObjectName("scrollInner")
        v = QVBoxLayout(inner); v.setContentsMargins(0, 0, 4, 4); v.setSpacing(10)

        laser_card = QFrame(); laser_card.setObjectName("card")
        ll = QVBoxLayout(laser_card); ll.setContentsMargins(14, 11, 14, 12); ll.setSpacing(6)
        laser_title = QLabel("ЛАЗЕРНЫЕ ГЛАЗА"); laser_title.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        ll.addWidget(laser_title)
        self.laser_add_btn = GlassButton("Лазерный блик", CORAL, height=42, font_size=10)
        self.laser_add_btn.setToolTip("Нажми, затем кликни по холсту в нужном месте")
        self.laser_add_btn.clicked.connect(self.start_laser_placement)
        ll.addWidget(self.laser_add_btn)
        lsize_row = QHBoxLayout(); lsize_row.setSpacing(8)
        lsize_lbl = QLabel("РАЗМЕР"); lsize_lbl.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        self.laser_size_val = QLabel(str(DEFAULT_LASER_STYLE["size"]))
        self.laser_size_val.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        lsize_row.addWidget(lsize_lbl); lsize_row.addStretch(1); lsize_row.addWidget(self.laser_size_val); ll.addLayout(lsize_row)
        self.laser_size_slider = QSlider(Qt.Orientation.Horizontal); self.laser_size_slider.setRange(80, 1200)
        self.laser_size_slider.setSingleStep(10); self.laser_size_slider.setPageStep(40); self.laser_size_slider.setValue(int(DEFAULT_LASER_STYLE["size"]))
        self.laser_size_slider.valueChanged.connect(self.on_laser_size_changed); self.laser_size_slider.sliderReleased.connect(self.on_laser_slider_released)
        ll.addWidget(self.laser_size_slider)
        langle_row = QHBoxLayout(); langle_row.setSpacing(8)
        langle_lbl = QLabel("ПОВОРОТ"); langle_lbl.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        self.laser_angle_val = QLabel("0°"); self.laser_angle_val.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        langle_row.addWidget(langle_lbl); langle_row.addStretch(1); langle_row.addWidget(self.laser_angle_val); ll.addLayout(langle_row)
        self.laser_angle_slider = QSlider(Qt.Orientation.Horizontal); self.laser_angle_slider.setRange(0, 359)
        self.laser_angle_slider.setSingleStep(1); self.laser_angle_slider.setPageStep(15); self.laser_angle_slider.setValue(0)
        self.laser_angle_slider.valueChanged.connect(self.on_laser_angle_changed); self.laser_angle_slider.sliderReleased.connect(self.on_laser_slider_released)
        ll.addWidget(self.laser_angle_slider)
        lop_row = QHBoxLayout(); lop_row.setSpacing(8)
        lop_lbl = QLabel("ЯРКОСТЬ"); lop_lbl.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        self.laser_opacity_val = QLabel("100%"); self.laser_opacity_val.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        lop_row.addWidget(lop_lbl); lop_row.addStretch(1); lop_row.addWidget(self.laser_opacity_val); ll.addLayout(lop_row)
        self.laser_opacity_slider = QSlider(Qt.Orientation.Horizontal); self.laser_opacity_slider.setRange(15, 100)
        self.laser_opacity_slider.setSingleStep(5); self.laser_opacity_slider.setPageStep(15); self.laser_opacity_slider.setValue(int(DEFAULT_LASER_STYLE["opacity"]))
        self.laser_opacity_slider.valueChanged.connect(self.on_laser_opacity_changed); self.laser_opacity_slider.sliderReleased.connect(self.on_laser_slider_released)
        ll.addWidget(self.laser_opacity_slider)
        laser_hint = QLabel("Нажми кнопку и кликни по фото. Второй глаз — ещё раз нажми и кликни.")
        laser_hint.setWordWrap(True); laser_hint.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;")
        ll.addWidget(laser_hint)
        v.addWidget(laser_card)

        light_card = QFrame(); light_card.setObjectName("card")
        ltl = QVBoxLayout(light_card); ltl.setContentsMargins(14, 11, 14, 12); ltl.setSpacing(6)
        ltl.addWidget(QLabel("МОЛНИЯ", styleSheet="color: #d7ceff; font-size: 11px; font-weight: 800;"))
        self.lightning_add_btn = GlassButton("Добавить молнию", BLUE, height=42, font_size=10)
        self.lightning_add_btn.clicked.connect(lambda checked=False: self.add_effect_layer("lightning"))
        ltl.addWidget(self.lightning_add_btn)
        lsize = QHBoxLayout(); lsize.addWidget(QLabel("РАЗМЕР", styleSheet="color:#d7ceff;font-size:11px;font-weight:800;")); lsize.addStretch(1)
        self.lightning_size_val = QLabel("480"); self.lightning_size_val.setStyleSheet("color:#ff9bd6;font-size:12px;font-weight:800;"); lsize.addWidget(self.lightning_size_val)
        ltl.addLayout(lsize)
        self.lightning_size_slider = QSlider(Qt.Orientation.Horizontal); self.lightning_size_slider.setRange(120,1400); self.lightning_size_slider.setValue(480)
        self.lightning_size_slider.valueChanged.connect(self.on_lightning_size_changed); self.lightning_size_slider.sliderReleased.connect(self.on_effect_slider_released)
        ltl.addWidget(self.lightning_size_slider)
        lop = QHBoxLayout(); lop.addWidget(QLabel("ЯРКОСТЬ", styleSheet="color:#d7ceff;font-size:11px;font-weight:800;")); lop.addStretch(1)
        self.lightning_opacity_val = QLabel("100%"); self.lightning_opacity_val.setStyleSheet("color:#ff9bd6;font-size:12px;font-weight:800;"); lop.addWidget(self.lightning_opacity_val)
        ltl.addLayout(lop)
        self.lightning_opacity_slider = QSlider(Qt.Orientation.Horizontal); self.lightning_opacity_slider.setRange(15,100); self.lightning_opacity_slider.setValue(100)
        self.lightning_opacity_slider.valueChanged.connect(self.on_lightning_opacity_changed); self.lightning_opacity_slider.sliderReleased.connect(self.on_effect_slider_released)
        ltl.addWidget(self.lightning_opacity_slider)
        lth = QLabel("Яркая электрическая молния. Можно двигать, растягивать и менять яркость.")
        lth.setWordWrap(True); lth.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;"); ltl.addWidget(lth)
        v.addWidget(light_card)

        fire_card = QFrame(); fire_card.setObjectName("card")
        fl = QVBoxLayout(fire_card); fl.setContentsMargins(14, 11, 14, 12); fl.setSpacing(6)
        fl.addWidget(QLabel("ОГОНЬ", styleSheet="color: #d7ceff; font-size: 11px; font-weight: 800;"))
        self.fire_add_btn = GlassButton("Добавить огонь", QColor(255, 140, 70), height=42, font_size=10)
        self.fire_add_btn.clicked.connect(lambda checked=False: self.add_effect_layer("fire"))
        fl.addWidget(self.fire_add_btn)
        fsize = QHBoxLayout(); fsize.addWidget(QLabel("РАЗМЕР", styleSheet="color:#d7ceff;font-size:11px;font-weight:800;")); fsize.addStretch(1)
        self.fire_size_val = QLabel("480"); self.fire_size_val.setStyleSheet("color:#ff9bd6;font-size:12px;font-weight:800;"); fsize.addWidget(self.fire_size_val)
        fl.addLayout(fsize)
        self.fire_size_slider = QSlider(Qt.Orientation.Horizontal); self.fire_size_slider.setRange(120,1400); self.fire_size_slider.setValue(480)
        self.fire_size_slider.valueChanged.connect(self.on_fire_size_changed); self.fire_size_slider.sliderReleased.connect(self.on_effect_slider_released)
        fl.addWidget(self.fire_size_slider)
        fop = QHBoxLayout(); fop.addWidget(QLabel("ЯРКОСТЬ", styleSheet="color:#d7ceff;font-size:11px;font-weight:800;")); fop.addStretch(1)
        self.fire_opacity_val = QLabel("100%"); self.fire_opacity_val.setStyleSheet("color:#ff9bd6;font-size:12px;font-weight:800;"); fop.addWidget(self.fire_opacity_val)
        fl.addLayout(fop)
        self.fire_opacity_slider = QSlider(Qt.Orientation.Horizontal); self.fire_opacity_slider.setRange(15,100); self.fire_opacity_slider.setValue(100)
        self.fire_opacity_slider.valueChanged.connect(self.on_fire_opacity_changed); self.fire_opacity_slider.sliderReleased.connect(self.on_effect_slider_released)
        fl.addWidget(self.fire_opacity_slider)
        fth = QLabel("Огненный эффект. Можно двигать, растягивать и менять яркость.")
        fth.setWordWrap(True); fth.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;"); fl.addWidget(fth)
        v.addWidget(fire_card)

        v.addStretch(1)
        scroll.setWidget(inner)
        return scroll

    def _build_layers_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        inner = QWidget()
        inner.setObjectName("scrollInner")
        v = QVBoxLayout(inner)
        v.setContentsMargins(0, 0, 4, 4)
        v.setSpacing(10)

        self.add_photo_btn = GlassButton("Добавить фото", BLUE, height=46, font_size=11)
        self.add_photo_btn.clicked.connect(self.add_photo_layer)
        v.addWidget(self.add_photo_btn)

        grid = QGridLayout()
        grid.setSpacing(8)
        specs = [
            ("Вверх", self.move_layer_up),
            ("Вниз", self.move_layer_down),
            ("Копия", self.copy_selected_layer),
            ("Удалить", self.delete_layer),
            ("Повернуть", self.rotate_selected_layer),
            ("Отразить", self.flip_selected_layer),
            ("На весь холст", self.stretch_selected_layer),
            ("Скрыть", self.toggle_selected_visibility),
        ]
        self.action_buttons = []
        for i, (label, cb) in enumerate(specs):
            b = QPushButton(label)
            b.setObjectName("actionBtn")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setMinimumHeight(38)
            b.clicked.connect(cb)
            grid.addWidget(b, i // 2, i % 2)
            self.action_buttons.append(b)
        self.visibility_btn = self.action_buttons[-1]
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        v.addLayout(grid)

        round_card = QFrame()
        round_card.setObjectName("card")
        rl = QVBoxLayout(round_card)
        rl.setContentsMargins(14, 11, 14, 12)
        rl.setSpacing(4)

        rhead = QHBoxLayout()
        rhead.setSpacing(8)
        rtitle = QLabel("СКРУГЛЕНИЕ ФОТО")
        rtitle.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        self.round_val = QLabel("0%")
        self.round_val.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        rhead.addWidget(rtitle)
        rhead.addStretch(1)
        rhead.addWidget(self.round_val)
        rl.addLayout(rhead)

        self.round_slider = QSlider(Qt.Orientation.Horizontal)
        self.round_slider.setRange(0, 50)
        self.round_slider.setSingleStep(1)
        self.round_slider.setPageStep(5)
        self.round_slider.setValue(0)
        self.round_slider.setToolTip("Скругление углов выбранного фото: 50% — полный круг")
        self.round_slider.valueChanged.connect(self.on_round_changed)
        self.round_slider.sliderReleased.connect(self.on_round_slider_released)
        rl.addWidget(self.round_slider)

        rhint = QLabel("Выбери фото-слой на холсте или в списке и тяни ползунок. "
                       "50% — полностью круглые углы.")
        rhint.setWordWrap(True)
        rhint.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;")
        rl.addWidget(rhint)
        v.addWidget(round_card)

        layers_title = QLabel("СЛОИ")
        layers_title.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        v.addWidget(layers_title)

        self.layers_list_layout = QVBoxLayout()
        self.layers_list_layout.setContentsMargins(0, 0, 0, 0)
        self.layers_list_layout.setSpacing(6)
        self.layers_list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        v.addLayout(self.layers_list_layout)
        v.addStretch(1)

        scroll.setWidget(inner)
        self.layers_scroll = scroll
        return scroll

    def _build_text_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        inner = QWidget()
        inner.setObjectName("scrollInner")
        v = QVBoxLayout(inner)
        v.setContentsMargins(0, 0, 4, 4)
        v.setSpacing(10)

        self.add_text_side_btn = GlassButton("Добавить текст", PURPLE, height=46, font_size=11)
        self.add_text_side_btn.clicked.connect(self.add_text_layer)
        v.addWidget(self.add_text_side_btn)

        style_card = QFrame()
        style_card.setObjectName("card")
        sl = QVBoxLayout(style_card)
        sl.setContentsMargins(14, 11, 14, 12)
        sl.setSpacing(7)
        style_title = QLabel("СТИЛЬ")
        style_title.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        sl.addWidget(style_title)

        self.preset_buttons = []
        for label, fill, stroke in TEXT_PRESETS:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setMinimumHeight(36)
            b.clicked.connect(lambda checked=False, f=fill, s=stroke: self.apply_text_preset(f, s))
            b.setStyleSheet(
                "QPushButton { background: rgba(255,255,255,14); color: rgb(%d,%d,%d);"
                " border: 1px solid rgba(255,255,255,40); border-radius: 11px;"
                " padding: 7px 6px; font-weight: 800; font-size: 12px; }"
                "QPushButton:hover { background: rgba(255,255,255,28); }"
                "QPushButton:checked { background: rgba(159,119,255,85);"
                " border: 2px solid #ff73be; }"
                % (fill[0], fill[1], fill[2])
            )
            sl.addWidget(b)
            self.preset_buttons.append((b, fill, stroke))
        v.addWidget(style_card)

        colors_row = QHBoxLayout()
        colors_row.setSpacing(8)
        self.fill_btn = QPushButton("Цвет текста")
        self.fill_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fill_btn.setMinimumHeight(42)
        self.fill_btn.clicked.connect(self.choose_fill_color)
        self.rainbow_btn = QPushButton("Радуга")
        self.rainbow_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rainbow_btn.setMinimumHeight(42)
        self.rainbow_btn.setCheckable(True)
        self.rainbow_btn.setToolTip("Радужная заливка текста")
        self.rainbow_btn.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,16); color: #ffffff;"
            " border: 2px solid rgba(255,255,255,75); border-radius: 11px;"
            " padding: 8px 4px; font-weight: 800; font-size: 12px; }"
            "QPushButton:hover { border: 2px solid #ff73be; }"
            "QPushButton:checked {"
            " background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            " stop:0 #ff5a5a, stop:0.17 #ffb347, stop:0.34 #ffe66d,"
            " stop:0.5 #5ee08a, stop:0.66 #49c7ff, stop:0.83 #6b7bff, stop:1 #d46bff);"
            " color: #101018; border: 2px solid #ffffff; }"
        )
        self.rainbow_btn.toggled.connect(self.on_rainbow_toggled)
        self.stroke_color_btn = QPushButton("Обводка")
        self.stroke_color_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stroke_color_btn.setMinimumHeight(42)
        self.stroke_color_btn.clicked.connect(self.choose_stroke_color)
        colors_row.addWidget(self.fill_btn, 1)
        colors_row.addWidget(self.rainbow_btn, 1)
        colors_row.addWidget(self.stroke_color_btn, 1)
        v.addLayout(colors_row)

        sliders_card = QFrame()
        sliders_card.setObjectName("card")
        scl = QVBoxLayout(sliders_card)
        scl.setContentsMargins(14, 11, 14, 12)
        scl.setSpacing(4)

        size_row = QHBoxLayout()
        size_lbl = QLabel("РАЗМЕР")
        size_lbl.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        self.font_size_val = QLabel("96")
        self.font_size_val.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        size_row.addWidget(size_lbl)
        size_row.addStretch(1)
        size_row.addWidget(self.font_size_val)
        scl.addLayout(size_row)

        self.font_slider = QSlider(Qt.Orientation.Horizontal)
        self.font_slider.setRange(24, 180)
        self.font_slider.setValue(DEFAULT_TEXT_STYLE["font_size"])
        self.font_slider.valueChanged.connect(self.on_font_size_changed)
        self.font_slider.sliderReleased.connect(self.on_text_slider_released)
        scl.addWidget(self.font_slider)

        stroke_row = QHBoxLayout()
        stroke_lbl = QLabel("ОБВОДКА")
        stroke_lbl.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        self.stroke_val = QLabel("6")
        self.stroke_val.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        stroke_row.addWidget(stroke_lbl)
        stroke_row.addStretch(1)
        stroke_row.addWidget(self.stroke_val)
        scl.addLayout(stroke_row)

        self.stroke_slider = QSlider(Qt.Orientation.Horizontal)
        self.stroke_slider.setRange(0, 12)
        self.stroke_slider.setValue(DEFAULT_TEXT_STYLE["stroke"])
        self.stroke_slider.valueChanged.connect(self.on_text_stroke_changed)
        self.stroke_slider.sliderReleased.connect(self.on_text_slider_released)
        scl.addWidget(self.stroke_slider)

        rot_row = QHBoxLayout()
        rot_lbl = QLabel("ПОВОРОТ")
        rot_lbl.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        self.rotation_val = QLabel("0°")
        self.rotation_val.setStyleSheet("color: #ff9bd6; font-size: 12px; font-weight: 800;")
        rot_row.addWidget(rot_lbl)
        rot_row.addStretch(1)
        rot_row.addWidget(self.rotation_val)
        scl.addLayout(rot_row)

        self.rotation_slider = QSlider(Qt.Orientation.Horizontal)
        self.rotation_slider.setRange(0, 359)
        self.rotation_slider.setSingleStep(1)
        self.rotation_slider.setPageStep(15)
        self.rotation_slider.setValue(0)
        self.rotation_slider.valueChanged.connect(self.on_text_rotation_changed)
        self.rotation_slider.sliderReleased.connect(self.on_text_slider_released)
        scl.addWidget(self.rotation_slider)
        v.addWidget(sliders_card)

        hint = QLabel("Выбери текст на холсте — настройки изменят его. Иначе стиль применится к новому тексту.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: rgba(220,212,255,170); font-size: 10px;")
        v.addWidget(hint)
        v.addStretch(1)

        scroll.setWidget(inner)
        return scroll

    def update_status(self, msg: str):
        self.status_lbl.setText(msg)

    def invalidate_composite(self):
        self._composite_cache = None

    def get_composite_pixmap(self) -> QPixmap:
        if self._composite_cache is None:
            im = composite_layers(self.layers, self.canvas_width, self.canvas_height)
            self._composite_cache = pil_to_qpixmap(im)
        return self._composite_cache

    def get_selected_layer(self) -> Optional[Layer]:
        idx = self.selected_layer_idx
        if idx is None or not (0 <= idx < len(self.layers)):
            return None
        return self.layers[idx]

    def _selected_text_layer(self) -> Optional[Layer]:
        layer = self.get_selected_layer()
        if layer is not None and layer.kind == "text":
            return layer
        return None

    def _selected_arrow_layer(self) -> Optional[Layer]:
        layer = self.get_selected_layer()
        if layer is not None and layer.kind == "arrow":
            return layer
        return None

    def save_history(self, mark_dirty: bool = True):
        if mark_dirty:
            self.pristine = False
        snapshot = {
            "w": self.canvas_width,
            "h": self.canvas_height,
            "layers": [layer.clone() for layer in self.layers],
            "selected": self.selected_layer_idx,
            "canvas_hint": self.canvas_hint,
        }
        if self.history_index < len(self.history) - 1:
            self.history = self.history[:self.history_index + 1]
        self.history.append(snapshot)
        if len(self.history) > 24:
            self.history.pop(0)
        self.history_index = len(self.history) - 1
        self.update_history_buttons()

    def apply_snapshot(self, snap: Dict[str, Any]):
        old_size = (self.canvas_width, self.canvas_height)
        self.canvas_width = int(snap["w"])
        self.canvas_height = int(snap["h"])
        self.layers = [layer.clone() for layer in snap["layers"]]
        sel = snap.get("selected")
        if sel is not None and not (0 <= sel < len(self.layers)):
            sel = None
        self.selected_layer_idx = sel
        self.canvas_hint = bool(snap.get("canvas_hint", False))
        self.invalidate_composite()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        if (self.canvas_width, self.canvas_height) != old_size:
            self.canvas.fit_to_view()
        self.canvas.update()
        self.update_history_buttons()

    def undo(self):
        if self.history_index > 0:
            self.history_index -= 1
            self.apply_snapshot(self.history[self.history_index])
            self.update_status("Отменено")

    def redo(self):
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.apply_snapshot(self.history[self.history_index])
            self.update_status("Повторено")

    def update_history_buttons(self):
        if hasattr(self, "undo_btn"):
            self.undo_btn.setEnabled(self.history_index > 0)
        if hasattr(self, "redo_btn"):
            self.redo_btn.setEnabled(self.history_index < len(self.history) - 1)

    def update_layer_list(self):
        if not hasattr(self, "layers_list_layout"):
            return
        sb = self.layers_scroll.verticalScrollBar()
        old_pos = sb.value()

        _clear_layout(self.layers_list_layout)

        self.layer_rows = []
        for idx in range(len(self.layers) - 1, -1, -1):
            row = LayerRow(idx, self.layers[idx], idx == self.selected_layer_idx, self.select_layer)
            self.layer_rows.append(row)
            self.layers_list_layout.addWidget(row)

        if not self.layers:
            empty = QLabel("Слоёв пока нет.\nДобавь фото или текст.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: rgba(220,212,255,170); font-size: 12px; padding: 24px 0;")
            self.layers_list_layout.addWidget(empty)

        QTimer.singleShot(0, lambda: sb.setValue(min(old_pos, sb.maximum())))

    def update_layer_selection(self):
        for row in self.layer_rows:
            row.set_selected(row.index == self.selected_layer_idx)
        if hasattr(self, "visibility_btn"):
            layer = self.get_selected_layer()
            if layer is not None and not layer.visible:
                self.visibility_btn.setText("Показать")
            else:
                self.visibility_btn.setText("Скрыть")

    def select_layer(self, idx: Optional[int]):
        if idx is not None and not (0 <= idx < len(self.layers)):
            idx = None
        self.selected_layer_idx = idx
        self.update_layer_selection()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()

    def _scan_dirs(self, dirs) -> List[str]:
        files: List[str] = []
        seen = set()
        for d in dirs:
            if not os.path.isdir(d):
                continue
            try:
                names = sorted(os.listdir(d), key=lambda s: s.lower())
            except OSError:
                continue
            for name in names:
                if not name.lower().endswith(IMAGE_EXTS):
                    continue
                p = os.path.join(d, name)
                if os.path.isfile(p) and p not in seen:
                    seen.add(p)
                    files.append(p)
        return files

    def scan_builtin_assets(self) -> List[str]:
        return self._scan_dirs((ASSETS_DIR,))

    def scan_all_icon_assets(self) -> List[str]:
        return self._scan_dirs((ICONS_DIR,))

    def scan_dark_triad_assets(self) -> List[str]:
        by_stem = {}
        for path in self.scan_all_icon_assets():
            stem = os.path.splitext(os.path.basename(path))[0].lower()
            by_stem[stem] = path
        return [by_stem[s] for s in DARK_TRIAD_ORDER if s in by_stem]

    def scan_icon_assets(self) -> List[str]:
        dark = set(self.scan_dark_triad_assets())
        return [p for p in self.scan_all_icon_assets() if p not in dark]

    def scan_user_asset_files(self) -> List[str]:
        return self._scan_dirs((USER_DIR, HOME_USER_DIR))

    def scan_asset_files(self) -> List[str]:
        return self._scan_dirs((ASSETS_DIR, ICONS_DIR, USER_DIR, HOME_USER_DIR))

    def _section_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("color: #d7ceff; font-size: 11px; font-weight: 800;")
        return lbl

    def refresh_assets(self):
        if not hasattr(self, "assets_list_layout"):
            return
        self.dark_triad_assets = self.scan_dark_triad_assets()
        self.icon_assets = self.scan_icon_assets()
        self.builtin_assets = self.scan_builtin_assets()
        self.user_assets = self.scan_user_asset_files()
        self.assets = (self.dark_triad_assets + self.icon_assets +
                       self.builtin_assets + self.user_assets)

        sb = self.assets_scroll.verticalScrollBar()
        old_pos = sb.value()
        outer = self.assets_list_layout
        _clear_layout(outer)

        if self.dark_triad_assets:
            outer.addWidget(self._section_label("ДАРК ТРИАД"))
            dark_grid = QGridLayout()
            dark_grid.setContentsMargins(0, 0, 0, 0)
            dark_grid.setSpacing(8)
            dark_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
            for i, path in enumerate(self.dark_triad_assets):
                card = self._make_icon_card(path)
                if card is not None:
                    dark_grid.addWidget(card, i // 3, i % 3)
            dark_grid.setColumnStretch(0, 1)
            dark_grid.setColumnStretch(1, 1)
            dark_grid.setColumnStretch(2, 1)
            outer.addLayout(dark_grid)
            outer.addSpacing(4)

        if self.icon_assets:
            outer.addWidget(self._section_label("ИКОНКИ"))
            icons_grid = QGridLayout()
            icons_grid.setContentsMargins(0, 0, 0, 0)
            icons_grid.setSpacing(8)
            icons_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
            for i, path in enumerate(self.icon_assets):
                card = self._make_icon_card(path)
                if card is not None:
                    icons_grid.addWidget(card, i // 3, i % 3)
            icons_grid.setColumnStretch(0, 1)
            icons_grid.setColumnStretch(1, 1)
            icons_grid.setColumnStretch(2, 1)
            outer.addLayout(icons_grid)
            outer.addSpacing(4)

        if self.builtin_assets:
            outer.addWidget(self._section_label("МЕМЫ"))
            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(10)
            grid.setAlignment(Qt.AlignmentFlag.AlignTop)
            for i, path in enumerate(self.builtin_assets):
                card = self._make_asset_card(path)
                if card is not None:
                    grid.addWidget(card, i // 2, i % 2)
            outer.addLayout(grid)
            outer.addSpacing(4)

        outer.addWidget(self._section_label("МОИ АССЕТЫ"))
        user_grid = QGridLayout()
        user_grid.setContentsMargins(0, 0, 0, 0)
        user_grid.setSpacing(10)
        user_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        if not self.user_assets:
            empty = QLabel("Положи свои картинки в папку user_assets\nили нажми «Импорт».")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setWordWrap(True)
            empty.setMinimumHeight(86)
            empty.setStyleSheet("color: rgba(225,218,255,185); font-size: 12px;")
            user_grid.addWidget(empty, 0, 0, 1, 2)
        else:
            for i, path in enumerate(self.user_assets):
                card = self._make_asset_card(path)
                if card is not None:
                    user_grid.addWidget(card, i // 2, i % 2)
        outer.addLayout(user_grid)
        QTimer.singleShot(0, lambda: sb.setValue(min(old_pos, sb.maximum())))

    def _make_asset_card(self, path: str) -> Optional[QToolButton]:
        try:
            thumb = load_thumbnail_pixmap(path, 134, 88)
            if thumb.isNull():
                return None
            tile = QPixmap(134, 88)
            tile.fill(Qt.GlobalColor.transparent)
            tp = QPainter(tile)
            tp.setRenderHint(QPainter.RenderHint.Antialiasing)
            tp.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            tp.drawPixmap((134 - thumb.width()) // 2, (88 - thumb.height()) // 2, thumb)
            tp.end()
            clean = display_asset_name(path)
            fm = QFontMetrics(QFont(get_ui_font_family(), 9, QFont.Weight.Bold))
            short = fm.elidedText(clean, Qt.TextElideMode.ElideRight, 138)

            b = QToolButton()
            b.setObjectName("assetCard")
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setIcon(QIcon(tile))
            b.setIconSize(QSize(134, 88))
            b.setText(short)
            b.setToolTip(clean)
            b.setFixedSize(158, 140)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda checked=False, p=path: self.add_asset_file(p))
            return b
        except Exception:
            return None

    def _make_icon_card(self, path: str) -> Optional[QToolButton]:
        try:
            thumb = load_thumbnail_pixmap(path, 62, 62)
            if thumb.isNull():
                return None
            tile = QPixmap(80, 74)
            tile.fill(Qt.GlobalColor.transparent)
            tp = QPainter(tile)
            tp.setRenderHint(QPainter.RenderHint.Antialiasing)
            tp.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            tp.setPen(Qt.PenStyle.NoPen)
            tp.setBrush(QColor(255, 255, 255, 30))
            tp.drawRoundedRect(QRectF(0, 0, 80, 74), 14, 14)
            x = (80 - thumb.width()) // 2
            y = (74 - thumb.height()) // 2
            tp.drawPixmap(x, y, thumb)
            tp.end()

            clean = display_asset_name(path)
            fm = QFontMetrics(QFont(get_ui_font_family(), 8, QFont.Weight.Bold))
            short = fm.elidedText(clean, Qt.TextElideMode.ElideRight, 94)

            b = QToolButton()
            b.setObjectName("assetCard")
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setIcon(QIcon(tile))
            b.setIconSize(QSize(80, 74))
            b.setText(short)
            b.setToolTip(clean)
            b.setFixedSize(104, 118)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda checked=False, p=path: self.add_asset_file(p))
            return b
        except Exception:
            return None

    def import_assets(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Импорт картинок", os.path.expanduser("~"), IMAGE_FILTER
        )
        if not paths:
            return
        os.makedirs(USER_DIR, exist_ok=True)
        copied = 0
        errors = []
        for src in paths:
            try:
                base = os.path.basename(src)
                stem, ext = os.path.splitext(base)
                dest = os.path.join(USER_DIR, base)
                if os.path.abspath(src) == os.path.abspath(dest):
                    continue
                i = 1
                while os.path.exists(dest):
                    dest = os.path.join(USER_DIR, f"{stem}_{i}{ext}")
                    i += 1
                shutil.copy2(src, dest)
                copied += 1
            except OSError as e:
                errors.append(f"{os.path.basename(src)}: {e}")
        self.refresh_assets()
        if errors:
            QMessageBox.warning(self, "Импорт", "Не удалось скопировать:\n" + "\n".join(errors))
        self.update_status(f"Импортировано картинок: {copied}" if copied else "Ассеты обновлены")

    def add_asset_file(self, path: str):
        try:
            im = load_pil_image(path)
        except Exception as e:
            QMessageBox.warning(self, "Ассеты", f"Не удалось открыть картинку:\n{e}")
            return
        self._add_image_layer(im, display_asset_name(path), max_frac=0.75)

    def _add_image_layer(self, im: Image.Image, name: str, max_frac: float = 0.75):
        max_w = max(32, int(self.canvas_width * max_frac))
        max_h = max(32, int(self.canvas_height * max_frac))
        if im.width > max_w or im.height > max_h:
            im = scale_to_fit(im, max_w, max_h)
        x = (self.canvas_width - im.width) // 2
        y = (self.canvas_height - im.height) // 2
        pct = max(0, min(50, int(self.image_style.get("round_pct", 0))))
        layer = Layer(name, im, int(x), int(y), True, "image", {"round_pct": pct})
        if pct > 0:
            self.apply_image_rounding(layer)
        self.layers.append(layer)
        self.selected_layer_idx = len(self.layers) - 1
        self.canvas_hint = False
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Добавлено: {name} — {im.width}×{im.height}")

    def add_photo_layer(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Добавить фото", os.path.expanduser("~"), IMAGE_FILTER
        )
        if not path:
            return
        try:
            im = load_pil_image(path)
        except Exception as e:
            QMessageBox.warning(self, "Фото", f"Не удалось открыть фото:\n{e}")
            return
        name = os.path.splitext(os.path.basename(path))[0] or "Фото"
        fit = min(self.canvas_width * 0.88 / max(1, im.width),
                  self.canvas_height * 0.88 / max(1, im.height))
        if abs(fit - 1.0) > 0.02:
            nw = max(1, int(round(im.width * fit)))
            nh = max(1, int(round(im.height * fit)))
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        self._add_image_layer(im, name, max_frac=1.0)

    def _confirm_replace(self, text: str) -> bool:
        if self.pristine:
            return True
        res = QMessageBox.question(
            self, "kyzpan", text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return res == QMessageBox.StandardButton.Yes

    def load_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Открыть фото", os.path.expanduser("~"), IMAGE_FILTER
        )
        if not path:
            return
        if not self._confirm_replace("Открыть фото как новый проект?\nТекущие слои будут заменены."):
            return
        self.open_photo_path(path)

    def open_photo_path(self, path: str):
        try:
            im = load_pil_image(path)
        except Exception as e:
            QMessageBox.warning(self, "Открыть фото", f"Не удалось открыть файл:\n{e}")
            return
        if max(im.width, im.height) > 1920:
            factor = 1920.0 / max(im.width, im.height)
            im = im.resize((max(1, int(round(im.width * factor))),
                            max(1, int(round(im.height * factor)))),
                           Image.Resampling.LANCZOS)
        self.canvas_width, self.canvas_height = im.width, im.height
        name = os.path.splitext(os.path.basename(path))[0] or "Фото"
        self.layers = [Layer(name, im, 0, 0, True, "image", {})]
        self.selected_layer_idx = None
        self.canvas_hint = False
        self.pristine = False
        self.history = []
        self.history_index = -1
        self.save_history(mark_dirty=True)
        self.invalidate_composite()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.zoom = 1.0
        self.canvas.pan = QPointF(0.0, 0.0)
        QTimer.singleShot(0, self.canvas.fit_to_view)
        if self.canvas.width() > 60:
            self.canvas.fit_to_view()
        self.canvas.update()
        self.update_status(f"Открыто: {os.path.basename(path)} — {im.width}×{im.height}")

    def new_project(self):
        dlg = CanvasDialog(self, self.canvas_width, self.canvas_height)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        w, h = dlg.get_size()
        if not self._confirm_replace("Создать новый холст?\nТекущие слои будут удалены."):
            return
        self.reset_project(w, h)

    def edit_canvas(self):
        dlg = CanvasDialog(self, self.canvas_width, self.canvas_height, edit_mode=True)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        w, h = dlg.get_size()
        self.resize_canvas(w, h)

    def resize_canvas(self, width: int, height: int):
        width = max(64, int(width))
        height = max(64, int(height))
        if width == self.canvas_width and height == self.canvas_height:
            self.update_status("Размер холста не изменился")
            return
        self.canvas_hint = False
        dx = (width - self.canvas_width) / 2.0
        dy = (height - self.canvas_height) / 2.0
        self.canvas_width, self.canvas_height = width, height
        for layer in self.layers:
            layer.offset_x = int(round(layer.offset_x + dx))
            layer.offset_y = int(round(layer.offset_y + dy))
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.fit_to_view()
        self.canvas.update()
        self.update_status(f"Холст изменён: {width} × {height}")

    def reset_project(self, width: int, height: int):
        self.canvas_width = int(width)
        self.canvas_height = int(height)
        self.layers = [Layer("Фон", Image.new("RGBA", (self.canvas_width, self.canvas_height),
                                                (255, 255, 255, 255)))]
        self.selected_layer_idx = None
        self.canvas_hint = True
        self.pristine = True
        self.history = []
        self.history_index = -1
        self.save_history(mark_dirty=False)
        self.invalidate_composite()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.zoom = 1.0
        self.canvas.pan = QPointF(0.0, 0.0)
        QTimer.singleShot(0, self.canvas.fit_to_view)
        if self.canvas.width() > 60:
            self.canvas.fit_to_view()
        self.canvas.update()
        self.update_status(f"Новый холст: {self.canvas_width} × {self.canvas_height}")

    def _paint_color_button(self, btn: QPushButton, label: str, color):
        qc = QColor(int(color[0]), int(color[1]), int(color[2]))
        bg = qc.name()
        fg = "#101018" if qc.lightness() > 150 else "#ffffff"
        btn.setText(label)
        btn.setStyleSheet(
            f"QPushButton {{ background: {bg}; color: {fg};"
            " border: 2px solid rgba(255,255,255,115); border-radius: 11px;"
            " padding: 8px 6px; font-weight: 800; font-size: 12px; }"
            "QPushButton:hover { border: 2px solid #ff73be; }"
        )

    def update_color_buttons(self):
        if not hasattr(self, "fill_btn"):
            return
        self._paint_color_button(self.fill_btn, "Цвет текста", self.text_style["fill"])
        self._paint_color_button(self.stroke_color_btn, "Обводка", self.text_style["stroke_color"])

    def update_preset_checks(self):
        if not hasattr(self, "preset_buttons"):
            return
        cur_fill = tuple(self.text_style["fill"][:3])
        cur_stroke = tuple(self.text_style["stroke_color"][:3])
        for b, fill, stroke in self.preset_buttons:
            active = (cur_fill == tuple(fill[:3]) and cur_stroke == tuple(stroke[:3]))
            b.setChecked(active)

    def sync_text_controls(self):
        if not hasattr(self, "font_slider"):
            return
        layer = self._selected_text_layer()
        if layer is not None:
            meta = layer.meta
            self.text_style["font_size"] = int(meta.get("font_size", 96))
            self.text_style["stroke"] = int(meta.get("stroke", 6))
            self.text_style["fill"] = tuple(meta.get("fill", (255, 255, 255, 255)))
            self.text_style["stroke_color"] = tuple(meta.get("stroke_color", (230, 0, 0, 255)))
            self.text_style["rotation"] = int(meta.get("rotation", 0)) % 360
            self.text_style["rainbow"] = bool(meta.get("rainbow", False))
        prev = self._syncing_controls
        self._syncing_controls = True
        try:
            fs = int(self.text_style["font_size"])
            sw = int(self.text_style["stroke"])
            rot = int(self.text_style.get("rotation", 0)) % 360
            self.font_slider.setValue(max(24, min(180, fs)))
            self.font_size_val.setText(str(fs))
            self.stroke_slider.setValue(max(0, min(12, sw)))
            self.stroke_val.setText(str(sw))
            self.rotation_slider.setValue(rot)
            self.rotation_val.setText(f"{rot}°")
            self.rainbow_btn.setChecked(bool(self.text_style.get("rainbow", False)))
            self.update_color_buttons()
            self.update_preset_checks()
        finally:
            self._syncing_controls = prev

    def regenerate_text_layer(self, layer: Layer):
        meta = layer.meta
        cx = layer.offset_x + layer.image.width / 2.0
        cy = layer.offset_y + layer.image.height / 2.0
        img = render_text_image(
            str(meta.get("text", "Текст")),
            int(meta.get("font_size", 96)),
            tuple(meta.get("fill", (255, 255, 255, 255))),
            tuple(meta.get("stroke_color", (230, 0, 0, 255))),
            int(meta.get("stroke", 6)),
            bool(meta.get("rainbow", False)),
        )
        rotation = int(meta.get("rotation", 0)) % 360
        if rotation:
            img = img.rotate(-rotation, expand=True, resample=Image.Resampling.BICUBIC)
        if meta.get("flip"):
            img = ImageOps.mirror(img)
        layer.image = img
        layer.offset_x = int(round(cx - img.width / 2.0))
        layer.offset_y = int(round(cy - img.height / 2.0))

    def add_text_layer(self):
        dlg = TextInputDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        text = dlg.value()
        if not text:
            return
        self.add_text_value(text)

    def add_text_value(self, text: str):
        text = text.strip()
        if not text:
            return
        style = self.text_style
        rainbow = bool(style.get("rainbow", False))
        img = render_text_image(
            text, int(style["font_size"]), tuple(style["fill"]),
            tuple(style["stroke_color"]), int(style["stroke"]), rainbow,
        )
        x = int((self.canvas_width - img.width) / 2)
        y = int((self.canvas_height - img.height) / 2)
        first_line = text.splitlines()[0].strip()
        short = first_line if len(first_line) <= 22 else first_line[:22] + "…"
        rotation = int(style.get("rotation", 0)) % 360
        layer = Layer(
            f"Текст: {short}", img, x, y, True, "text",
            {
                "text": text,
                "font_size": int(style["font_size"]),
                "stroke": int(style["stroke"]),
                "fill": tuple(style["fill"]),
                "stroke_color": tuple(style["stroke_color"]),
                "rotation": rotation,
                "rainbow": rainbow,
                "flip": False,
            },
        )
        if rotation:
            self.regenerate_text_layer(layer)
        self.layers.append(layer)
        self.selected_layer_idx = len(self.layers) - 1
        self.canvas_hint = False
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Добавлен текст: {short}")

    def apply_text_preset(self, fill, stroke_color):
        self.text_style["fill"] = tuple(fill)
        self.text_style["stroke_color"] = tuple(stroke_color)
        self.text_style["stroke"] = 6
        self.text_style["rainbow"] = False
        layer = self._selected_text_layer()
        if layer is not None:
            layer.meta["fill"] = tuple(fill)
            layer.meta["stroke_color"] = tuple(stroke_color)
            layer.meta["stroke"] = 6
            layer.meta["rainbow"] = False
            self.regenerate_text_layer(layer)
            self.invalidate_composite()
            self.canvas.update()
            self.save_history()
            self.update_layer_list()
            self.update_status("Стиль текста применён")
        else:
            self.update_status("Стиль выбран для нового текста")
        self.sync_text_controls()

    def _set_text_color(self, key: str, color):
        layer = self._selected_text_layer()
        self.text_style[key] = color
        if layer is not None:
            layer.meta[key] = color
            self.regenerate_text_layer(layer)
            self.invalidate_composite()
            self.canvas.update()
            self.save_history()
            self.update_layer_list()
            self.update_status("Цвет обводки изменён" if key == "stroke_color" else "Цвет текста изменён")
        self.sync_text_controls()

    def choose_fill_color(self):
        cur = self.text_style["fill"]
        initial = QColor(int(cur[0]), int(cur[1]), int(cur[2]))
        qc = QColorDialog.getColor(initial, self, "Цвет текста")
        if qc.isValid():
            self.text_style["rainbow"] = False
            layer = self._selected_text_layer()
            if layer is not None:
                layer.meta["rainbow"] = False
            self._set_text_color("fill", (qc.red(), qc.green(), qc.blue(), 255))

    def on_rainbow_toggled(self, checked: bool):
        if not hasattr(self, "rainbow_btn"):
            return
        self.text_style["rainbow"] = bool(checked)
        if self._syncing_controls or self._building:
            return
        layer = self._selected_text_layer()
        if layer is not None:
            layer.meta["rainbow"] = bool(checked)
            self.regenerate_text_layer(layer)
            self.invalidate_composite()
            self.save_history()
            self.update_layer_list()
            self.canvas.update()
            self.update_status("Радужный текст: " + ("вкл" if checked else "выкл"))
        else:
            self.update_status("Радужный текст выбран для нового текста")

    def choose_stroke_color(self):
        cur = self.text_style["stroke_color"]
        initial = QColor(int(cur[0]), int(cur[1]), int(cur[2]))
        qc = QColorDialog.getColor(initial, self, "Цвет обводки")
        if qc.isValid():
            self._set_text_color("stroke_color", (qc.red(), qc.green(), qc.blue(), 255))

    def on_font_size_changed(self, value: int):
        if not hasattr(self, "font_size_val"):
            return
        self.font_size_val.setText(str(int(value)))
        if self._syncing_controls or self._building:
            return
        self.text_style["font_size"] = int(value)
        layer = self._selected_text_layer()
        if layer is not None:
            layer.meta["font_size"] = int(value)
            self.regenerate_text_layer(layer)
            self.invalidate_composite()
            self.canvas.update()

    def on_text_stroke_changed(self, value: int):
        if not hasattr(self, "stroke_val"):
            return
        self.stroke_val.setText(str(int(value)))
        if self._syncing_controls or self._building:
            return
        self.text_style["stroke"] = int(value)
        layer = self._selected_text_layer()
        if layer is not None:
            layer.meta["stroke"] = int(value)
            self.regenerate_text_layer(layer)
            self.invalidate_composite()
            self.canvas.update()

    def on_text_rotation_changed(self, value: int):
        if not hasattr(self, "rotation_val"):
            return
        angle = int(value) % 360
        self.rotation_val.setText(f"{angle}°")
        if self._syncing_controls or self._building:
            return
        self.text_style["rotation"] = angle
        layer = self._selected_text_layer()
        if layer is not None:
            layer.meta["rotation"] = angle
            self.regenerate_text_layer(layer)
            self.invalidate_composite()
            self.canvas.update()

    def on_text_slider_released(self):
        if self._syncing_controls or self._building:
            return
        layer = self._selected_text_layer()
        if layer is not None:
            self.save_history()
            self.update_layer_list()
            self.update_status(
                f"Текст: размер {layer.meta.get('font_size')}, обводка {layer.meta.get('stroke')}, "
                f"поворот {int(layer.meta.get('rotation', 0)) % 360}°"
            )

    def _selected_shape_layer(self) -> Optional[Layer]:
        layer = self.get_selected_layer()
        if layer is not None and layer.kind == "shape":
            return layer
        return None

    def _paint_shape_color_buttons(self):
        if not hasattr(self, "shape_fill_btn") or not hasattr(self, "shape_outline_btn"):
            return
        fill = self.shape_style.get("fill", DEFAULT_SHAPE_STYLE["fill"])
        outline = self.shape_style.get("outline", DEFAULT_SHAPE_STYLE["outline"])
        self.shape_fill_btn.set_color(fill)
        self.shape_outline_btn.set_color(outline)

    def sync_shape_controls(self):
        if not hasattr(self, "shape_fill_btn"):
            return
        layer = self._selected_shape_layer()
        if layer is not None:
            self.shape_style["fill"] = tuple(layer.meta.get("fill", DEFAULT_SHAPE_STYLE["fill"]))
            self.shape_style["outline"] = tuple(layer.meta.get("outline", DEFAULT_SHAPE_STYLE["outline"]))
            self.shape_style["outline_width"] = int(layer.meta.get(
                "outline_width", DEFAULT_SHAPE_STYLE["outline_width"]))
        self._paint_shape_color_buttons()

    def regenerate_shape_layer(self, layer: Layer):
        meta = layer.meta
        cx = layer.offset_x + layer.image.width / 2.0
        cy = layer.offset_y + layer.image.height / 2.0
        rotation = int(meta.get("rotation", 0)) % 360
        w, h = layer.image.width, layer.image.height
        if rotation % 180 == 90:
            w, h = h, w
        img = render_shape_image(
            str(meta.get("shape", "circle")),
            width=max(16, w),
            height=max(16, h),
            fill=tuple(meta.get("fill", DEFAULT_SHAPE_STYLE["fill"])),
            outline=tuple(meta.get("outline", DEFAULT_SHAPE_STYLE["outline"])),
            outline_width=int(meta.get("outline_width", DEFAULT_SHAPE_STYLE["outline_width"])),
        )
        if rotation:
            img = img.rotate(-rotation, expand=True, resample=Image.Resampling.BICUBIC)
        if meta.get("flip"):
            img = ImageOps.mirror(img)
        layer.image = img
        layer.offset_x = int(round(cx - img.width / 2.0))
        layer.offset_y = int(round(cy - img.height / 2.0))

    def _apply_shape_color(self, key: str, color):
        self.shape_style[key] = color
        layer = self._selected_shape_layer()
        if layer is not None:
            layer.meta[key] = color
            self.regenerate_shape_layer(layer)
            self.invalidate_composite()
            self.save_history()
            self.update_layer_list()
            self.canvas.update()
            self.update_status("Цвет фигуры изменён" if key == "fill" else "Цвет обводки фигуры изменён")
        else:
            self.update_status("Цвет выбран для новых фигур")
        self._paint_shape_color_buttons()

    def choose_shape_fill_color(self):
        layer = self._selected_shape_layer()
        cur = (layer.meta.get("fill", DEFAULT_SHAPE_STYLE["fill"]) if layer is not None
               else self.shape_style.get("fill", DEFAULT_SHAPE_STYLE["fill"]))
        initial = QColor(int(cur[0]), int(cur[1]), int(cur[2]))
        qc = QColorDialog.getColor(initial, self, "Цвет заливки фигуры")
        if qc.isValid():
            self._apply_shape_color("fill", (qc.red(), qc.green(), qc.blue(), 255))

    def choose_shape_outline_color(self):
        layer = self._selected_shape_layer()
        cur = (layer.meta.get("outline", DEFAULT_SHAPE_STYLE["outline"]) if layer is not None
               else self.shape_style.get("outline", DEFAULT_SHAPE_STYLE["outline"]))
        initial = QColor(int(cur[0]), int(cur[1]), int(cur[2]))
        qc = QColorDialog.getColor(initial, self, "Цвет обводки фигуры")
        if qc.isValid():
            self._apply_shape_color("outline", (qc.red(), qc.green(), qc.blue(), 255))

    def add_shape_layer(self, shape: str):
        style = self.shape_style
        img = render_shape_image(
            shape,
            width=520,
            height=520,
            fill=tuple(style.get("fill", DEFAULT_SHAPE_STYLE["fill"])),
            outline=tuple(style.get("outline", DEFAULT_SHAPE_STYLE["outline"])),
            outline_width=int(style.get("outline_width", DEFAULT_SHAPE_STYLE["outline_width"])),
        )
        x = int((self.canvas_width - img.width) / 2)
        y = int((self.canvas_height - img.height) / 2)
        layer = Layer(
            shape_display_name(shape), img, x, y, True, "shape",
            {"shape": shape, "fill": tuple(style.get("fill", DEFAULT_SHAPE_STYLE["fill"])),
             "outline": tuple(style.get("outline", DEFAULT_SHAPE_STYLE["outline"])),
             "outline_width": int(style.get("outline_width", DEFAULT_SHAPE_STYLE["outline_width"])),
             "rotation": 0, "flip": False},
        )
        self.layers.append(layer)
        self.selected_layer_idx = len(self.layers) - 1
        self.canvas_hint = False
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Добавлена фигура: {shape_display_name(shape).lower()}")

    def _selected_image_layer(self) -> Optional[Layer]:
        layer = self.get_selected_layer()
        if layer is not None and layer.kind == "image":
            return layer
        return None

    def apply_image_rounding(self, layer: Layer):
        pct = max(0, min(50, int(layer.meta.get("round_pct", 0))))
        layer.meta["round_pct"] = pct
        src = layer.meta.get("_src_image")
        if src is None:
            src = layer.image.copy()
            layer.meta["_src_image"] = src
        elif src.size != layer.image.size:
            src = src.resize(layer.image.size, Image.Resampling.LANCZOS)
            layer.meta["_src_image"] = src
        if pct <= 0:
            layer.image = src.copy()
            return
        w, h = src.size
        radius = int(round(min(w, h) * pct / 100.0))
        if radius <= 0:
            layer.image = src.copy()
            return
        radius = min(radius, min(w, h) // 2)
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
        alpha = ImageChops.multiply(src.getchannel("A"), mask)
        out = src.copy()
        out.putalpha(alpha)
        layer.image = out

    def sync_image_controls(self):
        if not hasattr(self, "round_slider"):
            return
        layer = self._selected_image_layer()
        if layer is not None:
            self.image_style["round_pct"] = int(layer.meta.get("round_pct", 0))
        pct = max(0, min(50, int(self.image_style.get("round_pct", 0))))
        prev = self._syncing_controls
        self._syncing_controls = True
        try:
            self.round_slider.setValue(pct)
            self.round_val.setText(f"{pct}%")
        finally:
            self._syncing_controls = prev

    def on_round_changed(self, value: int):
        if not hasattr(self, "round_val"):
            return
        pct = max(0, min(50, int(value)))
        self.round_val.setText(f"{pct}%")
        if self._syncing_controls or self._building:
            return
        self.image_style["round_pct"] = pct
        layer = self._selected_image_layer()
        if layer is not None:
            layer.meta["round_pct"] = pct
            self.apply_image_rounding(layer)
            self.invalidate_composite()
            self.canvas.update()
            self.update_status(f"Скругление фото: {pct}%")
        else:
            self.update_status("Скругление выбрано для новых фото")

    def on_round_slider_released(self):
        if self._syncing_controls or self._building:
            return
        layer = self._selected_image_layer()
        if layer is not None:
            self.save_history()
            self.update_layer_list()
            self.update_status(f"Скругление фото: {int(layer.meta.get('round_pct', 0))}%")

    def _selected_laser_layer(self) -> Optional[Layer]:
        layer = self.get_selected_layer()
        if layer is not None and layer.kind == "laser":
            return layer
        return None

    def sync_laser_controls(self):
        if not hasattr(self, "laser_size_slider"):
            return
        layer = self._selected_laser_layer()
        if layer is not None:
            self.laser_style["size"] = int(layer.meta.get("size", DEFAULT_LASER_STYLE["size"]))
            self.laser_style["angle"] = int(layer.meta.get("angle", 0)) % 360
            self.laser_style["opacity"] = int(layer.meta.get("opacity", DEFAULT_LASER_STYLE["opacity"]))
        size = max(80, min(1200, int(self.laser_style.get("size", DEFAULT_LASER_STYLE["size"]))))
        angle = int(self.laser_style.get("angle", DEFAULT_LASER_STYLE["angle"])) % 360
        opacity = max(15, min(100, int(self.laser_style.get("opacity", DEFAULT_LASER_STYLE["opacity"]))))
        prev = self._syncing_controls
        self._syncing_controls = True
        try:
            self.laser_size_slider.setValue(size)
            self.laser_size_val.setText(f"{size} px")
            self.laser_angle_slider.setValue(angle)
            self.laser_angle_val.setText(f"{angle}°")
            self.laser_opacity_slider.setValue(opacity)
            self.laser_opacity_val.setText(f"{opacity}%")
        finally:
            self._syncing_controls = prev

    def start_laser_placement(self):
        self._placing_laser = True
        self.canvas.setCursor(Qt.CursorShape.CrossCursor)
        self.canvas.setFocus()
        self.update_status("Кликни по холсту — поставь лазерный блик (Esc — отмена)")

    def cancel_laser_placement(self):
        if not self._placing_laser:
            return
        self._placing_laser = False
        self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        self.update_status("Добавление блика отменено")

    def place_laser_at_canvas(self, cx: float, cy: float):
        size = max(80, min(1200, int(self.laser_style.get("size", DEFAULT_LASER_STYLE["size"]))))
        angle = int(self.laser_style.get("angle", DEFAULT_LASER_STYLE["angle"])) % 360
        opacity = max(15, min(100, int(self.laser_style.get("opacity", DEFAULT_LASER_STYLE["opacity"]))))
        img = render_laser_flare(size, angle, opacity, False)
        x = int(round(cx - img.width / 2.0))
        y = int(round(cy - img.height / 2.0))
        layer = Layer(
            "Лазерный блик", img, x, y, True, "laser",
            {"size": size, "angle": angle, "opacity": opacity, "flip": False},
        )
        self._placing_laser = False
        self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        self.layers.append(layer)
        self.selected_layer_idx = len(self.layers) - 1
        self.canvas_hint = False
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Лазерный блик добавлен: {size} px, {angle}°, {opacity}%")

    def regenerate_laser_layer(self, layer: Layer):
        meta = layer.meta
        cx = layer.offset_x + layer.image.width / 2.0
        cy = layer.offset_y + layer.image.height / 2.0
        img = render_laser_flare(
            int(meta.get("size", DEFAULT_LASER_STYLE["size"])),
            int(meta.get("angle", 0)) % 360,
            int(meta.get("opacity", 100)),
            bool(meta.get("flip", False)),
        )
        layer.image = img
        layer.offset_x = int(round(cx - img.width / 2.0))
        layer.offset_y = int(round(cy - img.height / 2.0))

    def on_laser_size_changed(self, value: int):
        if not hasattr(self, "laser_size_val"):
            return
        size = max(80, min(1200, int(value)))
        self.laser_size_val.setText(f"{size} px")
        if self._syncing_controls or self._building:
            return
        self.laser_style["size"] = size
        layer = self._selected_laser_layer()
        if layer is not None and int(layer.meta.get("size", 0)) != size:
            layer.meta["size"] = size
            self.regenerate_laser_layer(layer)
            self.invalidate_composite()
            self.canvas.update()

    def on_laser_angle_changed(self, value: int):
        if not hasattr(self, "laser_angle_val"):
            return
        angle = int(value) % 360
        self.laser_angle_val.setText(f"{angle}°")
        if self._syncing_controls or self._building:
            return
        self.laser_style["angle"] = angle
        layer = self._selected_laser_layer()
        if layer is not None and int(layer.meta.get("angle", 0)) % 360 != angle:
            layer.meta["angle"] = angle
            self.regenerate_laser_layer(layer)
            self.invalidate_composite()
            self.canvas.update()

    def on_laser_opacity_changed(self, value: int):
        if not hasattr(self, "laser_opacity_val"):
            return
        opacity = max(15, min(100, int(value)))
        self.laser_opacity_val.setText(f"{opacity}%")
        if self._syncing_controls or self._building:
            return
        self.laser_style["opacity"] = opacity
        layer = self._selected_laser_layer()
        if layer is not None and int(layer.meta.get("opacity", 0)) != opacity:
            layer.meta["opacity"] = opacity
            self.regenerate_laser_layer(layer)
            self.invalidate_composite()
            self.canvas.update()

    def on_laser_slider_released(self):
        if self._syncing_controls or self._building:
            return
        layer = self._selected_laser_layer()
        if layer is not None:
            self.save_history()
            self.update_layer_list()
            self.update_status(
                f"Лазер: {int(layer.meta.get('size', 420))} px, "
                f"{int(layer.meta.get('angle', 0)) % 360}°, "
                f"{int(layer.meta.get('opacity', 100))}%"
            )

    def _selected_effect_layer(self) -> Optional[Layer]:
        layer = self.get_selected_layer()
        if layer is not None and layer.kind in ("lightning", "fire"):
            return layer
        return None

    def add_effect_layer(self, kind: str):
        if kind == "lightning":
            style = self.lightning_style
            name = "Молния"
        else:
            style = self.fire_style
            name = "Огонь"
        size = max(80, min(1400, int(style.get("size", 480))))
        opacity = max(15, min(100, int(style.get("opacity", 100))))
        img = render_effect_image(kind, size, opacity, False)
        x = int((self.canvas_width - img.width) / 2)
        y = int((self.canvas_height - img.height) / 2)
        layer = Layer(name, img, x, y, True, kind, {"size": size, "opacity": opacity, "flip": False})
        self.layers.append(layer)
        self.selected_layer_idx = len(self.layers) - 1
        self.canvas_hint = False
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls(); self.sync_arrow_controls(); self.sync_shape_controls(); self.sync_image_controls(); self.sync_laser_controls(); self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Добавлен эффект: {name.lower()}")

    def regenerate_effect_layer(self, layer: Layer):
        meta = layer.meta
        cx = layer.offset_x + layer.image.width / 2.0
        cy = layer.offset_y + layer.image.height / 2.0
        img = render_effect_image(str(layer.kind), int(meta.get("size", 480)), int(meta.get("opacity", 100)), bool(meta.get("flip", False)))
        layer.image = img
        layer.offset_x = int(round(cx - img.width / 2.0))
        layer.offset_y = int(round(cy - img.height / 2.0))

    def sync_effect_controls(self):
        layer = self._selected_effect_layer()
        if not hasattr(self, "lightning_size_slider"):
            return
        prev = self._syncing_controls
        self._syncing_controls = True
        try:
            if layer is not None and layer.kind == "lightning":
                self.lightning_style["size"] = int(layer.meta.get("size", 480))
                self.lightning_style["opacity"] = int(layer.meta.get("opacity", 100))
            if layer is not None and layer.kind == "fire":
                self.fire_style["size"] = int(layer.meta.get("size", 480))
                self.fire_style["opacity"] = int(layer.meta.get("opacity", 100))
            ls = max(120, min(1400, int(self.lightning_style.get("size", 480))))
            lo = max(15, min(100, int(self.lightning_style.get("opacity", 100))))
            fs = max(120, min(1400, int(self.fire_style.get("size", 480))))
            fo = max(15, min(100, int(self.fire_style.get("opacity", 100))))
            self.lightning_size_slider.setValue(ls); self.lightning_size_val.setText(str(ls))
            self.lightning_opacity_slider.setValue(lo); self.lightning_opacity_val.setText(f"{lo}%")
            self.fire_size_slider.setValue(fs); self.fire_size_val.setText(str(fs))
            self.fire_opacity_slider.setValue(fo); self.fire_opacity_val.setText(f"{fo}%")
        finally:
            self._syncing_controls = prev

    def on_lightning_size_changed(self, value: int):
        if not hasattr(self, "lightning_size_val"): return
        value = max(120, min(1400, int(value)))
        self.lightning_size_val.setText(str(value))
        if self._syncing_controls or self._building: return
        self.lightning_style["size"] = value
        layer = self._selected_effect_layer()
        if layer is not None and layer.kind == "lightning":
            layer.meta["size"] = value
            self.regenerate_effect_layer(layer); self.invalidate_composite(); self.canvas.update()

    def on_lightning_opacity_changed(self, value: int):
        if not hasattr(self, "lightning_opacity_val"): return
        value = max(15, min(100, int(value)))
        self.lightning_opacity_val.setText(f"{value}%")
        if self._syncing_controls or self._building: return
        self.lightning_style["opacity"] = value
        layer = self._selected_effect_layer()
        if layer is not None and layer.kind == "lightning":
            layer.meta["opacity"] = value
            self.regenerate_effect_layer(layer); self.invalidate_composite(); self.canvas.update()

    def on_fire_size_changed(self, value: int):
        if not hasattr(self, "fire_size_val"): return
        value = max(120, min(1400, int(value)))
        self.fire_size_val.setText(str(value))
        if self._syncing_controls or self._building: return
        self.fire_style["size"] = value
        layer = self._selected_effect_layer()
        if layer is not None and layer.kind == "fire":
            layer.meta["size"] = value
            self.regenerate_effect_layer(layer); self.invalidate_composite(); self.canvas.update()

    def on_fire_opacity_changed(self, value: int):
        if not hasattr(self, "fire_opacity_val"): return
        value = max(15, min(100, int(value)))
        self.fire_opacity_val.setText(f"{value}%")
        if self._syncing_controls or self._building: return
        self.fire_style["opacity"] = value
        layer = self._selected_effect_layer()
        if layer is not None and layer.kind == "fire":
            layer.meta["opacity"] = value
            self.regenerate_effect_layer(layer); self.invalidate_composite(); self.canvas.update()

    def on_effect_slider_released(self):
        if self._syncing_controls or self._building: return
        layer = self._selected_effect_layer()
        if layer is not None:
            self.save_history(); self.update_layer_list()
            self.update_status(f"Эффект: {layer.name.lower()}")

    def sync_arrow_controls(self):
        if not hasattr(self, "arrow_slider"):
            return
        layer = self._selected_arrow_layer()
        if layer is not None:
            self.arrow_style["style"] = layer.meta.get("style", "straight")
            self.arrow_style["angle"] = int(layer.meta.get("angle", 0)) % 360
            self.arrow_style["outline"] = bool(layer.meta.get("outline", True))
        style = self.arrow_style.get("style", "straight")
        angle = int(self.arrow_style.get("angle", 0)) % 360
        prev = self._syncing_controls
        self._syncing_controls = True
        try:
            if style == "curved":
                self.arrow_curved_btn.setChecked(True)
            else:
                self.arrow_straight_btn.setChecked(True)
            self.arrow_slider.setValue(int(round(angle / 15.0)) % 24)
            self.arrow_angle_lbl.setText(f"{angle}°")
            self.arrow_outline_cb.setChecked(bool(self.arrow_style.get("outline", True)))
        finally:
            self._syncing_controls = prev

    def regenerate_arrow_layer(self, layer: Layer):
        meta = layer.meta
        cx = layer.offset_x + layer.image.width / 2.0
        cy = layer.offset_y + layer.image.height / 2.0
        img = _arrow_sheet(
            str(meta.get("style", "straight")),
            int(meta.get("angle", 0)) % 360,
            bool(meta.get("flip", False)),
            bool(meta.get("outline", True)),
        )
        scale = max(0.05, float(meta.get("scale", 1.0)))
        if abs(scale - 1.0) > 0.01:
            nw = max(8, int(round(img.width * scale)))
            nh = max(8, int(round(img.height * scale)))
            img = img.resize((nw, nh), Image.Resampling.LANCZOS)
        layer.image = img
        layer.offset_x = int(round(cx - img.width / 2.0))
        layer.offset_y = int(round(cy - img.height / 2.0))

    def add_arrow_layer(self):
        style = self.arrow_style.get("style", "straight")
        angle = int(self.arrow_style.get("angle", 0)) % 360
        outline = bool(self.arrow_style.get("outline", True))
        img = render_arrow_image(style, angle, False, 1.0, outline)
        x = int((self.canvas_width - img.width) / 2)
        y = int((self.canvas_height - img.height) / 2)
        layer = Layer(
            "Стрелка", img, x, y, True, "arrow",
            {"style": style, "angle": angle, "flip": False, "scale": 1.0, "outline": outline},
        )
        self.layers.append(layer)
        self.selected_layer_idx = len(self.layers) - 1
        self.canvas_hint = False
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        label = "закруглённая" if style == "curved" else "прямая"
        self.update_status(f"Добавлена стрелка: {label}, {angle}°")

    def on_arrow_style_changed(self, style: str):
        if self._syncing_controls or self._building:
            return
        self.arrow_style["style"] = style
        layer = self._selected_arrow_layer()
        if layer is not None:
            if layer.meta.get("style") == style:
                return
            layer.meta["style"] = style
            self.regenerate_arrow_layer(layer)
            self.invalidate_composite()
            self.save_history()
            self.update_layer_list()
            self.canvas.update()
            label = "закруглённая" if style == "curved" else "прямая"
            self.update_status(f"Стрелка: {label}")

    def on_arrow_angle_changed(self, value: int):
        if not hasattr(self, "arrow_angle_lbl"):
            return
        angle = (int(value) * 15) % 360
        self.arrow_angle_lbl.setText(f"{angle}°")
        if self._syncing_controls or self._building:
            return
        self.arrow_style["angle"] = angle
        layer = self._selected_arrow_layer()
        if layer is not None and int(layer.meta.get("angle", 0)) % 360 != angle:
            layer.meta["angle"] = angle
            self.regenerate_arrow_layer(layer)
            self.invalidate_composite()
            self.canvas.update()

    def on_arrow_outline_toggled(self, checked: bool):
        if not hasattr(self, "arrow_outline_cb"):
            return
        self.arrow_style["outline"] = bool(checked)
        if self._syncing_controls or self._building:
            return
        layer = self._selected_arrow_layer()
        if layer is not None:
            layer.meta["outline"] = bool(checked)
            self.regenerate_arrow_layer(layer)
            self.invalidate_composite()
            self.save_history()
            self.update_layer_list()
            self.canvas.update()
            self.update_status("Обводка стрелки: " + ("вкл" if checked else "выкл"))

    def on_arrow_slider_released(self):
        if self._syncing_controls or self._building:
            return
        layer = self._selected_arrow_layer()
        if layer is not None:
            self.save_history()
            self.update_layer_list()
            label = "закруглённая" if layer.meta.get("style") == "curved" else "прямая"
            self.update_status(f"Стрелка: {label}, {int(layer.meta.get('angle', 0)) % 360}°")

    def populate_canvas_menu(self, menu: QMenu):
        menu.addAction("Добавить фото...", self.add_photo_layer)
        menu.addAction("Добавить текст...", self.add_text_layer)
        menu.addAction("Лазерный блик", self.start_laser_placement)
        menu.addSeparator()
        menu.addAction("Вписать холст в окно", self.canvas.fit_to_view)

    def populate_layer_menu(self, menu: QMenu, idx: int):
        if not (0 <= idx < len(self.layers)):
            return
        layer = self.layers[idx]
        if layer.kind == "text":
            menu.addAction("Изменить текст...", lambda l=layer: self.edit_text_layer(l))
            act = menu.addAction("Радужная заливка")
            act.setCheckable(True)
            act.setChecked(bool(layer.meta.get("rainbow", False)))
            act.triggered.connect(
                lambda checked=False, l=layer: self.set_text_layer_rainbow(l, bool(checked)))
            menu.addSeparator()
        elif layer.kind == "arrow":
            act = menu.addAction("Закруглённая")
            act.setCheckable(True)
            act.setChecked(str(layer.meta.get("style", "straight")) == "curved")
            act.triggered.connect(
                lambda checked=False, l=layer: self.set_arrow_layer_style(
                    l, "curved" if checked else "straight"))
            menu.addSeparator()
        elif layer.kind == "shape":
            pass
        elif layer.kind == "laser":
            pass

        flip_label = "Отразить (сменить направление)" if layer.kind == "arrow" else "Отразить"
        menu.addAction(flip_label, self.flip_selected_layer)
        menu.addAction("Повернуть на 90°", self.rotate_selected_layer)
        if layer.kind == "image":
            menu.addAction("На весь холст", self.stretch_selected_layer)
        menu.addAction("Дублировать", self.copy_selected_layer)
        menu.addAction("Скрыть" if layer.visible else "Показать",
                       self.toggle_selected_visibility)
        menu.addSeparator()
        menu.addAction("Удалить", self.delete_layer)

    def edit_text_layer(self, layer: Layer):
        dlg = TextInputDialog(self, str(layer.meta.get("text", "")))
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        text = dlg.value()
        if not text:
            return
        layer.meta["text"] = text
        first_line = text.splitlines()[0].strip()
        short = first_line if len(first_line) <= 22 else first_line[:22] + "…"
        layer.name = f"Текст: {short}"
        self.regenerate_text_layer(layer)
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.canvas.update()
        self.update_status("Текст изменён")

    def set_text_layer_rainbow(self, layer: Layer, checked: bool):
        if bool(layer.meta.get("rainbow", False)) == bool(checked):
            return
        layer.meta["rainbow"] = bool(checked)
        self.regenerate_text_layer(layer)
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.canvas.update()
        self.update_status("Радужный текст: " + ("вкл" if checked else "выкл"))

    def set_arrow_layer_style(self, layer: Layer, style: str):
        if str(layer.meta.get("style", "straight")) == style:
            return
        layer.meta["style"] = style
        self.regenerate_arrow_layer(layer)
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_arrow_controls()
        self.canvas.update()
        label = "закруглённая" if style == "curved" else "прямая"
        self.update_status(f"Стрелка: {label}")

    def _require_layer(self) -> Optional[Layer]:
        layer = self.get_selected_layer()
        if layer is None:
            self.update_status("Сначала выбери слой")
        return layer

    def move_layer_up(self, checked=False):
        idx = self.selected_layer_idx
        if idx is None or not (0 <= idx < len(self.layers)):
            self.update_status("Сначала выбери слой")
            return
        if idx + 1 >= len(self.layers):
            self.update_status("Слой уже наверху")
            return
        self.layers[idx], self.layers[idx + 1] = self.layers[idx + 1], self.layers[idx]
        self.selected_layer_idx = idx + 1
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status("Слой поднят выше")

    def move_layer_down(self, checked=False):
        idx = self.selected_layer_idx
        if idx is None or not (0 <= idx < len(self.layers)):
            self.update_status("Сначала выбери слой")
            return
        if idx - 1 < 0:
            self.update_status("Слой уже внизу")
            return
        self.layers[idx], self.layers[idx - 1] = self.layers[idx - 1], self.layers[idx]
        self.selected_layer_idx = idx - 1
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status("Слой опущен ниже")

    def copy_selected_layer(self, checked=False):
        idx = self.selected_layer_idx
        if idx is None or not (0 <= idx < len(self.layers)):
            self.update_status("Сначала выбери слой")
            return
        src = self.layers[idx]
        cl = src.clone()
        cl.name = src.name + " копия"
        cl.offset_x += 24
        cl.offset_y += 24
        self.layers.insert(idx + 1, cl)
        self.selected_layer_idx = idx + 1
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Создана копия: {src.name}")

    def delete_layer(self, checked=False):
        idx = self.selected_layer_idx
        if idx is None or not (0 <= idx < len(self.layers)):
            self.update_status("Сначала выбери слой")
            return
        name = self.layers[idx].name
        del self.layers[idx]
        if self.layers:
            self.selected_layer_idx = min(idx, len(self.layers) - 1)
        else:
            self.selected_layer_idx = None
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Удалён слой: {name}")

    def rotate_selected_layer(self, checked=False):
        layer = self._require_layer()
        if layer is None:
            return
        if layer.kind == "arrow":
            layer.meta["angle"] = (int(layer.meta.get("angle", 0)) + 90) % 360
            self.regenerate_arrow_layer(layer)
        elif layer.kind == "text":
            layer.meta["rotation"] = (int(layer.meta.get("rotation", 0)) + 90) % 360
            self.regenerate_text_layer(layer)
        elif layer.kind == "shape":
            layer.meta["rotation"] = (int(layer.meta.get("rotation", 0)) + 90) % 360
            self.regenerate_shape_layer(layer)
        elif layer.kind == "laser":
            layer.meta["angle"] = (int(layer.meta.get("angle", 0)) + 90) % 360
            self.regenerate_laser_layer(layer)
        else:
            cx = layer.offset_x + layer.image.width / 2.0
            cy = layer.offset_y + layer.image.height / 2.0
            layer.image = layer.image.rotate(-90, expand=True)
            if layer.meta.get("_src_image") is not None:
                layer.meta["_src_image"] = layer.meta["_src_image"].rotate(-90, expand=True)
            layer.offset_x = int(round(cx - layer.image.width / 2.0))
            layer.offset_y = int(round(cy - layer.image.height / 2.0))
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Повёрнут слой: {layer.name}")

    def flip_selected_layer(self, checked=False):
        layer = self._require_layer()
        if layer is None:
            return
        if layer.kind == "arrow":
            layer.meta["flip"] = not bool(layer.meta.get("flip", False))
            self.regenerate_arrow_layer(layer)
        elif layer.kind == "text":
            layer.meta["flip"] = not bool(layer.meta.get("flip", False))
            self.regenerate_text_layer(layer)
        elif layer.kind == "shape":
            layer.meta["flip"] = not bool(layer.meta.get("flip", False))
            self.regenerate_shape_layer(layer)
        elif layer.kind == "laser":
            layer.meta["flip"] = not bool(layer.meta.get("flip", False))
            self.regenerate_laser_layer(layer)
        else:
            layer.image = ImageOps.mirror(layer.image)
            if layer.meta.get("_src_image") is not None:
                layer.meta["_src_image"] = ImageOps.mirror(layer.meta["_src_image"])
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Отражён слой: {layer.name}")

    def stretch_selected_layer(self, checked=False):
        layer = self._require_layer()
        if layer is None:
            return
        src = layer.meta.get("_src_image") if layer.kind == "image" else None
        pct = max(0, min(50, int(layer.meta.get("round_pct", 0)))) if src is not None else 0
        if src is not None:
            base = src.resize((self.canvas_width, self.canvas_height), Image.Resampling.LANCZOS)
            layer.image = base.copy()
            layer.offset_x = 0
            layer.offset_y = 0
            layer.kind = "image"
            layer.meta = {"round_pct": pct, "_src_image": base.copy()}
            if pct > 0:
                self.apply_image_rounding(layer)
        else:
            layer.image = layer.image.resize((self.canvas_width, self.canvas_height),
                                             Image.Resampling.LANCZOS)
            layer.offset_x = 0
            layer.offset_y = 0
            layer.kind = "image"
            layer.meta = {}
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(f"Растянуто на весь холст: {layer.name}")

    def toggle_selected_visibility(self, checked=False):
        layer = self._require_layer()
        if layer is None:
            return
        layer.visible = not layer.visible
        self.invalidate_composite()
        self.save_history()
        self.update_layer_list()
        self.sync_text_controls()
        self.sync_arrow_controls()
        self.sync_shape_controls()
        self.sync_image_controls()
        self.sync_laser_controls()
        self.sync_effect_controls()
        self.canvas.update()
        self.update_status(("Слой скрыт: " if not layer.visible else "Слой показан: ") + layer.name)

    def export_image(self):
        default_path = os.path.join(os.path.expanduser("~"), "kyzpan.png")
        path, selected = QFileDialog.getSaveFileName(
            self, "Сохранить изображение", default_path,
            "PNG (*.png);;JPG (*.jpg *.jpeg);;WebP (*.webp)",
        )
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            if "JPG" in selected:
                ext = ".jpg"
            elif "WebP" in selected:
                ext = ".webp"
            else:
                ext = ".png"
            path += ext
        self.export_to_path(path)

    def export_to_path(self, path: str) -> bool:
        try:
            ext = os.path.splitext(path)[1].lower()
            im = composite_layers(self.layers, self.canvas_width, self.canvas_height)
            if ext in (".jpg", ".jpeg"):
                im.convert("RGB").save(path, "JPEG", quality=95)
            elif ext == ".webp":
                im.convert("RGB").save(path, "WEBP", quality=95)
            else:
                im.save(path, "PNG")
        except Exception as e:
            QMessageBox.warning(self, "Сохранить", f"Не удалось сохранить файл:\n{e}")
            return False
        self.update_status(f"Сохранено: {path}")
        return True

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("kyzpan")
    app.setApplicationDisplayName("kyzpan")

    pal = app.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor("#17142e"))
    pal.setColor(QPalette.ColorRole.WindowText, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.Base, QColor("#221d44"))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor("#2a2452"))
    pal.setColor(QPalette.ColorRole.Text, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.Button, QColor("#2a2452"))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.Highlight, QColor("#9f77ff"))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    app.setPalette(pal)

    family = get_ui_font_family()
    app.setFont(QFont(family, 10))
    app.setStyleSheet(GLOBAL_QSS)

    win = MainWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
