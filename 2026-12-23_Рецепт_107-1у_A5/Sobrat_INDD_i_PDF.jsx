// Рецепт 107-1/у: открывает IDML, подставляет установленную Прагматику, сохраняет .indd и PDF.
#target indesign
(function () {
    var dir = File($.fileName).parent;
    var src = File(dir + "/Recept_107-1u_A5.idml");
    if (!src.exists) src = File.openDialog("Укажите Recept_107-1u_A5.idml", "*.idml");
    if (!src) return;

    // --- ищем Прагматику среди установленных шрифтов ---
    var fonts = app.fonts.everyItem().getElements(), prag = [];
    for (var i = 0; i < fonts.length; i++) {
        var fam = "", sty = "";
        try { fam = fonts[i].fontFamily; sty = fonts[i].fontStyleName; } catch (e) { continue; }
        if (/pragmatica|прагматика/i.test(fam) && !/cond|narrow|ext|wide|slab|serif/i.test(fam)) prag.push(fonts[i]);
    }
    if (!prag.length) { alert("Прагматика не найдена среди установленных шрифтов.\nУстановите Pragmatica (ParaType) и запустите скрипт снова."); return; }
    function pick(rx, notRx) {
        for (var k = 0; k < rx.length; k++)
            for (var j = 0; j < prag.length; j++) {
                var s = prag[j].fontStyleName;
                if (rx[k].test(s) && !(notRx && notRx.test(s))) return prag[j];
            }
        return null;
    }
    var fBook = pick([/^book$/i, /^regular$/i, /^roman$/i, /^normal$/i, /^plain$/i]);
    var fBold = pick([/^bold$/i, /^demi/i, /^medium$/i]);
    var fObl  = pick([/^book ?(oblique|italic)$/i, /^(oblique|italic)$/i, /^regular ?(oblique|italic)$/i], /bold|medium|light/i);
    if (!fBook) fBook = prag[0];
    if (!fBold) fBold = fBook;
    if (!fObl)  fObl = fBook;

    var doc = app.open(src);
    var map = { "Book": fBook, "Bold": fBold, "Book Oblique": fObl };
    var ps = doc.allParagraphStyles;
    for (var p = 0; p < ps.length; p++) {
        var st;
        try { st = ps[p].fontStyle; } catch (e) { continue; }
        var f = map[st] || fBook;
        try { ps[p].appliedFont = f; } catch (e) {}
    }
    // локальные переопределения начертания в тексте (если есть)
    var stories = doc.stories.everyItem().getElements();
    for (var s = 0; s < stories.length; s++) {
        var ranges = stories[s].textStyleRanges.everyItem().getElements();
        for (var r = 0; r < ranges.length; r++) {
            var cur = ranges[r].fontStyle;
            if (map[cur]) { try { ranges[r].appliedFont = map[cur]; } catch (e) {} }
        }
    }
    // проверка на выпадающий текст
    var over = 0, tf = doc.textFrames.everyItem().getElements();
    for (var t = 0; t < tf.length; t++) if (tf[t].overflows) {
        over++;
        var j = tf[t].paragraphs[0].justification;
        var tfp = tf[t].textFramePreferences;
        tfp.autoSizingReferencePoint = (j == Justification.RIGHT_ALIGN) ? AutoSizingReferenceEnum.RIGHT_CENTER_POINT :
            (j == Justification.CENTER_ALIGN) ? AutoSizingReferenceEnum.CENTER_POINT : AutoSizingReferenceEnum.LEFT_CENTER_POINT;
        tfp.autoSizingType = AutoSizingTypeEnum.WIDTH_ONLY;
    }

    var base = src.fsName.replace(/\.idml$/i, "");
    doc.save(File(base + ".indd"));
    var preset = null, names = ["[High Quality Print]", "[Высококачественная печать]", "[Press Quality]", "[Полиграфия высокого качества]"];
    for (var n = 0; n < names.length && !preset; n++) { try { var pr = app.pdfExportPresets.itemByName(names[n]); pr.name; preset = pr; } catch (e) {} }
    if (preset) doc.exportFile(ExportFormat.PDF_TYPE, File(base + ".pdf"), false, preset);
    else doc.exportFile(ExportFormat.PDF_TYPE, File(base + ".pdf"), false);
    alert("Готово.\nШрифты: " + fBook.name + " / " + fBold.name + " / " + fObl.name +
          (over ? "\nРасширено фреймов с выпадающим текстом: " + over : "") +
          "\n\n" + base + ".indd\n" + base + ".pdf");
})();
