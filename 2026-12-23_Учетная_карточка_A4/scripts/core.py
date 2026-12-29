# -*- coding: utf-8 -*-
"""Движок вёрстки бланков: одна геометрия -> PDF (reportlab) + IDML (собирается вручную, проверенная структура).
Координаты — миллиметры от левого верхнего угла страницы. y текста — БАЗОВАЯ линия.

API для модулей страниц (page_front.py / page_back.py), функция build(P):
    P.T(x, base, text, st="Б9", size=None)   -> (x_правый_край, x_левый_край) фактического текста
        x — левый край для стилей *Л, центр для *Ц, правый край для *П.
    P.L(x1, y, x2, w=0.5)                    горизонтальная линия
    P.V(x, y1, y2, w=0.75)                   вертикальная линия
    P.BOX(x1, y1, x2, y2, w=1.0)             прямоугольник без заливки
    P.UL(x1, base, x2)                       линия для заполнения под базовой (base+0.5 мм), 0.5 pt
    P.CT(cx, y_top, y_bot, lines, st="Б9Ц", lead=None)  многострочный текст, отцентрированный по вертикали в ячейке
    P.tw(text, st, size=None)                ширина текста в мм
"""
import os, zipfile
from xml.sax.saxutils import escape as esc
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

LD = "/usr/share/fonts/truetype/liberation/LiberationSerif-"
for k, f in (("Regular", "Regular"), ("Bold", "Bold"), ("Italic", "Italic")):
    pdfmetrics.registerFont(TTFont("TNR-" + k, LD + f + ".ttf"))
FAMILY = "Times New Roman"
PS = {"Regular": "TimesNewRomanPSMT", "Bold": "TimesNewRomanPS-BoldMT", "Italic": "TimesNewRomanPS-ItalicMT"}
ASC = 0.891
MM = 72 / 25.4
W, H = 210.0, 297.0

# Стили: имя -> (кегль, начертание, выключка). Б = полужирный, Р = обычный; Л/Ц/П = выключка
STYLES = {}
for sz in (6, 7, 8, 9, 10):
    for a, al in (("Л", "LeftAlign"), ("Ц", "CenterAlign"), ("П", "RightAlign")):
        STYLES[f"Б{sz}{a}"] = (float(sz), "Bold", al)
        STYLES[f"Р{sz}{a}"] = (float(sz), "Regular", al)
STYLES["Заголовок"] = (13.0, "Bold", "CenterAlign")
STYLES["Б9"] = STYLES["Б9Л"]

class Page:
    def __init__(self):
        self.items = []
    def tw(self, text, st="Б9Л", size=None):
        s, f, _ = STYLES[st]
        return pdfmetrics.stringWidth(text, "TNR-" + f, size or s) / MM
    def T(self, x, base, text, st="Б9Л", size=None):
        if st not in STYLES: raise KeyError(f"нет стиля {st}; есть: {sorted(STYLES)}")
        self.items.append(("text", x, base, text, st, size))
        w = self.tw(text, st, size); al = STYLES[st][2]
        l = {"LeftAlign": x, "RightAlign": x - w, "CenterAlign": x - w / 2}[al]
        return l + w, l
    def L(self, x1, y, x2, w=0.5): self.items.append(("line", x1, y, x2, y, w))
    def V(self, x, y1, y2, w=0.75): self.items.append(("line", x, y1, x, y2, w))
    def BOX(self, x1, y1, x2, y2, w=1.0): self.items.append(("rect", x1, y1, x2, y2, w))
    def UL(self, x1, base, x2): self.L(x1, base + 0.5, x2, 0.5)
    def CT(self, cx, y1, y2, lines, st="Б9Ц", lead=None, size=None):
        s = size or STYLES[st][0]
        lead = lead or s * 1.12 / MM
        cap = 0.66 * s / MM
        total = lead * (len(lines) - 1) + cap
        b = (y1 + y2) / 2 - total / 2 + cap
        for i, t in enumerate(lines):
            self.T(cx, b + i * lead, t, st, size)

# ---------------- PDF ----------------
def build_pdf(pages, path, title):
    c = canvas.Canvas(path, pagesize=(W * MM, H * MM), initialFontName="TNR-Regular", initialFontSize=10)
    c.setTitle(title)
    Y = lambda y: (H - y) * MM
    for P in pages:
        for it in P.items:
            k = it[0]
            if k == "line":
                c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineWidth(it[5]); c.setLineCap(2)
                c.line(it[1] * MM, Y(it[2]), it[3] * MM, Y(it[4]))
            elif k == "rect":
                c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineWidth(it[5]); c.setLineJoin(0)
                c.rect(it[1] * MM, Y(it[4]), (it[3] - it[1]) * MM, (it[4] - it[2]) * MM, stroke=1, fill=0)
            elif k == "text":
                _, x, base, text, st, size = it
                s, f, al = STYLES[st]; s = size or s
                w = pdfmetrics.stringWidth(text, "TNR-" + f, s) / MM
                x0 = {"LeftAlign": x, "RightAlign": x - w, "CenterAlign": x - w / 2}[al]
                c.setFillColorCMYK(0, 0, 0, 1); c.setFont("TNR-" + f, s)
                c.drawString(x0 * MM, Y(base), text)
        c.showPage()
    c.save()

# ---------------- IDML ----------------
PTW, PTH = W * MM, H * MM
def S(x, y): return f"{x * MM:.4f} {y * MM - PTH / 2:.4f}"
def ppa(points, closed=True):
    s = "".join(f'<PathPointType Anchor="{S(*p)}" LeftDirection="{S(*p)}" RightDirection="{S(*p)}"/>' for p in points)
    return (f'<Properties><PathGeometry><GeometryPathType PathOpen="{"false" if closed else "true"}">'
            f'<PathPointArray>{s}</PathPointArray></GeometryPathType></PathGeometry></Properties>')
PKG = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="8.0"'
HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
AID = '<?aid style="50" type="document" readerVersion="6.0" featureSet="257" product="8.0(370)" ?>\n'
LG, LT = "uLayerGraphic", "uLayerText"
MARG = (f'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="{10*MM:.4f}" Bottom="{10*MM:.4f}" '
        f'Left="{10*MM:.4f}" Right="{10*MM:.4f}" ColumnDirection="Horizontal" ColumnsPositions="0 {190*MM:.4f}"/>')
GB = f"0 0 {PTH:.4f} {PTW:.4f}"
PTR = f"1 0 0 1 0 {-PTH/2:.4f}"

def build_idml(pages, path):
    used = sorted({it[4] for P in pages for it in P.items if it[0] == "text"})
    files, stories, n = {}, [], 0
    for pi, P in enumerate(pages, 1):
        body = []
        for it in P.items:
            n += 1; k = it[0]
            if k == "line":
                body.append(f'<GraphicLine Self="uLine{n}" ItemLayer="{LG}" ItemTransform="1 0 0 1 0 0" '
                            f'AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="Color/Black" '
                            f'StrokeWeight="{it[5]}" StrokeType="StrokeStyle/$ID/Solid" EndCap="ProjectingEndCap">'
                            f'{ppa([(it[1], it[2]), (it[3], it[4])], closed=False)}</GraphicLine>')
            elif k == "rect":
                x1, y1, x2, y2 = it[1:5]
                body.append(f'<Rectangle Self="uRect{n}" ItemLayer="{LG}" ItemTransform="1 0 0 1 0 0" ContentType="Unassigned" '
                            f'AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="Color/Black" '
                            f'StrokeWeight="{it[5]}" StrokeType="StrokeStyle/$ID/Solid">'
                            f'{ppa([(x1, y1), (x1, y2), (x2, y2), (x2, y1)])}</Rectangle>')
            elif k == "text":
                _, x, base, text, st, size = it
                s, f, al = STYLES[st]; s2 = size or s
                w = pdfmetrics.stringWidth(text, "TNR-" + f, s2) / MM; sl = 2.0
                l, r = {"LeftAlign": (x, x + w + sl), "RightAlign": (x - w - sl, x),
                        "CenterAlign": (x - w / 2 - sl / 2, x + w / 2 + sl / 2)}[al]
                top = base - ASC * s2 / MM
                bot = top + s2 * 1.6 / MM
                sid, fid = f"uStory{n}", f"uTF{n}"
                body.append(
                    f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                    f'ItemLayer="{LT}" ItemTransform="1 0 0 1 0 0" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                    f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
                    f'{ppa([(l, top), (l, bot), (r, bot), (r, top)])}'
                    f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="AscentOffset" VerticalJustification="TopAlign" AutoSizingType="Off">'
                    f'<Properties><InsetSpacing type="list"><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
                    f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference></TextFrame>')
                attrs = f' PointSize="{size}"' if size else ""
                stories.append(sid)
                files[f"Stories/Story_{sid}.xml"] = (
                    HDR + f'<idPkg:Story {PKG}><Story Self="{sid}" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
                    f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
                    f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
                    f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{st}">'
                    f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{attrs}><Content>{esc(text)}</Content>'
                    f'</CharacterStyleRange></ParagraphStyleRange></Story></idPkg:Story>')
        files[f"Spreads/Spread_uSpread{pi}.xml"] = (
            HDR + f'<idPkg:Spread {PKG}><Spread Self="uSpread{pi}" PageCount="1" BindingLocation="0" AllowPageShuffle="true" '
            f'ItemTransform="1 0 0 1 0 0" ShowMasterItems="true" FlattenerOverride="Default">'
            f'<Page Self="uPage{pi}" Name="{pi}" AppliedMaster="uMasterA" OverrideList="" TabOrder="" '
            f'GeometricBounds="{GB}" ItemTransform="{PTR}" MasterPageTransform="1 0 0 1 0 0">{MARG}</Page>'
            + "".join(body) + '</Spread></idPkg:Spread>')

    files["MasterSpreads/MasterSpread_uMasterA.xml"] = (
        HDR + f'<idPkg:MasterSpread {PKG}><MasterSpread Self="uMasterA" Name="A-Шаблон" NamePrefix="A" BaseName="Шаблон" '
        f'ShowMasterItems="true" PageCount="1" OverriddenPageItemProps="" PrimaryTextFrame="n" ItemTransform="1 0 0 1 0 0">'
        f'<Page Self="uMasterPage1" Name="A" AppliedMaster="n" OverrideList="" TabOrder="" '
        f'GeometricBounds="{GB}" ItemTransform="{PTR}" MasterPageTransform="1 0 0 1 0 0">{MARG}</Page></MasterSpread></idPkg:MasterSpread>')

    files["Resources/Graphic.xml"] = HDR + f'''<idPkg:Graphic {PKG}>
<Color Self="Color/Black" Model="Process" Space="CMYK" ColorValue="0 0 0 100" ColorOverride="Specialblack" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Black" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Color Self="Color/Paper" Model="Process" Space="CMYK" ColorValue="0 0 0 0" ColorOverride="Specialpaper" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Paper" ColorEditable="true" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Color Self="Color/Registration" Model="Registration" Space="CMYK" ColorValue="100 100 100 100" ColorOverride="Specialregistration" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Registration" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Swatch Self="Swatch/None" Name="None" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<StrokeStyle Self="StrokeStyle/$ID/Solid" Name="$ID/Solid"/>
</idPkg:Graphic>'''
    fonts = "".join(
        f'<Font Self="uFont_{st}" FontFamily="{FAMILY}" Name="{FAMILY} {st}" PostScriptName="{PS[st]}" Status="Installed" '
        f'FontStyleName="{st}" FontType="OpenTypeTrueType" WritingScript="0" FullName="{FAMILY} {st}" FullNameNative="{FAMILY} {st}" '
        f'FontStyleNameNative="{st}" PlatformName="$ID/" Version="Version 7.00"/>' for st in ("Regular", "Bold", "Italic"))
    files["Resources/Fonts.xml"] = HDR + f'<idPkg:Fonts {PKG}><FontFamily Self="uFontFamily" Name="{FAMILY}">{fonts}</FontFamily></idPkg:Fonts>'
    ps = ""
    for name in used:
        size, fst, al = STYLES[name]
        ps += (f'<ParagraphStyle Self="ParagraphStyle/{name}" Name="{name}" Imported="false" NextStyle="ParagraphStyle/{name}" '
               f'KeyboardShortcut="0 0" FontStyle="{fst}" PointSize="{size}" Justification="{al}" FillColor="Color/Black" '
               f'Hyphenation="false" AppliedLanguage="$ID/Russian"><Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn>'
               f'<PreviewColor type="enumeration">Nothing</PreviewColor><AppliedFont type="string">{FAMILY}</AppliedFont>'
               f'<Leading type="unit">{size * 1.2:.2f}</Leading></Properties></ParagraphStyle>')
    files["Resources/Styles.xml"] = HDR + f'''<idPkg:Styles {PKG}>
<RootCharacterStyleGroup Self="uCharGroup"><CharacterStyle Self="CharacterStyle/$ID/[No character style]" Imported="false" Name="$ID/[No character style]"/></RootCharacterStyleGroup>
<RootParagraphStyleGroup Self="uParaGroup">
<ParagraphStyle Self="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[No paragraph style]" Imported="false" NextStyle="ParagraphStyle/$ID/[No paragraph style]" KeyboardShortcut="0 0" FontStyle="Regular" PointSize="12" FillColor="Color/Black" AppliedLanguage="$ID/Russian"><Properties><AppliedFont type="string">{FAMILY}</AppliedFont><Leading type="enumeration">Auto</Leading></Properties></ParagraphStyle>
<ParagraphStyle Self="ParagraphStyle/$ID/NormalParagraphStyle" Name="$ID/NormalParagraphStyle" Imported="false" NextStyle="ParagraphStyle/$ID/NormalParagraphStyle" KeyboardShortcut="0 0"><Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn><PreviewColor type="enumeration">Nothing</PreviewColor></Properties></ParagraphStyle>
{ps}
</RootParagraphStyleGroup>
<RootCellStyleGroup Self="uCellGroup"><CellStyle Self="CellStyle/$ID/[None]" AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[None]"/></RootCellStyleGroup>
<RootTableStyleGroup Self="uTableGroup"><TableStyle Self="TableStyle/$ID/[No table style]" Name="$ID/[No table style]"/><TableStyle Self="TableStyle/$ID/[Basic Table]" Name="$ID/[Basic Table]"><Properties><BasedOn type="string">$ID/[No table style]</BasedOn></Properties></TableStyle></RootTableStyleGroup>
<RootObjectStyleGroup Self="uObjGroup">
<ObjectStyle Self="ObjectStyle/$ID/[None]" Name="$ID/[None]" AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0"/>
<ObjectStyle Self="ObjectStyle/$ID/[Normal Graphics Frame]" Name="$ID/[Normal Graphics Frame]" AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0"><Properties><BasedOn type="object">ObjectStyle/$ID/[None]</BasedOn></Properties></ObjectStyle>
<ObjectStyle Self="ObjectStyle/$ID/[Normal Text Frame]" Name="$ID/[Normal Text Frame]" AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0"><Properties><BasedOn type="object">ObjectStyle/$ID/[None]</BasedOn></Properties></ObjectStyle>
</RootObjectStyleGroup>
</idPkg:Styles>'''
    files["Resources/Preferences.xml"] = HDR + f'''<idPkg:Preferences {PKG}>
<DocumentPreference PageHeight="{PTH:.4f}" PageWidth="{PTW:.4f}" PagesPerDocument="{len(pages)}" FacingPages="false" DocumentBleedTopOffset="0" DocumentBleedBottomOffset="0" DocumentBleedInsideOrLeftOffset="0" DocumentBleedOutsideOrRightOffset="0" DocumentBleedUniformSize="true" AllowPageShuffle="true" OverprintBlack="true" PageBinding="LeftToRight" ColumnDirection="Horizontal" Intent="PrintIntent" PageOrientation="Portrait"><Properties><PageSize type="string">A4</PageSize></Properties></DocumentPreference>
{MARG}
<ViewPreference HorizontalMeasurementUnits="Millimeters" VerticalMeasurementUnits="Millimeters" RulerOrigin="PageOrigin" ShowRulers="true" ShowFrameEdges="true" CursorKeyIncrement="0.7087" GuideSnaptoZone="4" StrokeMeasurementUnits="Points" TypographicMeasurementUnits="Points" TextSizeMeasurementUnits="Points" PrintDialogMeasurementUnits="Millimeters" LineMeasurementUnits="Points" PointsPerInch="72"/>
<TextDefault FontStyle="Regular" PointSize="12" AppliedLanguage="$ID/Russian"><Properties><AppliedFont type="string">{FAMILY}</AppliedFont></Properties></TextDefault>
</idPkg:Preferences>'''
    files["XML/Tags.xml"] = HDR + f'<idPkg:Tags {PKG}><XMLTag Self="XMLTag/Root" Name="Root"><Properties><TagColor type="enumeration">LightBlue</TagColor></Properties></XMLTag></idPkg:Tags>'
    files["XML/BackingStory.xml"] = HDR + f'<idPkg:BackingStory {PKG}><XmlStory Self="uBackingStory" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n"><XMLElement Self="uRootXML" MarkupTag="XMLTag/Root"/><ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle"><CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"/></ParagraphStyleRange></XmlStory></idPkg:BackingStory>'
    files["META-INF/container.xml"] = HDR + '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="designmap.xml" media-type="text/xml"/></rootfiles></container>'
    srefs = "".join(f'<idPkg:Story src="Stories/Story_{s}.xml"/>' for s in stories)
    spreads = "".join(f'<idPkg:Spread src="Spreads/Spread_uSpread{i}.xml"/>' for i in range(1, len(pages) + 1))
    files["designmap.xml"] = HDR + AID + (
        f'<Document xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="8.0" Self="d" '
        f'StoryList="{" ".join(stories)} uBackingStory" ZeroPoint="0 0" ActiveLayer="{LT}" '
        f'CMYKProfile="Coated FOGRA39 (ISO 12647-2:2004)" RGBProfile="sRGB IEC61966-2.1" SolidColorIntent="UseColorSettings" '
        f'AfterBlendingIntent="UseColorSettings" DefaultImageIntent="UseColorSettings" RGBPolicy="PreserveEmbeddedProfiles" '
        f'CMYKPolicy="CombinationOfPreserveAndSafeCmyk" AccurateLABSpots="false">'
        f'<idPkg:Graphic src="Resources/Graphic.xml"/><idPkg:Fonts src="Resources/Fonts.xml"/>'
        f'<idPkg:Styles src="Resources/Styles.xml"/><idPkg:Preferences src="Resources/Preferences.xml"/><idPkg:Tags src="XML/Tags.xml"/>'
        f'<Layer Self="{LG}" Name="Линии и рамки" Visible="true" Locked="false" IgnoreWrap="false" ShowGuides="true" LockGuides="false" UI="true" Expendable="true" Printable="true"><Properties><LayerColor type="enumeration">LightBlue</LayerColor></Properties></Layer>'
        f'<Layer Self="{LT}" Name="Текст" Visible="true" Locked="false" IgnoreWrap="false" ShowGuides="true" LockGuides="false" UI="true" Expendable="true" Printable="true"><Properties><LayerColor type="enumeration">Red</LayerColor></Properties></Layer>'
        f'<idPkg:MasterSpread src="MasterSpreads/MasterSpread_uMasterA.xml"/>{spreads}'
        f'<Section Self="uSection1" Length="{len(pages)}" Name="" ContinueNumbering="false" IncludeSectionPrefix="false" '
        f'PageNumberStyle="Arabic" PageStart="uPage1" SectionPrefix="" Marker="" PageNumberStart="1"/>'
        f'<idPkg:BackingStory src="XML/BackingStory.xml"/>{srefs}</Document>')
    if os.path.exists(path): os.remove(path)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.adobe.indesign-idml-package", compress_type=zipfile.ZIP_STORED)
        for name, data in files.items():
            z.writestr(name, data.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
