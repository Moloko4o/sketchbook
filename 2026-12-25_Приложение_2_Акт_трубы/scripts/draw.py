#!/usr/bin/env python3
"""Векторная перерисовка двух рисунков бланка «Акт обследования дымовой трубы».

Все координаты сняты по пикселям исходных сканов (word/media/image5.png, image6.png)
после устранения перекоса скана (image5: 0,25°, image6: 0,57°) и пересчитаны
в пункты по размеру рисунков в документе. Запуск из /home/claude/pr2:
    python3 -I art/draw.py
Создаёт art/chimney_defects.pdf/.svg и art/scheme.pdf/.svg.
"""
import os
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = '/home/claude/kf/fonts'
pdfmetrics.registerFont(TTFont('Cambria', os.path.join(FONTS, 'Cambria-Regular.ttf')))
pdfmetrics.registerFont(TTFont('Cambria-Bold', os.path.join(FONTS, 'Cambria-Bold.ttf')))


# ---------------------------------------------------------------- примитивы
class Fig:
    """Список примитивов в координатах пикселей скана (y вниз)."""

    def __init__(self, w_pt, h_pt, w_px, h_px):
        self.W, self.H = w_pt, h_pt
        self.sx, self.sy = w_pt / w_px, h_pt / h_px
        self.ops = []

    def P(self, x, y):           # пиксели -> pt, y вниз (как в SVG)
        return x * self.sx, y * self.sy

    def path(self, pts, width, closed=False, dash=None):
        self.ops.append(('path', [self.P(*p) for p in pts], width, closed, dash))

    def ellipse(self, cx, cy, rx, ry, width):
        x, y = self.P(cx, cy)
        self.ops.append(('ellipse', x, y, rx * self.sx, ry * self.sy, width))

    def vtext(self, text, font, size, x_base, y_center):
        """Текст, повёрнутый на 90° (читается снизу вверх), центр по y."""
        x, y = self.P(x_base, y_center)
        self.ops.append(('vtext', text, font, size, x, y))

    # ----- PDF
    def pdf(self, fn):
        c = canvas.Canvas(fn, pagesize=(self.W, self.H), pageCompression=1,
                          initialFontName='Cambria', initialFontSize=7)
        c.setTitle(os.path.splitext(os.path.basename(fn))[0])
        c.setStrokeColorCMYK(0, 0, 0, 1)
        c.setFillColorCMYK(0, 0, 0, 1)
        c.setLineCap(0)
        c.setLineJoin(0)
        H = self.H
        for op in self.ops:
            if op[0] == 'path':
                _, pts, w, closed, dash = op
                c.setLineWidth(w)
                c.setDash(dash or [], 0)
                p = c.beginPath()
                p.moveTo(pts[0][0], H - pts[0][1])
                for x, y in pts[1:]:
                    p.lineTo(x, H - y)
                if closed:
                    p.close()
                c.drawPath(p, stroke=1, fill=0)
            elif op[0] == 'ellipse':
                _, x, y, rx, ry, w = op
                c.setLineWidth(w)
                c.setDash([], 0)
                c.ellipse(x - rx, H - y - ry, x + rx, H - y + ry, stroke=1, fill=0)
            elif op[0] == 'vtext':
                _, t, f, s, x, y = op
                c.saveState()
                c.translate(x, H - y)
                c.rotate(90)
                c.setFont(f, s)
                c.drawCentredString(0, 0, t)
                c.restoreState()
        c.showPage()
        c.save()

    # ----- SVG
    def svg(self, fn):
        K = 'black'
        f = lambda v: ('%.3f' % v).rstrip('0').rstrip('.')
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<svg xmlns="http://www.w3.org/2000/svg" width="%spt" height="%spt" '
               'viewBox="0 0 %s %s">' % (f(self.W), f(self.H), f(self.W), f(self.H)),
               '<g fill="none" stroke="%s" stroke-linecap="butt" stroke-linejoin="miter">' % K]
        for op in self.ops:
            if op[0] == 'path':
                _, pts, w, closed, dash = op
                d = 'M' + ' L'.join('%s %s' % (f(x), f(y)) for x, y in pts) + (' Z' if closed else '')
                da = ' stroke-dasharray="%s"' % ' '.join(f(v) for v in dash) if dash else ''
                out.append('<path d="%s" stroke-width="%s"%s/>' % (d, f(w), da))
            elif op[0] == 'ellipse':
                _, x, y, rx, ry, w = op
                out.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" stroke-width="%s"/>'
                           % (f(x), f(y), f(rx), f(ry), f(w)))
        out.append('</g>')
        for op in self.ops:
            if op[0] == 'vtext':
                _, t, fn_, s, x, y = op
                wt = 'bold' if 'Bold' in fn_ else 'normal'
                out.append('<text transform="translate(%s %s) rotate(-90)" text-anchor="middle" '
                           'font-family="Cambria" font-weight="%s" font-size="%s" fill="%s">%s</text>'
                           % (f(x), f(y), wt, f(s), K, t))
        out.append('</svg>')
        with open(fn, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(out) + '\n')


# ------------------------------------------------- 1. карта дефектов (image5)
def chimney():
    F = Fig(226.05, 320.5, 945, 1344)
    # горизонтальные отметки поясов (верхняя и нижняя – края рамки), y по скану
    H = [15.22, 68.53, 113.78, 166.19, 223.63, 274.62, 332.44, 383.09, 438.11,
         492.37, 548.13, 604.18, 658.83, 713.25, 766.81, 821.94, 875.43, 930.08,
         985.40, 1039.96, 1094.03, 1149.54, 1205.57, 1261.06, 1316.08]
    XL, XR = 25.64, 892.25            # левый и правый края рамки
    LAD = (436.02, 476.42)            # ходовая лестница
    TXT = (545, 770)                  # по высоте занято надписью между линиями лестницы
    DASH = [1.5, 1.2]                 # ровный пунктир, pt
    W_DASH, W_FRAME, W_LAD, W_THICK = 0.4, 0.5, 0.7, 1.5
    top, bot = H[0], H[-1]
    for y in H:
        if TXT[0] - 5 <= y <= TXT[1] + 5:
            # под надписью «Ходовая лестница» – разрыв между линиями лестницы
            F.path([(XL, y), (LAD[0], y)], W_DASH, dash=DASH)
            F.path([(LAD[1], y), (XR, y)], W_DASH, dash=DASH)
        else:
            F.path([(XL, y), (XR, y)], W_DASH, dash=DASH)
    # боковые края рамки – тонкие сплошные
    for x in (XL, XR):
        F.path([(x, top), (x, bot)], W_FRAME)
    # ходовая лестница – две тонкие вертикали
    for x in LAD:
        F.path([(x, top), (x, bot)], W_LAD)
    # контур ствола – две толстые наклонные (x = a + b*y), концы как в скане
    fl = lambda y: 116.322 - 0.057037 * y
    fr = lambda y: 790.024 + 0.058199 * y
    F.path([(fl(15), 15), (fl(1321), 1321)], W_THICK)
    F.path([(fr(13), 13), (fr(1307), 1307)], W_THICK)
    # надписи
    F.vtext('Ходовая лестница', 'Cambria', 6.5, 472.0, (TXT[0] + TXT[1]) / 2)
    F.vtext('Отметка пояса', 'Cambria-Bold', 7.0, 934.0, 671.0)
    return F


# ------------------------------------------------- 2. схема измерения (image6)
def scheme():
    F = Fig(132.0, 128.25, 275, 267)
    W = 0.9
    xL, xR = 12.46, 75.07             # котёл (верхний блок)
    yT, yB = 15.38, 70.24
    sL = 28.89                        # левая стенка газохода
    yM, yS = 101.13, 173.07           # средняя и нижняя перемычки
    apex = (60.82, 213.6)             # низ воронки
    yP1 = 237.40                      # горизонталь к прибору
    ndl0 = (84.06, yP1)               # начало черты прибора
    ndl1 = (107.55, 229.04)           # конец черты прибора
    ecx, ecy, erx, ery = 108.24, 228.68, 16.02, 7.96   # овал прибора
    yP2 = ecy + ery                   # линия от низа овала к трубе
    cTL, cTR = (161.35, 13.87), (224.82, 13.87)
    cBL, cBR = (139.54, 260.36), (258.14, 260.36)
    xP2 = cTL[0] + (yP2 - cTL[1]) / (cBL[1] - cTL[1]) * (cBL[0] - cTL[0])

    # верхний блок с крестом
    F.path([(xL, yT), (xR, yT), (xR, yB), (xL, yB)], W, closed=True)
    F.path([(xL, yT), (xR, yB)], W)
    F.path([(xR, yT), (xL, yB)], W)
    # нижний блок (верх – общий с нижней стороной верхнего блока)
    F.path([(sL, yB), (sL, yS), (xR, yS), (xR, yB)], W)
    F.path([(sL, yM), (xR, yM)], W)
    F.path([(sL, yB), (xR, yM)], W)
    F.path([(xR, yB), (sL, yM)], W)
    F.path([(sL, yM), (xR, yS)], W)
    F.path([(xR, yM), (sL, yS)], W)
    # воронка и линия к прибору
    F.path([(xR, yS), apex, (sL, yS)], W)
    F.path([apex, (apex[0], yP1), ndl0, ndl1], W)
    # прибор
    F.ellipse(ecx, ecy, erx, ery, W)
    # от прибора к трубе
    F.path([(ecx, yP2), (xP2, yP2)], W)
    # труба
    F.path([cTL, cTR, cBR, cBL], W, closed=True)
    return F


if __name__ == '__main__':
    for name, fig in (('chimney_defects', chimney()), ('scheme', scheme())):
        fig.pdf(os.path.join(HERE, name + '.pdf'))
        fig.svg(os.path.join(HERE, name + '.svg'))
        print('ok', name)
