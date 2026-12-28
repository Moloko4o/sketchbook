// Открывает все .idml из папки скрипта (журналы № 2 и № 3), сохраняет .indd и выгружает PDF.
#target indesign
(function () {
    var dir = File($.fileName).parent;
    var list = dir.getFiles("*.idml");
    if (!list.length) { alert("Рядом со скриптом нет файлов .idml"); return; }
    var names = ["[High Quality Print]", "[Высококачественная печать]", "[Press Quality]", "[Полиграфия высокого качества]"];
    var preset = null;
    for (var i = 0; i < names.length && !preset; i++) {
        try { var p = app.pdfExportPresets.itemByName(names[i]); p.name; preset = p; } catch (e) {}
    }
    var report = [];
    for (var f = 0; f < list.length; f++) {
        var doc = app.open(list[f]);
        var over = [];
        for (var k = 0; k < doc.stories.length; k++) if (doc.stories[k].overflows) over.push(k);
        var base = list[f].fsName.replace(/\.idml$/i, "");
        doc.save(File(base + ".indd"));
        if (preset) doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false, preset);
        else doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false);
        report.push(list[f].name + ": страниц " + doc.pages.length + (over.length ? ", НЕ ПОМЕСТИЛСЯ ТЕКСТ" : ", всё на месте"));
        doc.close(SaveOptions.NO);
    }
    alert("Готово:\n" + report.join("\n"));
})();
