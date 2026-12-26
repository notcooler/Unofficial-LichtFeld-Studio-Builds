# SPDX-License-Identifier: GPL-3.0-or-later
"""Turn a clean upstream LichtFeld Studio checkout into the unofficial build.

Usage: python apply_branding.py <upstream-checkout>

Runs on the build machine only, so nothing in upstream's files changes in this
repository and syncing never conflicts. Copyright and license notices are kept.
Exits with an error when a required edit no longer matches upstream's code, so
a build never ships with the project's own name or logo by accident.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BRAND = json.loads((Path(__file__).parent / "brand.json").read_text(encoding="utf-8"))
NAME = BRAND["name"]
OLD = "LichtFeld Studio"
# Copyright lines and author credits stay as they are.
OLD_RE = re.compile(r"LichtFeld Studio(?! Authors)")
NOTICE = f"Unofficial build of {OLD}. Not affiliated with or endorsed by the project."
errors = []


def edit(path, change, required=True):
    if not path.is_file():
        if required:
            errors.append(f"{path}: file not found")
        return
    raw = path.read_bytes().decode("utf-8")
    new = change(raw)
    if new == raw:
        if required:
            errors.append(f"{path}: expected text not found")
        return
    path.write_bytes(new.encode("utf-8"))


def rename_strings(text):
    return "\n".join(
        line if "SPDX-" in line else OLD_RE.sub(lambda _: NAME, line) for line in text.split("\n")
    )


def rename_locale(text):
    out, in_about = [], False
    for line in text.split("\n"):
        key = line.strip().split(":", 1)[0].strip('" ')
        if re.match(r'\s*"about": \{', line):
            in_about = True
        elif in_about and line.strip().startswith("}"):
            in_about = False
        if in_about and key == "description":
            line = re.sub(r'(:\s*")', lambda m: m[1] + NOTICE + " ", line, count=1)
        elif in_about and key == "title":
            line = line.replace(OLD.upper(), NAME.upper())
        elif key != "authors" and not key.startswith("video_"):  # Titles of upstream's own videos.
            line = OLD_RE.sub(lambda _: NAME, line)
        out.append(line)
    text = "\n".join(out)
    json.loads(text)
    return text


def splash(text):
    text, removed = re.subn(
        r'[ \t]*<div id="sponsor-row">.*?(?=[ \t]*<div id="social-row">)', "", text, flags=re.S
    )
    if not removed or "sponsor" in text:
        errors.append("startup.rml: sponsor row not removed")
    return text.replace(
        '<img id="logo" />', f'<img id="logo" />\n      <span class="dim-text">{NOTICE}</span>', 1
    )


def icon(size):
    scale = 4
    image = Image.new("RGBA", (size * scale,) * 2)
    unit = size * scale / 64
    box = lambda *v: [n * unit for n in v]
    ImageDraw.Draw(image).rounded_rectangle(box(2, 2, 62, 62), 14 * unit, fill="#14323c")
    for shape, angle, color in (
        ((12, 22, 44, 42), 35, "#ff8a5b"),
        ((22, 12, 54, 30), -20, "#ffd166"),
        ((24, 34, 52, 50), 15, "#4fd1c5"),
    ):
        layer = Image.new("RGBA", image.size)
        ImageDraw.Draw(layer).ellipse(box(*shape), fill=color)
        middle = ((shape[0] + shape[2]) / 2 * unit, (shape[1] + shape[3]) / 2 * unit)
        image.alpha_composite(layer.rotate(angle, center=middle, resample=Image.BICUBIC))
    return image.resize((size, size), Image.LANCZOS)


def wordmark(font_path, color):
    font_size = 32
    while True:
        font = ImageFont.truetype(str(font_path), font_size)
        if font.getlength(NAME) <= 392 or font_size <= 8:
            break
        font_size -= 1
    image = Image.new("RGBA", (400, 44))
    ImageDraw.Draw(image).text((200, 22), NAME, font=font, fill=color, anchor="mm")
    return image


def replace_images(root):
    assets = root / "src/visualizer/gui/assets"
    font = assets / "fonts/Inter-SemiBold.ttf"
    blank = Image.new("RGBA", (1, 1))
    images = {
        assets / "lichtfeld-icon.png": icon(128),
        assets / "icon/lichtfeld.png": icon(96),
        assets / "lichtfeld-splash-logo.png": wordmark(font, "#ffffff"),
        assets / "lichtfeld-splash-logo-dark.png": wordmark(font, "#14323c"),
        # CMake installs these four by name, so they are blanked, not deleted.
        assets / "core11-logo.png": blank,
        assets / "core11-logo-dark.png": blank,
        assets / "volinga-logo.png": blank,
        assets / "volinga-logo-dark.png": blank,
    }
    for path, image in images.items():
        if path.is_file():
            image.save(path)
        else:
            errors.append(f"{path}: image not found")
    for path in (root / "resources/icon.ico", assets / "icon/icon.ico"):
        if path.is_file():
            icon(256).save(path, sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
        else:
            errors.append(f"{path}: image not found")
    # Vector sources of the old mark; nothing loads them, but they would be packaged.
    for path in (assets / "icon/icon.svg", assets / "icon/src/lichtfeld.svg"):
        path.unlink(missing_ok=True)


def main():
    root = Path(sys.argv[1]).resolve()
    src = root / "src"
    for name in (
        "app/application.cpp",
        "visualizer/gui/utils/file_association.cpp",
        "python/lfs_plugins/bug_report.py",
        "python/lfs_plugins/portal_account.py",
    ):
        edit(src / name, rename_strings)
    edit(src / "visualizer/gui/rmlui/rmlui_manager.cpp", rename_strings, required=False)
    edit(root / "cmake/windows_version.rc.in", rename_strings)
    edit(
        src / "python/lfs/module.cpp",
        lambda t: t.replace(
            'attr("repo_url") = "https://github.com/MrNeRF/LichtFeld-Studio"',
            f'attr("repo_url") = "{BRAND["repo_url"]}"',
        ),
    )
    edit(src / "visualizer/gui/rmlui/resources/startup.rml", splash)
    locales = sorted((src / "visualizer/gui/resources/locales").glob("*.json"))
    if not locales:
        errors.append("no locale files found")
    for path in locales:
        edit(path, rename_locale)
    replace_images(root)

    for error in errors:
        print(f"::error::Branding: {error}")
    if errors:
        sys.exit("Upstream changed something the branding relies on. Update fork/apply_branding.py.")
    print(f"Branded as {NAME}")


if __name__ == "__main__":
    main()
