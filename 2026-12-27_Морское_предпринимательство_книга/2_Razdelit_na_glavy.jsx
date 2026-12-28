// 2. РАЗДЕЛИТЬ ОТКРЫТЫЙ .indd НА ГЛАВЫ. Для файла, где уже есть ваши правки: одна цепочка на всю книгу
// разбивается на отдельные цепочки по стилю «Заголовок основной». Работает с КОПИЕЙ, ваш файл не меняется.
#target indesign
(function () {
    // ---------- общие функции
    var W = null, LOG = [];
    function step(t) {                                   // окно хода работы + журнал
        LOG.push(t);
        try {
            if (!W) { W = new Window("palette", "Морское предпринимательство"); W.t = W.add("statictext", undefined, t); W.t.preferredSize.width = 460; W.show(); }
            W.t.text = t; W.update();
        } catch (e) {}
    }
    function lite(doc) {                                 // отключить фоновый контроль, он пересчитывает документ при каждой правке
        try { doc.preflightOptions.preflightOff = true; } catch (e) {}
        try { doc.textPreferences.smartTextReflow = false; } catch (e) {}
        try { doc.footnoteOptions.noSplitting = false; } catch (e) {}
        try { doc.viewPreferences.rulerOrigin = RulerOrigin.SPREAD_ORIGIN; doc.zeroPoint = [0, 0]; } catch (e) {}
    }
    function mainStories(doc) {                          // цепочки книги: фреймы с именем OSN или шириной полосы набора
        var r = [], s = doc.stories.everyItem().getElements();
        for (var i = 0; i < s.length; i++) {
            var c = s[i].textContainers;
            if (!c.length || !(c[0] instanceof TextFrame) || !c[0].parentPage) continue;
            if (c[0].name === "OSN" || c.length > 1) r.push({ s: s[i], n: c[0].parentPage.documentOffset });
        }
        r.sort(function (a, b) { return a.n - b.n; });
        return r;
    }
    function put(tf, pg) {                               // фрейм точно по полям полосы
        var b = pg.bounds, left = (pg.side == PageSideOptions.LEFT_HAND), x = b[1] + (left ? 48.189 : 56.6929), g = [b[0] + 42.5197, x, b[0] + 702.9921, x + 433.7008], o = tf.geometricBounds;
        if (Math.abs(o[1] - g[1]) > 0.3 || Math.abs(o[0] - g[0]) > 0.3 || Math.abs(o[3] - g[3]) > 0.3) tf.geometricBounds = g;
    }
    function fit(doc, st, cnt) {                         // одна глава: добавить или убрать полосы
        st.recompose();
        var k = 0;
        while (st.overflows && k < 8) {
            var c = st.textContainers, last = c[c.length - 1], pg = last.parentPage, np = doc.pages.add(LocationOptions.AFTER, pg);
            np.appliedMaster = pg.appliedMaster;
            var tf = np.textFrames.add(); tf.name = "OSN"; put(tf, np);
            last.nextTextFrame = tf; st.recompose(); k++; cnt.add++;
            if (tf.characters.length === 0) { np.remove(); cnt.add--; LOG.push("Не помещается таблица или рисунок после полосы " + pg.name); break; }
        }
        while (st.textContainers.length > 1) {
            var c2 = st.textContainers, l = c2[c2.length - 1];
            if (l.characters.length > 0 || st.overflows) break;
            l.parentPage.remove(); cnt.del++;
        }
    }
    function align(doc) {                                // после вставки полос левые и правые меняются местами
        var r = mainStories(doc);
        for (var i = 0; i < r.length; i++) { var c = r[i].s.textContainers; for (var j = 0; j < c.length; j++) if (c[j].parentPage && c[j].parentPage.documentOffset > 1) put(c[j], c[j].parentPage); }
    }
    function toc(doc, st) {                              // номера в оглавлении: запись i – абзац i + 2, метка toc_NNN стоит в заголовке
        var ch = 0, n = doc.hyperlinkTextDestinations.length;
        for (var i = 0; i < n; i++) {
            try {
                var h = doc.hyperlinkTextDestinations.itemByName("toc_" + ("00" + i).slice(-3));
                if (!h.isValid) continue;
                var pn = h.destinationText.parentTextFrames[0].parentPage.name, par = st.paragraphs[i + 2], tx = String(par.contents), k = tx.lastIndexOf("\t");
                var old = tx.substring(k + 1).replace(/[\r\n]/g, "");
                if (k > 0 && old.length && old !== pn) { par.characters.itemByRange(k + 1, k + old.length).contents = pn; ch++; }
            } catch (e) { LOG.push("Оглавление, запись " + (i + 1) + ": " + e.message); }
        }
        return ch;
    }
    function report(doc, f) {                            // журнал рядом с файлом
        var ov = [], r = doc.stories.everyItem().getElements();
        for (var i = 0; i < r.length; i++) if (r[i].overflows) { var c = r[i].textContainers; ov.push(c.length && c[0].parentPage ? c[0].parentPage.name : "?"); }
        if (ov.length) LOG.push("Не помещается текст, цепочки с полос: " + ov.join(", "));
        LOG.push("Полос: " + doc.pages.length + (doc.pages.length % 4 ? " – НЕ кратно 4, нужна подгонка трекингом" : " – кратно 4"));
        var l = File(f.fsName.replace(/\.indd$/i, "") + "_zhurnal.txt"); l.encoding = "UTF-8"; if (l.open("w")) { l.write(LOG.join("\r\n")); l.close(); }
    }
    var oldU = app.scriptPreferences.measurementUnit, oldR = app.scriptPreferences.enableRedraw, oldI = app.scriptPreferences.userInteractionLevel;
    function back() { app.scriptPreferences.measurementUnit = oldU; app.scriptPreferences.enableRedraw = oldR; app.scriptPreferences.userInteractionLevel = oldI; try { if (W) W.close(); } catch (e) {} }
    if (!app.documents.length) { alert("Откройте файл книги и запустите сценарий ещё раз."); return; }
    var d0 = app.activeDocument;
    if (!d0.saved) { alert("Сначала сохраните файл."); return; }
    var out = File(d0.fullName.fsName.replace(/\.indd$/i, "") + "_po_glavam.indd");
    if (out.exists && !confirm("Файл " + out.name + " уже есть. Заменить?")) return;
    var doc = null, err = "", done = 0, skip = [];
    try {
        app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
        app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
        step("Делаю копию файла..."); d0.saveACopy(out);
        doc = app.open(out); app.scriptPreferences.enableRedraw = false;
        try { doc.preflightOptions.preflightOff = true; } catch (e0) {}
        var i, big = null, s = doc.stories.everyItem().getElements();
        for (i = 0; i < s.length; i++) if (!big || s[i].textContainers.length > big.textContainers.length) big = s[i];
        if (big.textContainers.length < 40) throw new Error("Длинной цепочки нет, книга уже разделена");
        var ps = doc.paragraphStyles.itemByName("Заголовок основной");
        if (!ps.isValid) throw new Error("Нет стиля «Заголовок основной»");
        step("Ищу главы...");
        app.findGrepPreferences = NothingEnum.NOTHING; app.changeGrepPreferences = NothingEnum.NOTHING;
        app.findGrepPreferences.findWhat = "^."; app.findGrepPreferences.appliedParagraphStyle = ps;
        var h = big.findGrep(); app.findGrepPreferences = NothingEnum.NOTHING;
        var cut = [];
        for (i = 0; i < h.length; i++) {
            var tf = h[i].parentTextFrames.length ? h[i].parentTextFrames[0] : null;
            if (!tf || !tf.previousTextFrame) continue;                       // начало цепочки или переполнение
            if (h[i].insertionPoints[0].index - tf.insertionPoints[0].index > 2) { skip.push(tf.parentPage.name); continue; }
            cut.push({ f: tf, at: tf.insertionPoints[0].index });
        }
        for (i = cut.length - 1; i >= 0; i--) {                               // с конца книги
            step("Отделяю главу, осталось " + (i + 1));
            var f = cut[i].f, prev = f.previousTextFrame;
            prev.nextTextFrame = NothingEnum.NOTHING;
            big.characters.itemByRange(cut[i].at, big.characters.length - 1).move(LocationOptions.AT_BEGINNING, f.parentStory);
            var lc = big.characters[-1]; if (lc.contents == "\r") lc.remove();
            f.parentStory.paragraphs[0].startParagraph = StartParagraph.ANYWHERE;
            done++;
        }
        step("Проверяю и сохраняю..."); lite(doc);
        if (skip.length) LOG.push("Заголовок не в начале полосы, не отделён: с. " + skip.join(", "));
        LOG.push("Отделено глав: " + done);
        report(doc, out); doc.save();
    } catch (e) { err = e.message + " (строка " + e.line + ")"; }
    back();
    alert(err ? "Остановлено: " + err + "\n\nВаш исходный файл не изменён." : "Готово: " + out.name + "\n\n" + LOG.slice(-3).join("\n"));
})();
