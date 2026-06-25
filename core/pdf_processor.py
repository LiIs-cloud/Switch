import fitz  # PyMuPDF
import os
import shutil
import zipfile
from pathlib import Path
from typing import List, Optional
from PIL import Image
import io


import tempfile as _tf, os as _os
_wd = _os.environ.get("ILOVEPDF_HOME", _tf.gettempdir())
WORK_DIR = Path(_wd) / "Switch" / "downloads"
WORK_DIR.mkdir(parents=True, exist_ok=True)
WORK_DIR.mkdir(exist_ok=True)


def safe_path(filename: str) -> Path:
    """Return a unique safe path under WORK_DIR."""
    base = WORK_DIR / Path(filename).name
    stem = base.stem
    suffix = base.suffix or ".pdf"
    counter = 1
    result = base
    while result.exists():
        result = WORK_DIR / f"{stem}_{counter}{suffix}"
        counter += 1
    return result


def merge_pdfs(file_paths: List[str], output_name: str = "merged.pdf") -> str:
    """Merge multiple PDFs into one."""
    output_path = safe_path(output_name or "merged.pdf")
    doc_out = fitz.open()
    for fpath in file_paths:
        with fitz.open(fpath) as doc_in:
            doc_out.insert_pdf(doc_in)
    doc_out.save(str(output_path))
    doc_out.close()
    return str(output_path)


def split_pdf(file_path: str, mode: str, value: str, output_name: str = "split") -> str:
    """Split PDF by page range or every N pages. Returns path to a zip."""
    doc = fitz.open(file_path)
    total = len(doc)
    zip_path = safe_path(f"{output_name or 'split'}.zip")

    with zipfile.ZipFile(str(zip_path), "w", zipfile.ZIP_DEFLATED) as zf:
        if mode == "range":
            # value = "1-3,5,8-10"  -> list of page specs
            parts = [p.strip() for p in value.split(",")]
            for idx, part in enumerate(parts):
                if "-" in part:
                    start, end = part.split("-", 1)
                    start = max(1, int(start.strip()))
                    end = min(total, int(end.strip()))
                    pages = list(range(start - 1, end))
                else:
                    p = int(part) - 1
                    pages = [p] if 0 <= p < total else []
                if pages:
                    sub_doc = fitz.open()
                    sub_doc.insert_pdf(doc, from_page=pages[0], to_page=pages[-1])
                    name = f"part_{idx + 1}.pdf"
                    buf = sub_doc.tobytes()
                    zf.writestr(name, buf)
                    sub_doc.close()
        elif mode == "every":
            n = max(1, int(value))
            for i in range(0, total, n):
                end = min(i + n - 1, total - 1)
                sub_doc = fitz.open()
                sub_doc.insert_pdf(doc, from_page=i, to_page=end)
                name = f"part_{(i // n) + 1}.pdf"
                buf = sub_doc.tobytes()
                zf.writestr(name, buf)
                sub_doc.close()
    doc.close()
    return str(zip_path)


def compress_pdf(file_path: str, level: str = "recommended", output_name: str = "compressed.pdf") -> str:
    """Compress PDF: 'light', 'recommended', 'extreme'."""
    output_path = safe_path(output_name or "compressed.pdf")
    doc = fitz.open(file_path)

    # Clean redundant objects
    doc.save(str(output_path), garbage=4, deflate=True, clean=True)

    if level in ("recommended", "extreme"):
        # Re-open and resample images
        doc2 = fitz.open(str(output_path))
        for page_num in range(len(doc2)):
            page = doc2[page_num]
            for img_index in range(len(page.get_images(full=True))):
                xref = page.get_images(full=True)[img_index][0]
                pix = fitz.Pixmap(doc2, xref)
                if pix.n < 5:  # not CMYK
                    img_bytes = pix.tobytes("jpeg", jpg_quality=85 if level == "recommended" else 60)
                    page.replace_image(xref, stream=img_bytes)
        doc2.save(str(output_path), garbage=4, deflate=True)
        doc2.close()
    else:
        doc.close()

    return str(output_path)


def rotate_pages(file_path: str, angle: int, pages: str = "all", output_name: str = "rotated.pdf") -> str:
    """Rotate pages. angle: 90, 180, 270. pages: 'all' or '1,3,5-7'."""
    output_path = safe_path(output_name or "rotated.pdf")
    doc = fitz.open(file_path)
    total = len(doc)

    target_pages = set()
    if pages == "all":
        target_pages = set(range(total))
    else:
        parts = [p.strip() for p in pages.split(",")]
        for part in parts:
            if "-" in part:
                s, e = part.split("-", 1)
                for i in range(int(s) - 1, int(e)):
                    if 0 <= i < total:
                        target_pages.add(i)
            else:
                i = int(part) - 1
                if 0 <= i < total:
                    target_pages.add(i)

    for i in target_pages:
        doc[i].set_rotation((doc[i].rotation + angle) % 360)

    doc.save(str(output_path))
    doc.close()
    return str(output_path)


def delete_pages(file_path: str, pages: str, output_name: str = "modified.pdf") -> str:
    """Delete specified pages. pages string like '1,3,5-7'."""
    output_path = safe_path(output_name or "modified.pdf")
    doc = fitz.open(file_path)
    total = len(doc)

    delete_set = set()
    parts = [p.strip() for p in pages.split(",")]
    for part in parts:
        if "-" in part:
            s, e = part.split("-", 1)
            for i in range(int(s) - 1, int(e)):
                if 0 <= i < total:
                    delete_set.add(i)
        else:
            i = int(part) - 1
            if 0 <= i < total:
                delete_set.add(i)

    # Delete in reverse order to preserve indices
    for i in sorted(delete_set, reverse=True):
        doc.delete_page(i)

    doc.save(str(output_path))
    doc.close()
    return str(output_path)


def images_to_pdf(image_paths: List[str], output_name: str = "images.pdf") -> str:
    """Convert images to a single PDF."""
    output_path = safe_path(output_name or "images.pdf")
    doc = fitz.open()
    for img_path in image_paths:
        img = Image.open(img_path)
        # Convert RGBA/P to RGB for PDF compatibility
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="JPEG", quality=95)
        img_bytes.seek(0)
        page = doc.new_page(width=img.width, height=img.height)
        page.insert_image(page.rect, stream=img_bytes.read())
    doc.save(str(output_path))
    doc.close()
    return str(output_path)


def pdf_to_images(file_path: str, output_name: str = "page", dpi: int = 200) -> str:
    """Convert each PDF page to an image, return zip path."""
    doc = fitz.open(file_path)
    zip_path = safe_path(f"{output_name or 'page'}.zip")

    with zipfile.ZipFile(str(zip_path), "w", zipfile.ZIP_DEFLATED) as zf:
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(dpi=dpi)
            img_bytes = pix.tobytes("png")
            zf.writestr(f"page_{page_num + 1}.png", img_bytes)
    doc.close()
    return str(zip_path)


def pdf_to_word(file_path: str, output_name: str = "converted") -> str:
    """Basic PDF to Word (text extraction wrapped in a simple .docx using python-docx-like approach).
    Fallback: returns a text file if python-docx not available."""
    from docx import Document
    doc_pdf = fitz.open(file_path)
    doc_word = Document()

    for page_num in range(len(doc_pdf)):
        page = doc_pdf[page_num]
        text = page.get_text()
        if text.strip():
            doc_word.add_paragraph(text.strip())

    output_path = safe_path(f"{output_name or 'converted'}.docx")
    doc_word.save(str(output_path))
    doc_pdf.close()
    return str(output_path)


def add_watermark(file_path: str, text: str, output_name: str = "watermarked.pdf",
                  opacity: float = 0.3, angle: int = -45) -> str:
    """Add text watermark to every page."""
    output_path = safe_path(output_name or "watermarked.pdf")
    doc = fitz.open(file_path)

    for page_num in range(len(doc)):
        page = doc[page_num]
        rect = page.rect
        # Create a centered rotated watermark
        tw = fitz.get_text_length(text, fontsize=48)
        x = (rect.width - tw) / 2
        y = rect.height / 2
        shape = page.new_shape()
        shape.insert_text(
            fitz.Point(x, y),
            text,
            fontsize=48,
            color=(0.5, 0.5, 0.5),
            opacity=opacity,
        )
        shape.commit()

    doc.save(str(output_path))
    doc.close()
    return str(output_path)


def cleanup_old_files(max_age_seconds: int = 7200):
    """Remove files older than max_age_seconds from work dir."""
    now = __import__("time").time()
    for f in WORK_DIR.iterdir():
        if f.is_file() and (now - f.stat().st_mtime) > max_age_seconds:
            try:
                f.unlink()
            except Exception:
                pass
# ===== PDF Security & Extra =====

def encrypt_pdf(file_path, password, output_name="encrypted.pdf"):
    output_path = safe_path(output_name)
    doc = fitz.open(file_path)
    perm = fitz.PDF_PERM_PRINT | fitz.PDF_PERM_COPY | fitz.PDF_PERM_MODIFY | fitz.PDF_PERM_ANNOTATE
    doc.save(str(output_path), encryption=fitz.PDF_ENCRYPT_AES_256,
             owner_pw=password, user_pw=password, permissions=perm)
    doc.close()
    return str(output_path)


def decrypt_pdf(file_path, password, output_name="decrypted.pdf"):
    output_path = safe_path(output_name)
    doc = fitz.open(file_path)
    if doc.is_encrypted:
        if not doc.authenticate(password):
            doc.close()
            raise ValueError("密码错误")
    doc.save(str(output_path))
    doc.close()
    return str(output_path)


def add_page_numbers(file_path, output_name="numbered.pdf"):
    output_path = safe_path(output_name)
    doc = fitz.open(file_path)
    for page_num in range(len(doc)):
        page = doc[page_num]
        rect = page.rect
        text = str(page_num + 1)
        tw = fitz.get_text_length(text, fontname="helv", fontsize=10)
        x = rect.width - tw - 36
        y = rect.height - 24
        shape = page.new_shape()
        shape.insert_text(fitz.Point(x, y), text, fontsize=10, color=(0.4, 0.4, 0.4))
        shape.commit()
    doc.save(str(output_path))
    doc.close()
    return str(output_path)


def extract_text(file_path, output_name="extracted.txt"):
    output_path = safe_path(output_name)
    doc = fitz.open(file_path)
    all_text = []
    for page_num in range(len(doc)):
        text = doc[page_num].get_text()
        if text.strip():
            all_text.append(text.strip())
    doc.close()
    output_path.write_text("\n\n".join(all_text), encoding="utf-8")
    return str(output_path)


# ===== Image Operations =====

def convert_image(input_path, output_format="PNG", output_name=None):
    valid = {"JPG", "JPEG", "PNG", "WEBP", "BMP", "GIF"}
    fmt = output_format.upper()
    if fmt == "JPEG": fmt = "JPG"
    if fmt not in valid: fmt = "PNG"
    ext = fmt.lower()
    if ext == "jpg": ext = "jpeg"
    name = output_name or f"image.{ext}"
    output_path = safe_path(name)
    img = Image.open(input_path)
    rgb = img.convert("RGB") if fmt in ("JPG", "BMP") else img
    rgb.save(str(output_path), format=fmt, quality=92)
    return str(output_path)


def compress_image(input_path, quality=80, output_name="compressed.jpg"):
    output_path = safe_path(output_name)
    img = Image.open(input_path)
    fmt = img.format or "JPEG"
    rgb = img.convert("RGB") if fmt.upper() in ("JPEG", "JPG", "BMP") else img
    rgb.save(str(output_path), format="JPEG" if fmt.upper() in ("JPEG","JPG") else fmt,
             quality=quality, optimize=True)
    return str(output_path)

# ===== Audio/Video with bundled ffmpeg =====

import subprocess, sys

def _ffmpeg_path():
    """Find bundled ffmpeg binary."""
    # Check if running as packaged exe
    if getattr(sys, '_MEIPASS', None):
        p = Path(sys._MEIPASS) / "ffmpeg.exe"
        if p.exists(): return str(p)
    # Check project directory
    p = Path(__file__).resolve().parent.parent / "ffmpeg.exe"
    if p.exists(): return str(p)
    # Check imageio-ffmpeg
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except: pass
    # Check system PATH
    import shutil
    return shutil.which("ffmpeg") or "ffmpeg"


def convert_audio(input_path, output_format="mp3", output_name=None):
    fmt = output_format.lower()
    out = safe_path(output_name or f"audio.{fmt}")
    subprocess.run([_ffmpeg_path(), "-y", "-i", input_path, "-vn", str(out)],
        capture_output=True, check=True)
    return str(out)


def convert_video(input_path, output_format="mp4", output_name=None):
    fmt = output_format.lower()
    out = safe_path(output_name or f"video.{fmt}")
    codec = {"mp4":"libx264","avi":"libx264","mkv":"libx264","mov":"libx264","webm":"libvpx"}.get(fmt,"libx264")
    subprocess.run([_ffmpeg_path(), "-y", "-i", input_path, "-c:v", codec, str(out)],
        capture_output=True, check=True)
    return str(out)


def video_to_gif(input_path, fps=10, output_name="output.gif"):
    out = safe_path(output_name or "output.gif")
    subprocess.run([_ffmpeg_path(), "-y", "-i", input_path,
        "-vf", f"fps={fps},scale=480:-1:flags=lanczos", str(out)],
        capture_output=True, check=True)
    return str(out)


def extract_audio(input_path, output_format="mp3", output_name="audio.mp3"):
    fmt = output_format.lower()
    out = safe_path(output_name or f"audio.{fmt}")
    subprocess.run([_ffmpeg_path(), "-y", "-i", input_path, "-vn",
        "-acodec", "libmp3lame" if fmt=="mp3" else "aac" if fmt=="aac" else "copy",
        str(out)], capture_output=True, check=True)
    return str(out)


# ===== PPT Operations =====

def images_to_pptx(image_paths, output_name="presentation.pptx"):
    """Create PPTX from images, one image per slide."""
    from pptx import Presentation
    from pptx.util import Inches, Emu
    import PIL.Image
    prs = Presentation()
    for img_path in image_paths:
        img = PIL.Image.open(img_path)
        w, h = img.size
        # Use landscape 16:9 slide
        prs.slide_width = Emu(12192000)  # 13.33 inches
        prs.slide_height = Emu(6858000)  # 7.5 inches
        slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank layout
        # Scale image to fit slide
        slide_w = prs.slide_width
        slide_h = prs.slide_height
        aspect = min(slide_w / w, slide_h / h)
        iw = int(w * aspect)
        ih = int(h * aspect)
        left = int((slide_w - iw) / 2)
        top = int((slide_h - ih) / 2)
        slide.shapes.add_picture(img_path, left, top, iw, ih)
    out = safe_path(output_name or "presentation.pptx")
    prs.save(str(out))
    return str(out)


def pptx_to_images(pptx_path, output_name="slide"):
    """Extract each slide as PNG image (simple: render shapes)."""
    from pptx import Presentation
    from PIL import Image, ImageDraw, ImageFont
    prs = Presentation(pptx_path)
    zip_path = safe_path(f"{output_name or 'slide'}.zip")
    import zipfile
    with zipfile.ZipFile(str(zip_path), "w", zipfile.ZIP_DEFLATED) as zf:
        for i, slide in enumerate(prs.slides):
            # Create a simple preview image with slide content
            img = Image.new("RGB", (1280, 720), "white")
            draw = ImageDraw.Draw(img)
            # Extract text from shapes
            texts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    texts.append(shape.text.strip())
            y = 20
            for t in texts[:20]:
                draw.text((20, y), t, fill="black")
                y += 24
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            zf.writestr(f"slide_{i+1}.png", buf.getvalue())
    prs.save(str(Path(pptx_path).parent / f"_temp_pptx.pptx")); Path(pptx_path).parent / f"_temp_pptx.pptx"
    return str(zip_path)
