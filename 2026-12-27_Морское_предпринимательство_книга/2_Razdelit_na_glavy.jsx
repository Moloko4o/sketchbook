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
    function toc(doc, st) {                              // номера в оглавлении: строка таблицы i, метка toc_NNN стоит в заголовке
        var ch = 0, n = doc.hyperlinkTextDestinations.length, tb = st.tables.length ? st.tables[0] : null;
        for (var i = 0; i < n; i++) {
            try {
                var h = doc.hyperlinkTextDestinations.itemByName("toc_" + ("00" + i).slice(-3));
                if (!h.isValid) continue;
                var pn = h.destinationText.parentTextFrames[0].parentPage.name;
                if (tb) {                                    // оглавление таблицей
                    var ce = tb.rows[i].cells[1], ol = String(ce.contents);
                    if (ol !== pn) { ce.texts[0].characters.itemByRange(0, ol.length - 1).contents = pn; ch++; }
                } else {                                     // старый файл, оглавление абзацами
                    var par = st.paragraphs[i + 2], tx = String(par.contents), k = tx.lastIndexOf("\t"), old = tx.substring(k + 1).replace(/[\r\n]/g, "");
                    if (k > 0 && old.length && old !== pn) { par.characters.itemByRange(k + 1, k + old.length).contents = pn; ch++; }
                }
            } catch (e) { LOG.push("Оглавление, запись " + (i + 1) + ": " + e.message); }
        }
        return ch;
    }
    function chStyle(doc, name, pr) {                    // символьный стиль, создать если нет
        var s = doc.characterStyles.itemByName(name);
        if (!s.isValid) { s = doc.characterStyles.add({ name: name }); for (var k in pr) try { s[k] = pr[k]; } catch (e) {} }
        return s;
    }
    function setNum(tx, i, num, HID, NUM) {              // tx – текст, i – место знака сноски; номер стоит сразу за знаком
        var c = tx.characters, n = c.length, a = i + 1, b = a, old = "";
        if (c[i].appliedCharacterStyle.name !== HID.name) c[i].applyCharacterStyle(HID);
        while (b < n && b - a < 5) {
            var q = c[b], z = String(q.contents);
            if (!/^[0-9]$/.test(z) || q.appliedCharacterStyle.name !== NUM.name) break;
            old += z; b++;
        }
        if (old === num) return 0;
        if (old.length) c.itemByRange(a, b - 1).contents = num;
        else { tx.insertionPoints[a].contents = num; c.itemByRange(a, a + num.length - 1).applyCharacterStyle(NUM); }
        return 1;
    }
    function renum(doc, r) {                             // сквозные номера сносок по всей книге, включая сноски в таблицах
        var HID = chStyle(doc, "Сноска автономер (скрыт)", { pointSize: 0.1, fillColor: "None" }), NUM = chStyle(doc, "Номер сноски", { position: Position.SUPERSCRIPT });
        try { doc.footnoteOptions.restartNumbering = FootnoteRestarting.DONT_RESTART; } catch (e) {}
        try { doc.footnoteOptions.footnoteMarkerStyle = HID; } catch (e) {}
        var total = 0, ch = 0;
        for (var i = 0; i < r.length; i++) {
            step("Нумерация сносок: глава " + (i + 1) + " из " + r.length);
            var st = r[i].s, L = [], k, j, f = st.footnotes.everyItem().getElements(), t = st.tables.everyItem().getElements();
            for (k = 0; k < f.length; k++) if (!(f[k].storyOffset.parent instanceof Cell)) L.push({ at: f[k].storyOffset.index, sub: 0, f: f[k], tx: st });
            for (k = 0; k < t.length; k++) {
                var ce = t[k].cells.everyItem().getElements(), p = t[k].storyOffset.index;
                for (j = 0; j < ce.length; j++) {
                    var cf = ce[j].texts[0].footnotes;
                    for (var q = 0; q < cf.length; q++) L.push({ at: p, sub: j * 1000 + q, f: cf[q], tx: ce[j].texts[0] });
                }
            }
            L.sort(function (a, b) { return a.at - b.at || a.sub - b.sub; });
            for (k = 0; k < L.length; k++) L[k].n = String(++total);
            for (k = L.length - 1; k >= 0; k--) {            // с конца, чтобы места знаков не сдвигались
                try {
                    var o = L[k], c1 = setNum(o.tx, o.f.storyOffset.index, o.n, HID, NUM), c2 = setNum(o.f.texts[0], 0, o.n, HID, NUM);
                    if (c1 || c2) ch++;
                } catch (e) { LOG.push("Сноска " + L[k].n + ": " + e.message); }
            }
        }
        LOG.push("Сносок: " + total + ", номеров исправлено: " + ch);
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
        lite(doc); renum(doc, mainStories(doc)); step("Проверяю и сохраняю...");
        if (skip.length) LOG.push("Заголовок не в начале полосы, не отделён: с. " + skip.join(", "));
        LOG.push("Отделено глав: " + done);
        report(doc, out); doc.save();
    } catch (e) { err = e.message + " (строка " + e.line + ")"; }
    back();
    alert(err ? "Остановлено: " + err + "\n\nВаш исходный файл не изменён." : "Готово: " + out.name + "\n\n" + LOG.slice(-3).join("\n"));
})();
