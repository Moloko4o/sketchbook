// Открывает Prilozhenie_2_Akt_obsledovaniya.idml (лежит рядом со скриптом), сохраняет .indd и выгружает PDF.
#target indesign
(function () {
    var dir = File($.fileName).parent;
    var src = File(dir + "/Prilozhenie_2_Akt_obsledovaniya.idml");
    if (!src.exists) src = File.openDialog("Укажите Prilozhenie_2_Akt_obsledovaniya.idml", "*.idml");
    if (!src) return;
    var doc = app.open(src);
    var over = [];
    for (var k = 0; k < doc.stories.length; k++) if (doc.stories[k].overflows) over.push(doc.stories[k].textContainers[0].name);
    var base = src.fsName.replace(/\.idml$/i, "");
    doc.save(File(base + ".indd"));
    var preset = null, names = ["[High Quality Print]", "[Высококачественная печать]", "[Press Quality]", "[Полиграфия высокого качества]"];
    for (var i = 0; i < names.length && !preset; i++) {
        try { var p = app.pdfExportPresets.itemByName(names[i]); p.name; preset = p; } catch (e) {}
    }
    if (preset) doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false, preset);
    else doc.exportFile(ExportFormat.PDF_TYPE, File(base + "_InDesign.pdf"), false);
    alert("Готово:\n" + base + ".indd\n" + base + "_InDesign.pdf" + (over.length ? "\n\nВНИМАНИЕ, не поместился текст: " + over.join(", ") : "\nВесь текст на месте."));
})();
