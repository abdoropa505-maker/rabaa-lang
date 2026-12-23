/* محرّك رِباع في المتصفح: بيحمّل Pyodide (بايثون WASM) ويشغّل المفسّر نفسه.
   مفيش كود بيتبعت لأي سيرفر: كل حاجة بتشتغل في التاب. */
var Rabaa = (function () {
  var PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
  var RUNTIME = [
    "vendor/lang.py",
    "vendor/keywords_tables.py",
    "vendor/keywords/ar.json",
    "vendor/keywords/en.json"
  ];

  var loading = null;
  var pyodide = null;
  var baseline = null;   // ملفات الصفحة الأصلية: مسار -> وقت التعديل
  var uploads = [];      // أسماء الملفات اللي الزائر فتحها من جهازه

  /* الشبكة: بنستخدم طلب المتصفح نفسه بدل سوكتات بايثون (مش موجودة في WASM).
     المتصفح هو اللي بيتحقق من شهادة https. القيد الوحيد: السيرفر لازم يسمح
     للمواقع التانية (CORS)، وصفحة https ما تقدرش تطلب http. */
  var SETUP = [
    "import sys, os, json",
    "sys.path.insert(0, '/rabaa')",
    "os.chdir('/rabaa')",
    "import lang",
    "import pyodide.http as _http",
    "",
    "def _browser_get(self, node, args):",
    "    url = args[0]",
    "    if lang.type_of(url) != 'text':",
    "        self.err(node, 'الشبكة بتحتاج رابط نصي.',",
    "                 'نص فيه الرابط',",
    "                 'مثال: call https_get with \"https://example.com/\"')",
    "    if not (url.startswith('https://') or url.startswith('http://')):",
    "        self.err(node, 'الرابط «%s» مش رابط http أو https صحيح.' % url,",
    "                 'رابط زي https://example.com/path',",
    "                 'ابدأ الرابط بـ https:// أو http://.')",
    "    try:",
    "        body = _http.open_url(url).read()",
    "    except Exception as e:",
    "        raise lang.RabaaError(",
    "            node.line,",
    "            'المتصفح ما جابش «%s»: %s' % (url, e),",
    "            'طلب ناجح من المتصفح',",
    "            kind='io',",
    "            fix='السيرفر لازم يسمح للمواقع التانية (CORS)، وصفحة https مش بتقدر تطلب http.')",
    "    if isinstance(body, bytes):",
    "        body = body.decode('utf-8', 'replace')",
    "    if len(body.encode('utf-8')) > lang.HTTP_MAX_BODY:",
    "        self.err(node, 'الرد أكبر من الحد (%d بايت).' % lang.HTTP_MAX_BODY,",
    "                 'رد أصغر من %d بايت' % lang.HTTP_MAX_BODY,",
    "                 'اطلب مسار أصغر.')",
    "    return body",
    "",
    "lang.Interp._bi_https_get = _browser_get",
    "lang.Interp._bi_http_get = _browser_get",
    "",
    "def _no_call_c(self, node, args):",
    "    raise lang.RabaaError(",
    "        node.line,",
    "        'call_c محتاج مكتبة C على جهازك، والمتصفح ما بيشغّلش مكتبات C.',",
    "        'برنامج من غير call_c',",
    "        kind='io',",
    "        fix='شغّل البرنامج على جهازك عشان call_c يشتغل.')",
    "",
    "lang.Interp._bi_call_c = _no_call_c",
    "",
    "def _no_stdin(self, node, args):",
    "    raise lang.RabaaError(node.line,",
    "                          'قراءة من الطرفية مش متاحة في المتصفح.',",
    "                          'برنامج من غير إدخال',",
    "                          kind='io',",
    "                          fix='شغّل البرنامج على جهازك عشان read_line يشتغل.')",
    "",
    "lang.Interp._bi_read_line = _no_stdin",
    "",
    "def _run(code):",
    "    result = lang.run_source(code, 'examples/playground.lang')",
    "    return json.dumps(result, ensure_ascii=False)",
    ""
  ].join("\n");

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var script = document.createElement("script");
      script.src = src;
      script.onload = resolve;
      script.onerror = function () { reject(new Error("تحميل Pyodide فشل")); };
      document.head.appendChild(script);
    });
  }

  async function fetchText(path) {
    var response = await fetch(path, { cache: "force-cache" });
    if (!response.ok) { throw new Error("مش لاقي " + path); }
    return response.text();
  }

  /* كل ملفات نظام الملفات جوه المتصفح، مع وقت تعديل كل ملف */
  function snapshot() {
    var map = {};
    (function walk(dir) {
      var names;
      try { names = pyodide.FS.readdir(dir); } catch (e) { return; }
      for (var i = 0; i < names.length; i++) {
        var name = names[i];
        if (name === "." || name === "..") { continue; }
        var path = dir + "/" + name;
        var stat;
        try { stat = pyodide.FS.stat(path); } catch (e) { continue; }
        if (pyodide.FS.isDir(stat.mode)) {
          walk(path);
        } else {
          map[path] = stat.mtime ? +stat.mtime : 0;
        }
      }
    })("/rabaa");
    return map;
  }

  function load() {
    if (loading) { return loading; }
    loading = (async function () {
      await loadScript(PYODIDE_URL + "pyodide.js");
      pyodide = await loadPyodide({ indexURL: PYODIDE_URL });
      pyodide.FS.mkdirTree("/rabaa/keywords");

      var list = JSON.parse(await fetchText("vendor/files.json"));
      var paths = RUNTIME.concat(list);
      for (var i = 0; i < paths.length; i++) {
        var path = paths[i];
        if (path.indexOf("vendor/") !== 0) { path = "vendor/" + path; }
        var text = await fetchText(path);
        var target = "/rabaa/" + path.replace("vendor/", "");
        var slash = target.lastIndexOf("/");
        if (slash > 0) { pyodide.FS.mkdirTree(target.slice(0, slash)); }
        pyodide.FS.writeFile(target, text);
      }
      pyodide.runPython(SETUP);
      baseline = snapshot();
      return pyodide;
    })();
    return loading;
  }

  async function run(code) {
    var py = await load();
    py.globals.set("__code", code);
    var text = py.runPython("_run(__code)");
    return JSON.parse(text);
  }

  async function manifest() {
    return JSON.parse(await fetchText("vendor/manifest.json"));
  }

  /* ملف من جهاز الزائر: بيتحط في جذر /rabaa، فالبرنامج يقراه باسمه
     (مثال: اقرا_ملف "sales.csv"). */
  function upload(name, bytes) {
    if (!pyodide) { return null; }
    var safe = String(name).split(/[\\/]/).pop()
      .replace(/[^\w.\-\u0600-\u06FF]/g, "_");
    if (!safe) { return null; }
    pyodide.FS.writeFile("/rabaa/" + safe, bytes);
    if (uploads.indexOf(safe) < 0) { uploads.push(safe); }
    return safe;
  }

  function uploaded() { return uploads.slice(); }

  /* الملفات اللي البرنامج كتبها أو غيّرها في التشغيل الأخير */
  function written() {
    if (!pyodide || !baseline) { return []; }
    var now = snapshot();
    var out = [];
    for (var path in now) {
      if (!Object.prototype.hasOwnProperty.call(now, path)) { continue; }
      if (baseline[path] === undefined || now[path] > baseline[path]) {
        out.push({ path: path, name: path.replace(/^\/rabaa\//, "") });
      }
    }
    out.sort(function (a, b) { return a.name < b.name ? -1 : 1; });
    return out;
  }

  function read(path) {
    if (!pyodide) { return null; }
    return pyodide.FS.readFile(path);
  }

  return { load: load, run: run, manifest: manifest, upload: upload,
           uploaded: uploaded, written: written, read: read };
})();
