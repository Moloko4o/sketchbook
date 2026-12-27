// Собирает пробу из IDML: проверяет шрифты, перевёрстывает, при нехватке добавляет полосу на мастере «B-Шаблон»,
// сохраняет .indd и выгружает PDF.
// Запуск: Окно > Утилиты > Сценарии, положить файл в папку пользователя и дважды щёлкнуть.
#target indesign
(function () {
    var dir = File($.fileName).parent, src = File(dir + "/Morskoe_predprinimatelstvo_proba.idml");
    if (!src.exists) src = File.openDialog("Укажите Morskoe_predprinimatelstvo_proba.idml");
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
        var story = null, ss = doc.stories.everyItem().getElements();
        for (i = 0; i < ss.length; i++) if (ss[i].textContainers.length > 5) story = ss[i];
        story.recompose();
        var added = 0, removed = 0;
        while (story.overflows && added < 60) {
            var last = story.textContainers[story.textContainers.length - 1], pg = last.parentPage, b = pg.bounds, m = pg.marginPreferences;
            var np = doc.pages.add(LocationOptions.AFTER, pg); np.appliedMaster = pg.appliedMaster;
            var nb = np.bounds, tf = np.textFrames.add();
            tf.geometricBounds = [nb[0] + 42.5197, nb[3] - (np.side == PageSideOptions.LEFT_HAND ? 56.6929 : 48.1890) - 433.7008, nb[0] + 702.9921, nb[3] - (np.side == PageSideOptions.LEFT_HAND ? 56.6929 : 48.1890)];
            last.nextTextFrame = tf; added++; story.recompose();
            if (tf.characters.length === 0) { np.remove(); added--; msg.push("Текст не помещается, проверьте таблицу после полосы " + pg.name); break; }
        }
        // 3. убрать пустые полосы в конце основного текста
        while (true) {
            var c = story.textContainers, l = c[c.length - 1];
            if (c.length < 2 || l.characters.length > 0) break;
            l.parentPage.remove(); removed++;
        }
        // 4. переполнения
        var ov = [], fr = doc.stories.everyItem().getElements();
        for (i = 0; i < fr.length; i++) if (fr[i].overflows) ov.push(fr[i].textContainers.length && fr[i].textContainers[0].parentPage ? fr[i].textContainers[0].parentPage.name : "?");
        if (ov.length) msg.push("Не помещается текст, полосы: " + ov.join(", "));
        doc.textPreferences.smartTextReflow = smart;
        // 5. сохранить и выгрузить
        var base = src.fsName.replace(/\.idml$/i, "");
        doc.save(File(base + ".indd"));
        var preset = null, names = ["[High Quality Print]", "[Высококачественная печать]", "[Press Quality]", "[Полиграфия высокого качества]"];
        for (i = 0; i < names.length && !preset; i++) { try { var p = app.pdfExportPresets.itemByName(names[i]); p.name; preset = p; } catch (e) {} }
        app.pdfExportPreferences.pageRange = PageRange.ALL_PAGES;
        if (preset) doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false, preset); else doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false);
        msg.unshift("Готово: Morskoe_predprinimatelstvo_proba.indd и Morskoe_predprinimatelstvo_proba_InDesign.pdf\nПолос: " + doc.pages.length + " (добавлено " + added + ", убрано " + removed + ")");
    } catch (e) { msg.push("Ошибка: " + e.message + " (строка " + e.line + ")"); }
    app.scriptPreferences.measurementUnit = oldUnit; app.scriptPreferences.enableRedraw = oldRedraw;
    alert(msg.join("\n\n"));
})();
