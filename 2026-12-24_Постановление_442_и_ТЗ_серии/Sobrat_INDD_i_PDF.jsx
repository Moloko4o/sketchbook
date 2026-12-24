// Собирает книгу из PP_442.idml: проверяет шрифты, перевёрстывает, добавляет или убирает полосы,
// обновляет номера в содержании и число страниц в аннотации, сохраняет .indd и выгружает PDF.
// Запуск: Окно > Утилиты > Сценарии, положить файл в папку пользователя и дважды щёлкнуть.
#target indesign
(function () {
    var dir = File($.fileName).parent, src = File(dir + "/PP_442.idml");
    if (!src.exists) src = File.openDialog("Укажите PP_442.idml");
    if (!src) return;
    var oldUnit = app.scriptPreferences.measurementUnit, oldRedraw = app.scriptPreferences.enableRedraw;
    app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
    app.scriptPreferences.enableRedraw = false;
    var msg = [];
    try {
        var doc = app.open(src);
        var smart = doc.textPreferences.smartTextReflow; doc.textPreferences.smartTextReflow = false;
        // 1. шрифты
        var bad = [], f = doc.fonts.everyItem().getElements();
        for (var i = 0; i < f.length; i++) if (f[i].status != FontStatus.INSTALLED) bad.push(f[i].name.replace("\t", " "));
        if (bad.length) msg.push("Не установлены шрифты: " + bad.join(", "));
        // 2. основной текст: добавить полосы, если текст не помещается
        var d0 = doc.hyperlinkTextDestinations.itemByName("toc_00"), story = d0.destinationText.parentStory;
        story.recompose();
        var added = 0, removed = 0;
        while (story.overflows && added < 60) {
            var last = story.textContainers[story.textContainers.length - 1], pg = last.parentPage, b = pg.bounds, m = pg.marginPreferences;
            var np = doc.pages.add(LocationOptions.AFTER, pg); np.appliedMaster = pg.appliedMaster;
            var nb = np.bounds, tf = np.textFrames.add();
            tf.geometricBounds = [nb[0] + 51.0236, nb[1] + 51.0236, nb[0] + 555.5905, nb[3] - 51.0236];
            last.nextTextFrame = tf; added++; story.recompose();
            if (tf.characters.length === 0) { np.remove(); added--; msg.push("Текст не помещается, проверьте таблицу после полосы " + pg.name); break; }
        }
        // 3. убрать пустые полосы в конце основного текста
        while (true) {
            var c = story.textContainers, l = c[c.length - 1];
            if (c.length < 2 || l.characters.length > 0) break;
            l.parentPage.remove(); removed++;
        }
        // 4. кратность четырём: чистые полосы ставятся перед последней
        var guard = 0;
        while (doc.pages.length % 4 !== 0 && guard++ < 4) {
            var w = doc.pages.add(LocationOptions.BEFORE, doc.pages.lastItem()); w.appliedMaster = NothingEnum.NOTHING;
        }
        // 5. содержание
        var toc = null, st = doc.stories.everyItem().getElements();
        for (i = 0; i < st.length; i++) if (st[i].tables.length && st[i].tables[0].columnCount == 2 && String(st[i].tables[0].rows[0].cells[0].contents) == "СОДЕРЖАНИЕ") toc = st[i].tables[0];
        var n = doc.hyperlinkTextDestinations.length, ch = 0;
        for (i = 0; toc && i < n; i++) {
            var h = doc.hyperlinkTextDestinations.itemByName("toc_" + (i < 10 ? "0" : "") + i);
            if (!h.isValid) break;
            var nm = h.destinationText.parentTextFrames[0].parentPage.name, cell = toc.rows[i + 2].cells[1];
            if (String(cell.contents) != nm) { cell.contents = nm; ch++; }
        }
        // 6. число страниц в аннотации
        app.findGrepPreferences = NothingEnum.NOTHING; app.changeGrepPreferences = NothingEnum.NOTHING;
        app.findGrepPreferences.findWhat = "(?<=ЦЕНТРМАГ, 2027\\. – )\\d+";
        app.changeGrepPreferences.changeTo = String(doc.pages.length);
        doc.changeGrep();
        app.findGrepPreferences = NothingEnum.NOTHING; app.changeGrepPreferences = NothingEnum.NOTHING;
        // 7. переполнения
        var ov = [], fr = doc.stories.everyItem().getElements();
        for (i = 0; i < fr.length; i++) if (fr[i].overflows) ov.push(fr[i].textContainers.length && fr[i].textContainers[0].parentPage ? fr[i].textContainers[0].parentPage.name : "?");
        if (ov.length) msg.push("Не помещается текст, полосы: " + ov.join(", "));
        doc.textPreferences.smartTextReflow = smart;
        // 8. сохранить и выгрузить
        var base = src.fsName.replace(/\.idml$/i, "");
        doc.save(File(base + ".indd"));
        var preset = null, names = ["[High Quality Print]", "[Высококачественная печать]", "[Press Quality]", "[Полиграфия высокого качества]"];
        for (i = 0; i < names.length && !preset; i++) { try { var p = app.pdfExportPresets.itemByName(names[i]); p.name; preset = p; } catch (e) {} }
        app.pdfExportPreferences.pageRange = PageRange.ALL_PAGES;
        if (preset) doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false, preset); else doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false);
        msg.unshift("Готово: PP_442.indd и PP_442_InDesign.pdf\nПолос: " + doc.pages.length + " (добавлено " + added + ", убрано " + removed + ")\nНомеров в содержании исправлено: " + ch);
    } catch (e) { msg.push("Ошибка: " + e.message + " (строка " + e.line + ")"); }
    app.scriptPreferences.measurementUnit = oldUnit; app.scriptPreferences.enableRedraw = oldRedraw;
    alert(msg.join("\n\n"));
})();
