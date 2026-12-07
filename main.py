import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

# 25 names requested by user
NAMES = [
    "Papa", "Maman", "Fiston", "Mamy", "Papy", "Donald",
    "Picsou", "Dingo", "Plutot"
]

INK_COLOR = (114, 42, 46)  # Exact crimson-burgundy from the reference image
PAPER_RGB = (228, 214, 196)  # Warm handmade cream cotton paper

#font_main_path = "/usr/share/fonts/opentype/urw-base35/Z003-MediumItalic.otf"
#font_fallback_path = "/usr/share/fonts/truetype/noto/NotoSerifDisplay-BoldItalic.ttf"
font_main_path = "fonts/waltograph-regular-opentype_ufonts.com.otf"
font_fallback_path = "fonts/waltograph-ui-bold_ufonts.com.ttf"


def create_paper_base(width, height, seed=42):
    rng = np.random.default_rng(seed)
    base = np.zeros((height, width, 3), dtype=np.float32)
    base[:, :, 0] = PAPER_RGB[0]
    base[:, :, 1] = PAPER_RGB[1]
    base[:, :, 2] = PAPER_RGB[2]

    # Fine cotton paper grain
    noise = rng.normal(0, 3.8, (height, width, 1))
    base += noise

    # Soft organic cloudiness
    low_freq = rng.normal(0, 5.5, (height // 16, width // 16, 1))
    low_img = Image.fromarray(np.clip(low_freq + 128, 0, 255).astype(np.uint8).squeeze(), mode='L')
    low_img = low_img.resize((width, height), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(12))
    low_arr = (np.array(low_img, dtype=np.float32) - 128.0)[:, :, None] * 0.65
    base += low_arr

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode='RGB')
    draw = ImageDraw.Draw(img)
    # Subtle fibers
    for _ in range(160):
        fx = rng.integers(0, width)
        fy = rng.integers(0, height)
        angle = rng.uniform(0, 2 * math.pi)
        length = rng.uniform(4, 13)
        fx2 = fx + math.cos(angle) * length
        fy2 = fy + math.sin(angle) * length
        col = (206, 189, 170) if rng.random() > 0.3 else (240, 230, 216)
        draw.line([(fx, fy), (fx2, fy2)], fill=col, width=1)
    return img


def draw_castle(draw, cx, cy, scale=1.0, color=INK_COLOR):
    s = scale
    # Base wall
    draw.rectangle([cx - 26 * s, cy - 12 * s, cx + 26 * s, cy], fill=color)
    # Gate arch
    draw.pieslice([cx - 5 * s, cy - 8 * s, cx + 5 * s, cy + 4 * s], 180, 360, fill=PAPER_RGB)

    # Outer turrets
    for side in [-1, 1]:
        tx = cx + side * 22 * s
        draw.rectangle([tx - 4 * s, cy - 26 * s, tx + 4 * s, cy - 12 * s], fill=color)
        draw.polygon([(tx - 5.5 * s, cy - 26 * s), (tx + 5.5 * s, cy - 26 * s), (tx, cy - 38 * s)], fill=color)
        draw.line([(tx, cy - 38 * s), (tx, cy - 43 * s)], fill=color, width=max(1, int(1.3 * s)))
        draw.polygon([(tx, cy - 43 * s), (tx + 5 * s, cy - 41.5 * s), (tx, cy - 40 * s)], fill=color)

    # Mid-towers
    for side in [-1, 1]:
        tx = cx + side * 11 * s
        draw.rectangle([tx - 5 * s, cy - 34 * s, tx + 5 * s, cy - 12 * s], fill=color)
        draw.polygon([(tx - 6.5 * s, cy - 34 * s), (tx + 6.5 * s, cy - 34 * s), (tx, cy - 49 * s)], fill=color)

    # Central spire
    draw.rectangle([cx - 6.5 * s, cy - 44 * s, cx + 6.5 * s, cy - 12 * s], fill=color)
    draw.polygon([(cx - 8.5 * s, cy - 44 * s), (cx + 8.5 * s, cy - 44 * s), (cx, cy - 66 * s)], fill=color)
    draw.line([(cx, cy - 66 * s), (cx, cy - 73 * s)], fill=color, width=max(1, int(1.6 * s)))
    draw.polygon([(cx, cy - 73 * s), (cx + 7 * s, cy - 71 * s), (cx, cy - 69 * s)], fill=color)


def draw_sparkle(draw, x, y, size, color=INK_COLOR):
    s = size
    pts = [
        (x, y - s),
        (x + s * 0.20, y - s * 0.20),
        (x + s, y),
        (x + s * 0.20, y + s * 0.20),
        (x, y + s),
        (x - s * 0.20, y + s * 0.20),
        (x - s, y),
        (x - s * 0.20, y - s * 0.20),
    ]
    draw.polygon(pts, fill=color)


def draw_flourish_under(draw, cx, y, half_w, color=INK_COLOR):
    """Draws symmetrical whimsical Disney-style swirls below the name."""
    # Left swirl
    pts_l = []
    for i in range(41):
        t = i / 40.0
        px = cx - t * half_w
        py = y + math.sin(t * math.pi) * 14
        pts_l.append((px, py))
    draw.line(pts_l, fill=color, width=3, joint="curve")
    # Spiral curl at left end
    sp_l = []
    for a in range(0, 320, 15):
        rad = math.radians(a)
        r = (1.0 - a / 380.0) * 11
        sp_l.append((cx - half_w - math.sin(rad) * r, y - (11 - math.cos(rad) * r)))
    draw.line(sp_l, fill=color, width=3, joint="curve")

    # Right swirl
    pts_r = []
    for i in range(41):
        t = i / 40.0
        px = cx + t * half_w
        py = y + math.sin(t * math.pi) * 14
        pts_r.append((px, py))
    draw.line(pts_r, fill=color, width=3, joint="curve")
    # Spiral curl at right end
    sp_r = []
    for a in range(0, 320, 15):
        rad = math.radians(a)
        r = (1.0 - a / 380.0) * 11
        sp_r.append((cx + half_w + math.sin(rad) * r, y - (11 - math.cos(rad) * r)))
    draw.line(sp_r, fill=color, width=3, joint="curve")


def render_tag(name, idx):
    W, H = 900, 450
    img = create_paper_base(W, H, seed=100 + idx)
    draw = ImageDraw.Draw(img)

    # Subtle deckled/scalloped handmade border inset + dashed cut guide
    # Outer cut guide (very subtle light-brown dashed line at edges)
    for x in range(0, W, 24):
        draw.line([(x, 1), (min(x + 12, W), 1)], fill=(185, 168, 148), width=2)
        draw.line([(x, H - 2), (min(x + 12, W), H - 2)], fill=(185, 168, 148), width=2)
    for y in range(0, H, 24):
        draw.line([(1, y), (1, min(y + 12, H))], fill=(185, 168, 148), width=2)
        draw.line([(W - 2, y), (W - 2, min(y + 12, H))], fill=(185, 168, 148), width=2)

    # Subtle eyelet hole punch circle on the left (like the small tag in the photo!)
    hole_x, hole_y = 78, H // 2
    # Kraft reinforcement ring
    draw.ellipse([hole_x - 24, hole_y - 24, hole_x + 24, hole_y + 24], fill=(186, 155, 122), outline=(156, 126, 95),
                 width=2)
    # White punch hole
    draw.ellipse([hole_x - 11, hole_y - 11, hole_x + 11, hole_y + 11], fill=(252, 250, 247), outline=(145, 118, 90),
                 width=2)

    # Center of text area (shifted slightly right because of the left eyelet hole)
    cx = 485

    # Draw Fairy-tale Castle above the name
    draw_castle(draw, cx, 132, scale=1.22, color=INK_COLOR)

    # Sparkles & fairy dust dots around the castle and name (matching the small tag)
    sparkles = [
        (cx - 115, 92, 13),
        (cx + 125, 95, 13),
        (cx - 65, 76, 8),
        (cx + 72, 74, 8),
        (cx - 210, 145, 11),
        (cx + 215, 142, 11),
        (cx - 235, 295, 12),
        (cx + 230, 290, 12),
        (cx - 130, 355, 9),
        (cx + 135, 352, 9),
    ]
    for sx, sy, ssz in sparkles:
        draw_sparkle(draw, sx, sy, ssz, color=INK_COLOR)

    # Tiny fairy-dust dots
    rng = random.Random(200 + idx)
    for _ in range(38):
        dx = rng.randint(155, W - 55)
        dy = rng.randint(55, H - 55)
        # Keep clear of central text box
        if abs(dx - cx) < 220 and 155 < dy < 290:
            continue
        r = rng.choice([2, 3])
        draw.ellipse([dx - r, dy - r, dx + r, dy + r], fill=INK_COLOR)

    # Render Name in whimsical calligraphic Disney-like style
    # Adjust font size dynamically so both short names ("Joy") and long names ("Jean-Pierre") fit generously
    target_max_w = 570
    font_size = 148
    while font_size > 72:
        font = ImageFont.truetype(font_main_path, font_size)
        bbox = draw.textbbox((0, 0), name, font=font)
        tw = bbox[2] - bbox[0]
        if tw <= target_max_w:
            break
        font_size -= 4

    bbox = draw.textbbox((0, 0), name, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    tx = cx - tw / 2 - bbox[0]
    ty = 228 - th / 2 - bbox[1]

    # Slight faux-bold / ink bleed effect for rich printed look
    for ox, oy in [(0, 0), (1, 0), (0, 1), (1, 1)]:
        draw.text((tx + ox, ty + oy), name, font=font, fill=INK_COLOR)

    # Decorative flourish swirl underneath the name
    flourish_half_w = min(250, max(125, int(tw * 0.48)))
    draw_flourish_under(draw, cx, 316, flourish_half_w, color=INK_COLOR)

    # Small magic arc swash over the name (subtle Disney signature touch)
    arc_pts = []
    arc_w = min(260, max(130, int(tw * 0.50)))
    for i in range(41):
        t = i / 40.0
        ax = (cx - arc_w) + t * (2 * arc_w)
        ay = 148 - math.sin(t * math.pi) * 18
        arc_pts.append((ax, ay))
    # Break arc around castle center so it doesn't collide with castle base
    left_arc = [p for p in arc_pts if p[0] < cx - 38]
    right_arc = [p for p in arc_pts if p[0] > cx + 38]
    if len(left_arc) > 1:
        draw.line(left_arc, fill=INK_COLOR, width=2)
    if len(right_arc) > 1:
        draw.line(right_arc, fill=INK_COLOR, width=2)

    out_path = f"/tmp/tag_{idx:02d}.png"
    img.save(out_path, "PNG", dpi=(350, 350))
    return out_path


tag_paths = [render_tag(n, i) for i, n in enumerate(NAMES)]
print("Generated tags:", len(tag_paths))

# Create LibreOffice Writer compatible DOCX document (A4, 3 columns x 9 rows = 27 slots, 25 filled + 2 blank templates)
doc = Document()

# Configure A4 page setup with narrow margins so 3x9 labels fit comfortably on 1 single page
section = doc.sections[0]
section.page_width = Cm(21.0)
section.page_height = Cm(29.7)
section.top_margin = Cm(0.8)
section.bottom_margin = Cm(0.8)
section.left_margin = Cm(0.75)
section.right_margin = Cm(0.75)

# Add small discrete header instruction at very top
p_top = doc.add_paragraph()
p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_top.paragraph_format.space_before = Pt(0)
p_top.paragraph_format.space_after = Pt(4)
r_top = p_top.add_run(
    "Étiquettes de Noël — Modèle prêt à imprimer et dupliquer (Copier/Coller une image pour dupliquer)")
r_top.font.name = "Liberation Sans"
r_top.font.size = Pt(8.5)
r_top.font.italic = True

# 9 rows x 3 columns = 27 cells (6.4 cm x 3.05 cm per label -> matches the small tag!)

cols_count = 3
rows_count = math.ceil(len(NAMES) / cols_count)

table = doc.add_table(rows=rows_count, cols=cols_count)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False

# Remove default cell padding and add tiny spacing/borders for easy cutting
tblPr = table._tbl.tblPr
cell_margins = parse_xml(
    f'<w:tblCellMar {nsdecls("w")}>'
    '<w:top w:w="28" w:type="dxa"/>'
    '<w:left w:w="28" w:type="dxa"/>'
    '<w:bottom w:w="28" w:type="dxa"/>'
    '<w:right w:w="28" w:type="dxa"/>'
    '</w:tblCellMar>'
)
tblPr.append(cell_margins)

# Subtle dashed light gray borders between cells as cutting guides
borders = parse_xml(
    f'<w:tblBorders {nsdecls("w")}>'
    '<w:top w:val="dashed" w:sz="4" w:space="0" w:color="CCCCCC"/>'
    '<w:left w:val="dashed" w:sz="4" w:space="0" w:color="CCCCCC"/>'
    '<w:bottom w:val="dashed" w:sz="4" w:space="0" w:color="CCCCCC"/>'
    '<w:right w:val="dashed" w:sz="4" w:space="0" w:color="CCCCCC"/>'
    '<w:insideH w:val="dashed" w:sz="4" w:space="0" w:color="CCCCCC"/>'
    '<w:insideV w:val="dashed" w:sz="4" w:space="0" w:color="CCCCCC"/>'
    '</w:tblBorders>'
)
tblPr.append(borders)

col_w = Cm(6.45)
row_h = Cm(3.05)

for r in range(rows_count):
    row = table.rows[r]
    row.height = row_h
    for c in range(cols_count):
        cell = row.cells[c]
        cell.width = col_w
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)

        idx = r * cols_count + c
        if idx < len(tag_paths):
            run = p.add_run()
            run.add_picture(tag_paths[idx], width=Cm(6.25), height=Cm(2.92))

output_docx = "etiquettes-noel-disney.docx"
doc.save(output_docx)
print("Saved DOCX successfully:", output_docx, "Size:", os.path.getsize(output_docx))