#!/usr/bin/env python3
"""
QR Code Generator v3 - Enhanced
Rounded modules, gradients, frames, CSV batch, dynamic QR support
Run: python qr_generator_v3.py
"""

import qrcode
from qrcode.constants import ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q, ERROR_CORRECT_H
import sys
import os
import csv
import re
import json
from typing import Optional, Tuple, Dict, List
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SAVE_DIR = Path.home() / "qr_codes"
SAVE_DIR.mkdir(exist_ok=True)

ERROR_LEVELS = {
    "L": ERROR_CORRECT_L,
    "M": ERROR_CORRECT_M,
    "Q": ERROR_CORRECT_Q,
    "H": ERROR_CORRECT_H
}

PRESETS = {
    "classic": {"fill": "black", "back": "white", "style": "square"},
    "inverted": {"fill": "white", "back": "black", "style": "square"},
    "ocean": {"fill": "#0066CC", "back": "#E6F3FF", "style": "rounded"},
    "sunset": {"fill": "#FF4500", "back": "#FFF5E6", "style": "rounded"},
    "forest": {"fill": "#228B22", "back": "#F0FFF0", "style": "dots"},
    "neon": {"fill": "#39FF14", "back": "#000000", "style": "rounded"}
}

class QRGeneratorError(Exception):
    pass

def hex_to_rgb(color: str) -> Tuple[int, int, int]:
    """Convert hex or name to RGB tuple"""
    color = color.strip()
    if color.startswith("#"):
        color = color[1:]
        if len(color) == 3:
            color = "".join(c*2 for c in color)
        return tuple(int(color[i:i+2], 16) for i in (0, 2, 4))

    # Named colors via PIL
    try:
        from PIL import ImageColor
        return ImageColor.getrgb(color)
    except Exception:
        return (0, 0, 0)

def make_qr(data: str, error_correction: str = "M", box_size: int = 10, border: int = 4) -> qrcode.QRCode:
    """Create QR code object"""
    if not data.strip():
        raise QRGeneratorError("Data cannot be empty")
    ec_level = ERROR_LEVELS.get(error_correction.upper(), ERROR_CORRECT_M)
    qr = qrcode.QRCode(
        version=None,
        error_correction=ec_level,
        box_size=box_size,
        border=border
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr

def draw_rounded_module(draw: ImageDraw.ImageDraw, x: int, y: int, size: int, fill: tuple):
    """Draw single rounded square module"""
    radius = size // 4
    draw.rounded_rectangle([x, y, x+size, y+size], radius=radius, fill=fill)

def draw_dot_module(draw: ImageDraw.ImageDraw, x: int, y: int, size: int, fill: tuple):
    """Draw circular dot module"""
    draw.ellipse([x, y, x+size, y+size], fill=fill)

def render_custom_style(qr: qrcode.QRCode, fill_color: str, back_color: str,
                       style: str = "square", box_size: int = 10) -> Image.Image:
    """Render QR with custom module styles: square, rounded, dots"""
    fill_rgb = hex_to_rgb(fill_color)
    back_rgb = hex_to_rgb(back_color)

    matrix = qr.get_matrix()
    size = len(matrix)
    img_size = (size + qr.border * 2) * box_size

    img = Image.new("RGBA", (img_size, img_size), back_rgb + (255,))
    draw = ImageDraw.Draw(img)

    offset = qr.border * box_size

    for r in range(size):
        for c in range(size):
            if matrix[r][c]:
                x = offset + c * box_size
                y = offset + r * box_size
                if style == "rounded":
                    draw_rounded_module(draw, x, y, box_size, fill_rgb)
                elif style == "dots":
                    draw_dot_module(draw, x, y, box_size, fill_rgb)
                else: # square
                    draw.rectangle([x, y, x+box_size, y+box_size], fill=fill_rgb)

    return img

def add_gradient(img: Image.Image, start_color: str, end_color: str) -> Image.Image:
    """Apply vertical gradient to QR modules"""
    start_rgb = hex_to_rgb(start_color)
    end_rgb = hex_to_rgb(end_color)
    width, height = img.size

    # Create gradient overlay
    gradient = Image.new("RGB", (1, height))
    for y in range(height):
        ratio = y / height
        r = int(start_rgb[0] * (1-ratio) + end_rgb[0] * ratio)
        g = int(start_rgb[1] * (1-ratio) + end_rgb[1] * ratio)
        b = int(start_rgb[2] * (1-ratio) + end_rgb[2] * ratio)
        gradient.putpixel((0, y), (r, g, b))
    gradient = gradient.resize((width, height))

    # Composite: keep white/transparent background, apply gradient to dark pixels
    img_rgb = img.convert("RGB")
    pixels = img_rgb.load()
    grad_pixels = gradient.load()

    for y in range(height):
        for x in range(width):
            # If pixel is dark, replace with gradient
            if sum(pixels[x, y]) < 384: # threshold for dark
                pixels[x, y] = grad_pixels[x, y]

    return img_rgb.convert("RGBA")

def add_frame(img: Image.Image, text: str = "", frame_color: str = "#000000") -> Image.Image:
    """Add frame with optional text label below QR"""
    qr_w, qr_h = img.size
    frame_padding = 40
    text_height = 60 if text else 0

    new_w = qr_w + frame_padding * 2
    new_h = qr_h + frame_padding * 2 + text_height

    frame_rgb = hex_to_rgb(frame_color)
    canvas = Image.new("RGBA", (new_w, new_h), frame_rgb + (255,))
    canvas.paste(img, (frame_padding, frame_padding))

    if text:
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_x = (new_w - text_w) // 2
        text_y = qr_h + frame_padding + 10
        draw.text((text_x, text_y), text, fill=(255, 255, 255), font=font)

    return canvas

def add_logo(img: Image.Image, logo_path: str) -> Image.Image:
    """Add centered logo with white background"""
    logo_path = Path(logo_path)
    if not logo_path.exists():
        raise QRGeneratorError(f"Logo not found: {logo_path}")

    logo = Image.open(logo_path).convert("RGBA")
    qr_w, qr_h = img.size
    logo_max = qr_w // 5 # 20% of QR
    logo.thumbnail((logo_max, logo_max), Image.Resampling.LANCZOS)

    # White rounded background
    bg_size = logo.width + 30
    bg = Image.new("RGBA", (bg_size, bg_size), (255, 255, 255, 255))
    mask = Image.new("L", (bg_size, bg_size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, bg_size, bg_size], radius=15, fill=255)

    bg_pos = ((qr_w - bg_size) // 2, (qr_h - bg_size) // 2)
    img.paste(bg, bg_pos, mask)

    logo_pos = ((qr_w - logo.width) // 2, (qr_h - logo.height) // 2)
    img.paste(logo, logo_pos, logo)
    return img

def save_qr_png(img: Image.Image, filename: str) -> Path:
    """Save image"""
    filepath = SAVE_DIR / f"{filename}.png"
    img.save(filepath, "PNG")
    return filepath

def save_qr_svg(qr: qrcode.QRCode, filename: str) -> Path:
    """Save as SVG"""
    try:
        import qrcode.image.svg
        factory = qrcode.image.svg.SvgPathImage
        img = qr.make_image(image_factory=factory)
        filepath = SAVE_DIR / f"{filename}.svg"
        with open(filepath, 'wb') as f:
            img.save(f)
        return filepath
    except ImportError:
        raise QRGeneratorError("SVG needs: pip install qrcode[svg]")

def wifi_qr_string(ssid: str, password: str, security: str = "WPA", hidden: bool = False) -> str:
    """WiFi QR format"""
    security = security.upper()
    if security not in ("WPA", "WEP", "NOPASS"):
        security = "WPA"
    def esc(s): return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace('"', '\\"').replace(":", "\\:")
    parts = [f"T:{security}", f"S:{esc(ssid)}"]
    if security!= "NOPASS":
        parts.append(f"P:{esc(password)}")
    if hidden:
        parts.append("H:true")
    return "WIFI:" + ";".join(parts) + ";;"

def vcard_qr_string(name: str, phone: str = "", email: str = "", org: str = "", url: str = "") -> str:
    """vCard format"""
    lines = ["BEGIN:VCARD", "VERSION:3.0", f"FN:{name}"]
    if phone: lines.append(f"TEL:{phone}")
    if email: lines.append(f"EMAIL:{email}")
    if org: lines.append(f"ORG:{org}")
    if url: lines.append(f"URL:{url}")
    lines.append("END:VCARD")
    return "\n".join(lines)

def dynamic_qr_string(redirect_id: str, base_url: str = "https://qr.example.com/r/") -> str:
    """Dynamic QR: points to redirect service you control"""
    return f"{base_url}{redirect_id}"

def batch_from_csv(csv_path: str) -> List[Dict[str, str]]:
    """Read CSV with columns: data, filename, fill, back, style, frame_text"""
    path = Path(csv_path)
    if not path.exists():
        raise QRGeneratorError(f"CSV not found: {csv_path}")

    results = []
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row.get("data"):
                continue
            results.append(row)
    return results

def get_safe_filename(text: str) -> str:
    """Generate safe filename"""
    text = re.sub(r'^https?://(www\.)?', '', text)
    safe = re.sub(r'[^\w\s-]', '', text)[:30].strip().replace(' ', '_')
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"qr_{safe}_{timestamp}" if safe else f"qr_{timestamp}"

def preview_ascii(qr: qrcode.QRCode) -> None:
    """Terminal preview"""
    print("\nPreview:")
    print("-" * 60)
    qr.print_ascii(invert=False)
    print("-" * 60 + "\n")

def run_cli() -> None:
    """Main CLI"""
    print("QR Code Generator v3 - Enhanced")
    print(f"Save directory: {SAVE_DIR}")

    while True:
        print("\nOptions:")
        print("1. Text/URL - Basic")
        print("2. Text/URL - Styled")
        print("3. WiFi QR")
        print("4. vCard Contact")
        print("5. Dynamic QR")
        print("6. Batch from CSV")
        print("7. Preset styles")
        print("8. Exit")

        try:
            choice = input("\nSelect [1-8]: ").strip()

            if choice == "8":
                print("Done. Scan responsibly!")
                break

            elif choice == "1":
                data = input("Enter text or URL: ").strip()
                if not data: continue
                qr = make_qr(data, error_correction="M")
                preview_ascii(qr)
                img = render_custom_style(qr, "black", "white", "square")
                path = save_qr_png(img, get_safe_filename(data))
                print(f"Saved: {path}")

            elif choice == "2":
                data = input("Enter text or URL: ").strip()
                if not data: continue
                fill = input("Fill color [hex or name, default=black]: ").strip() or "black"
                back = input("Back color [default=white]: ").strip() or "white"
                style = input("Style [square/rounded/dots, default=square]: ").strip() or "square"
                ec = input("Error correction [L/M/Q/H, default=H]: ").strip().upper() or "H"
                frame = input("Frame text [optional]: ").strip()
                logo = input("Logo path [optional]: ").strip()

                qr = make_qr(data, error_correction=ec)
                img = render_custom_style(qr, fill, back, style)

                if logo:
                    img = add_logo(img, logo)
                if frame:
                    img = add_frame(img, frame, fill)

                path = save_qr_png(img, get_safe_filename(data))
                print(f"Saved: {path}")

            elif choice == "3":
                ssid = input("WiFi SSID: ").strip()
                if not ssid: continue
                password = input("Password [Enter for none]: ").strip()
                sec = input("Security [WPA/WEP/nopass, default=WPA]: ").strip().upper() or "WPA"
                hidden = input("Hidden? [y/N]: ").strip().lower() == 'y'
                data = wifi_qr_string(ssid, password, sec, hidden)
                qr = make_qr(data, error_correction="H")
                img = render_custom_style(qr, "#0066CC", "#FFFFFF", "rounded")
                img = add_frame(img, f"WiFi: {ssid}", "#0066CC")
                path = save_qr_png(img, get_safe_filename(f"wifi_{ssid}"))
                print(f"Saved: {path}")

            elif choice == "4":
                name = input("Name: ").strip()
                if not name: continue
                phone = input("Phone: ").strip()
                email = input("Email: ").strip()
                org = input("Org: ").strip()
                url = input("Website: ").strip()
                data = vcard_qr_string(name, phone, email, org, url)
                qr = make_qr(data, error_correction="Q")
                img = render_custom_style(qr, "#228B22", "#F0FFF0", "rounded")
                img = add_frame(img, name, "#228B22")
                path = save_qr_png(img, get_safe_filename(f"vcard_{name}"))
                print(f"Saved: {path}")

            elif choice == "5":
                rid = input("Redirect ID or slug: ").strip()
                if not rid: continue
                base = input("Base URL [default=https://qr.example.com/r/]: ").strip() or "https://qr.example.com/r/"
                data = dynamic_qr_string(rid, base)
                qr = make_qr(data, error_correction="H")
                img = render_custom_style(qr, "#FF4500", "#FFF5E6", "dots")
                img = add_frame(img, "Scan Me", "#FF4500")
                path = save_qr_png(img, get_safe_filename(f"dynamic_{rid}"))
                print(f"Saved: {path}")
                print(f"Dynamic URL: {data}")

            elif choice == "6":
                csv_path = input("CSV path: ").strip()
                if not csv_path: continue
                rows = batch_from_csv(csv_path)
                print(f"Processing {len(rows)} rows...")
                for i, row in enumerate(rows, 1):
                    try:
                        data = row["data"]
                        fill = row.get("fill", "black")
                        back = row.get("back", "white")
                        style = row.get("style", "square")
                        frame_text = row.get("frame_text", "")
                        filename = row.get("filename") or get_safe_filename(data)

                        qr = make_qr(data, error_correction="H")
                        img = render_custom_style(qr, fill, back, style)
                        if frame_text:
                            img = add_frame(img, frame_text, fill)
                        save_qr_png(img, filename)
                        print(f" {i}/{len(rows)}: {filename}.png")
                    except Exception as e:
                        print(f" Error row {i}: {e}")
                print("Batch complete.")

            elif choice == "7":
                print("\nPresets:")
                for k, v in PRESETS.items():
                    print(f" {k}: {v['fill']} on {v['back']}, {v['style']}")
                preset = input("Choose preset: ").strip().lower()
                if preset not in PRESETS:
                    print("Invalid preset")
                    continue
                data = input("Enter text or URL: ").strip()
                if not data: continue
                p = PRESETS[preset]
                qr = make_qr(data, error_correction="H")
                img = render_custom_style(qr, p["fill"], p["back"], p["style"])
                path = save_qr_png(img, get_safe_filename(f"{preset}_{data}"))
                print(f"Saved: {path}")

            else:
                print("Invalid choice.")

        except QRGeneratorError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()