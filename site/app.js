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

  var SETUP = [
    "import sys, os, json",
    "sys.path.insert(0, '/rabaa')",
    "os.chdir('/rabaa')",
    "import lang",
    "",
    "def _offline(self, node, args):",
    "    self.err(node, 'الشبكة مش متاحة في المتصفح.',",
    "             'تشغيل على جهازك',",
    "             'نزّل اللغة وشغّل البرنامج عندك عشان https_get يشتغل.')",
    "",
    "lang.Interp._bi_https_get = _offline",
    "lang.Interp._bi_http_get = _offline",
    "lang.Interp._bi_call_c = _offline",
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

  function load() {
    if (loading) { return loading; }
    loading = (async function () {
      await loadScript(PYODIDE_URL + "pyodide.js");
      var py = await loadPyodide({ indexURL: PYODIDE_URL });
      py.FS.mkdirTree("/rabaa/keywords");

      var list = JSON.parse(await fetchText("vendor/files.json"));
      var paths = RUNTIME.concat(list);
      for (var i = 0; i < paths.length; i++) {
        var path = paths[i];
        if (path.indexOf("vendor/") !== 0) { path = "vendor/" + path; }
        var text = await fetchText(path);
        var target = "/rabaa/" + path.replace("vendor/", "");
        var slash = target.lastIndexOf("/");
        if (slash > 0) { py.FS.mkdirTree(target.slice(0, slash)); }
        py.FS.writeFile(target, text);
      }
      py.runPython(SETUP);
      return py;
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

  return { load: load, run: run, manifest: manifest };
})();
