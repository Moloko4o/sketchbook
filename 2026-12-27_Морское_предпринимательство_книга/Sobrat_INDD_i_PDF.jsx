// Собирает книгу из IDML: проверяет шрифты, подключает рисунки из папки Links, перевёрстывает, при нехватке добавляет
// полосы на мастере «B-Шаблон», обновляет номера в оглавлении и число страниц на обороте, сохраняет .indd и выгружает PDF.
// Запуск: Окно > Утилиты > Сценарии, положить файл в папку пользователя и дважды щёлкнуть.
#target indesign
(function () {
    var dir = File($.fileName).parent, src = File(dir + "/Morskoe_predprinimatelstvo.idml");
    if (!src.exists) src = File.openDialog("Укажите Morskoe_predprinimatelstvo.idml");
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
        // 1а. рисунки
        var lk = doc.links.everyItem().getElements();
        for (i = 0; i < lk.length; i++) {
            var lf = File(dir + "/Links/" + lk[i].name);
            if (lf.exists) { try { lk[i].relink(lf); lk[i].update(); } catch (e1) { msg.push("Не подключён рисунок " + lk[i].name); } }
            else msg.push("Нет файла Links/" + lk[i].name);
        }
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
        // 3а. оглавление: запись i – абзац i + 2 основной истории, метка toc_NNN стоит в заголовке
        var ch = 0;
        for (var pass = 0; pass < 2; pass++) {
            var n = doc.hyperlinkTextDestinations.length;
            for (i = 0; i < n; i++) {
                var nm = "toc_" + ("00" + i).slice(-3), h = doc.hyperlinkTextDestinations.itemByName(nm);
                if (!h.isValid) continue;
                var pn = h.destinationText.parentTextFrames[0].parentPage.name, par = story.paragraphs[i + 2], tx = String(par.contents), k = tx.lastIndexOf("\t");
                var old = tx.substring(k + 1).replace(/[\r\n]/g, "");
                if (k > 0 && old !== pn && old.length) {
                    par.characters.itemByRange(k + 1, k + old.length).contents = pn; ch++;
                }
            }
            story.recompose();
        }
        // 3б. число страниц в библиографическом описании
        app.findGrepPreferences = NothingEnum.NOTHING; app.changeGrepPreferences = NothingEnum.NOTHING;
        app.findGrepPreferences.findWhat = "(?<=, 2027\\.\\x{00A0}\\x{2013} )\\d+(?=.с\\.)";
        app.changeGrepPreferences.changeTo = String(doc.pages.length); doc.changeGrep();
        app.findGrepPreferences = NothingEnum.NOTHING; app.changeGrepPreferences = NothingEnum.NOTHING;
        if (doc.pages.length % 4) msg.push("Внимание: полос " + doc.pages.length + ", это не кратно 4. Нужна подгонка трекингом.");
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
        msg.unshift("Готово: Morskoe_predprinimatelstvo.indd и Morskoe_predprinimatelstvo_InDesign.pdf\nПолос: " + doc.pages.length + " (добавлено " + added + ", убрано " + removed + ")\nНомеров в оглавлении исправлено: " + ch);
    } catch (e) { msg.push("Ошибка: " + e.message + " (строка " + e.line + ")"); }
    app.scriptPreferences.measurementUnit = oldUnit; app.scriptPreferences.enableRedraw = oldRedraw;
    alert(msg.join("\n\n"));
})();
