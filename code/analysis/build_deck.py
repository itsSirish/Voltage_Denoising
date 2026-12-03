"""Build the PI deck (16:9 PPTX, uploads to Google Slides) from deck_spec.json: list of slides with
title, optional subtitle, image (path), bullets (list), notes, layout ('image' | 'image_right' | 'text' | 'title')."""
import json, sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from PIL import Image

spec = json.load(open(sys.argv[1])); out = sys.argv[2]
prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height; BL = prs.slide_layouts[6]
DARK = RGBColor(0x22, 0x22, 0x22); GREY = RGBColor(0x66, 0x66, 0x66); ACC = RGBColor(0x5b, 0x3f, 0x99)

def tb(slide, x, y, w, h, text, size=18, bold=False, color=DARK, align=None):
    box = slide.shapes.add_textbox(x, y, w, h); tf = box.text_frame; tf.word_wrap = True
    lines = text if isinstance(text, list) else [text]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        sub = ln.startswith('  '); ln = ln.strip()
        r = p.add_run(); r.text = ('– ' if sub else ('• ' if isinstance(text, list) else '')) + ln
        r.font.size = Pt(size - (2 if sub else 0)); r.font.bold = bold; r.font.color.rgb = color; r.font.name = 'Arial'
        if sub: p.level = 1
        p.space_after = Pt(6)
    return box

def picture(slide, path, x, y, w, h):
    im = Image.open(path); iw, ih = im.size; s = min(w / iw, h / ih)
    pw, ph = int(iw * s), int(ih * s)
    slide.shapes.add_picture(path, x + (w - pw) // 2, y + (h - ph) // 2, pw, ph)

for sd in spec:
    s = prs.slides.add_slide(BL); lay = sd.get('layout', 'image')
    if lay == 'title':
        tb(s, Inches(0.8), Inches(2.2), Inches(11.7), Inches(1.4), sd['title'], 36, True)
        tb(s, Inches(0.8), Inches(3.6), Inches(11.7), Inches(2.5), sd.get('bullets', []) if sd.get('bullets') else sd.get('subtitle', ''), 18, False, GREY)
    else:
        tb(s, Inches(0.45), Inches(0.25), Inches(12.4), Inches(0.7), sd['title'], 26, True)
        if sd.get('subtitle'): tb(s, Inches(0.45), Inches(0.88), Inches(12.4), Inches(0.5), sd['subtitle'], 15, False, ACC)
        top = Inches(1.4) if sd.get('subtitle') else Inches(1.05)
        if lay == 'image':
            hb = Inches(1.15) if sd.get('bullets') else 0
            picture(s, sd['image'], Inches(0.35), top, SW - Inches(0.7), SH - top - Inches(0.2) - hb)
            if sd.get('bullets'): tb(s, Inches(0.5), SH - hb - Inches(0.1), Inches(12.3), hb, sd['bullets'], 14)
        elif lay == 'image_right':
            tb(s, Inches(0.45), top, Inches(4.6), SH - top - Inches(0.3), sd.get('bullets', []), 15)
            picture(s, sd['image'], Inches(5.2), top, Inches(7.9), SH - top - Inches(0.25))
        elif lay == 'text':
            tb(s, Inches(0.6), top + Inches(0.1), Inches(12.1), SH - top - Inches(0.4), sd.get('bullets', []), 18)
    if sd.get('notes'): s.notes_slide.notes_text_frame.text = sd['notes']
prs.save(out); print('saved', out, len(spec), 'slides')
