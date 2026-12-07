/* Bíblia do dia — escolhe o trecho pela data (America/Campo_Grande).
   O pool de trechos vem de data/versiculos-do-dia.json, gerado por
   scripts/extrair_biblia.py a partir do PDF local. */
(function () {
  "use strict";

  var TZ = "America/Campo_Grande";
  var DATA_URL = "data/versiculos-do-dia.json";
  var DAY_MS = 86400000;

  var pool = null;
  var hoje = null;         // {y, m, d} de hoje no fuso da página
  var indiceExibido = -1;  // índice no pool atualmente na tela

  var el = {};
  ["data-hoje", "categoria", "texto-versiculo", "referencia", "btn-copiar",
   "link-whatsapp", "btn-outro", "btn-hoje", "feedback", "pool-info",
   "grade-anteriores", "titulo-hoje"].forEach(function (id) {
    el[id] = document.getElementById(id);
  });

  /* ---------- Datas ---------- */

  function partesEm(fuso, data) {
    var partes = {};
    new Intl.DateTimeFormat("en-CA", {
      timeZone: fuso, year: "numeric", month: "2-digit", day: "2-digit"
    }).formatToParts(data).forEach(function (p) {
      if (p.type !== "literal") partes[p.type] = parseInt(p.value, 10);
    });
    return { y: partes.year, m: partes.month, d: partes.day };
  }

  function hojeEmCampoGrande() {
    return partesEm(TZ, new Date());
  }

  function somarDias(p, n) {
    var t = new Date(Date.UTC(p.y, p.m - 1, p.d) + n * DAY_MS);
    return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate() };
  }

  function dataValida(y, m, d) {
    if (!y || !m || !d || m < 1 || m > 12 || d < 1 || d > 31) return false;
    var t = new Date(Date.UTC(y, m - 1, d));
    return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 &&
           t.getUTCDate() === d;
  }

  function dataDoHash() {
    var m = /#d=(\d{4})-(\d{2})-(\d{2})/.exec(window.location.hash || "");
    if (!m) return null;
    var p = { y: +m[1], m: +m[2], d: +m[3] };
    return dataValida(p.y, p.m, p.d) ? p : null;
  }

  function chaveData(p) {
    function pad(n) { return String(n).padStart(2, "0"); }
    return p.y + "-" + pad(p.m) + "-" + pad(p.d);
  }

  function mesmoDia(a, b) {
    return a && b && a.y === b.y && a.m === b.m && a.d === b.d;
  }

  function rotuloData(p, comDiaSemana) {
    var t = new Date(Date.UTC(p.y, p.m - 1, p.d, 12));
    var fmt = new Intl.DateTimeFormat("pt-BR", {
      timeZone: "UTC", weekday: "long",
      day: "numeric", month: "long", year: "numeric"
    });
    var s = fmt.format(t);
    if (!comDiaSemana) s = s.replace(/^[^,]+,\s*/, "");
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  /* ---------- Seleção do trecho ---------- */

  function indiceParaData(p) {
    var dias = Math.floor(Date.UTC(p.y, p.m - 1, p.d) / DAY_MS);
    var n = dias % pool.length;
    return n < 0 ? n + pool.length : n;
  }

  function textoCompleto(entry) {
    return entry.versiculos.map(function (v) { return v.texto; }).join(" ") +
           " (" + entry.referencia + ")";
  }

  /* ---------- Renderização ---------- */

  function renderizarVersiculos(entry) {
    var box = el["texto-versiculo"];
    while (box.firstChild) box.removeChild(box.firstChild);
    var unico = entry.versiculos.length === 1;
    entry.versiculos.forEach(function (v, i) {
      if (i > 0) box.appendChild(document.createTextNode(" "));
      if (!unico) {
        var sup = document.createElement("sup");
        sup.textContent = v.versiculo;
        sup.title = "Versículo " + v.versiculo;
        box.appendChild(sup);
      }
      box.appendChild(document.createTextNode(v.texto));
    });
  }

  function mostrar(entry, indice, data, ehHoje) {
    indiceExibido = indice;
    renderizarVersiculos(entry);

    if (entry.categoria) {
      el["categoria"].textContent = entry.categoria;
      el["categoria"].hidden = false;
    } else {
      el["categoria"].hidden = true;
    }
    el["referencia"].textContent = entry.referencia;
    el["titulo-hoje"].textContent = ehHoje ? "Trecho de hoje" : "Trecho de " +
      rotuloData(data, false);
    el["data-hoje"].textContent = ehHoje
      ? rotuloData(data, true)
      : rotuloData(data, true) + " · " + pathnameHoje();
    el["btn-hoje"].hidden = ehHoje;
    el["feedback"].textContent = "";

    var texto = textoCompleto(entry);
    el["link-whatsapp"].href =
      "https://wa.me/?text=" + encodeURIComponent(texto);
    el["btn-copiar"].dataset.texto = texto;
  }

  function pathnameHoje() {
    return mesmoDia(hoje, hojeEmCampoGrande()) ? "hoje" : "data escolhida";
  }

  function mostrarData(p) {
    var idx = indiceParaData(p);
    mostrar(pool[idx], idx, p, mesmoDia(p, hoje));
  }

  function mostrarHoje() {
    mostrarData(hoje);
  }

  function renderizarAnteriores() {
    var grade = el["grade-anteriores"];
    while (grade.firstChild) grade.removeChild(grade.firstChild);
    for (var i = 1; i <= 6; i++) {
      var p = somarDias(hoje, -i);
      (function (data) {
        var entry = pool[indiceParaData(data)];
        var card = document.createElement("button");
        card.type = "button";
        card.className = "card";

        var d = document.createElement("p");
        d.className = "card-data";
        d.textContent = rotuloData(data, false);

        var r = document.createElement("p");
        r.className = "card-ref";
        r.textContent = entry.referencia;

        var t = document.createElement("p");
        t.className = "card-texto";
        t.textContent = entry.versiculos[0].texto;

        card.appendChild(d); card.appendChild(r); card.appendChild(t);
        card.setAttribute("aria-label",
          "Ler o trecho de " + rotuloData(data, false) + ": " + entry.referencia);
        card.addEventListener("click", function () {
          window.location.hash = "d=" + chaveData(data);
          document.getElementById("hoje")
            .scrollIntoView({ behavior: "smooth", block: "start" });
        });
        grade.appendChild(card);
      })(p);
    }
  }

  /* ---------- Ações ---------- */

  function copiarTexto(texto, done) {
    function fim(ok) { done(ok); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(texto).then(
        function () { fim(true); }, function () { fim(false); });
      return;
    }
    var ta = document.createElement("textarea");
    ta.value = texto;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    fim(ok);
  }

  el["btn-copiar"].addEventListener("click", function () {
    copiarTexto(el["btn-copiar"].dataset.texto || "", function (ok) {
      el["feedback"].textContent = ok
        ? "Trecho copiado."
        : "Não consegui copiar automaticamente — selecione o texto acima.";
    });
  });

  el["btn-outro"].addEventListener("click", function () {
    if (!pool || pool.length < 2) return;
    var idx;
    do { idx = Math.floor(Math.random() * pool.length); }
    while (idx === indiceExibido);
    mostrar(pool[idx], idx, hoje, false);
    el["titulo-hoje"].textContent = "Outro trecho";
    el["data-hoje"].textContent = "Trecho sorteado só para agora";
  });

  el["btn-hoje"].addEventListener("click", function () {
    if (window.location.hash.indexOf("#d=") === 0) {
      history.replaceState(null, "", "#hoje");
    }
    mostrarHoje();
  });

  window.addEventListener("hashchange", function () {
    if (!pool) return;
    if (window.location.hash.indexOf("#d=") === 0) {
      var p = dataDoHash();
      if (p) { mostrarData(p); return; }
    }
    if (window.location.hash === "#hoje" || window.location.hash === "") {
      mostrarHoje();
    }
  });

  /* ---------- Carga ---------- */

  fetch(DATA_URL)
    .then(function (resp) {
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      return resp.json();
    })
    .then(function (data) {
      pool = data.trechos;
      if (!pool || !pool.length) throw new Error("pool vazio");
      hoje = hojeEmCampoGrande();
      el["pool-info"].textContent =
        pool.length + " trechos extraídos do PDF local — um por dia, " +
        "sem repetir até acabar o ciclo. Total extraído: " +
        (data.totalVersiculosExtraidos || "—") + " versículos.";
      var p = dataDoHash();
      if (p) mostrarData(p); else mostrarHoje();
      renderizarAnteriores();
    })
    .catch(function () {
      el["data-hoje"].textContent = "Não consegui carregar os trechos.";
      el["titulo-hoje"].textContent = "Tente recarregar a página";
      el["texto-versiculo"].textContent =
        "O arquivo de dados (data/versiculos-do-dia.json) não pôde ser lido.";
      var grade = el["grade-anteriores"];
      if (grade) grade.textContent = "";
    });
})();
