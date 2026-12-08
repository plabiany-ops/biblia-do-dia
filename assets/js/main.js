/* Bíblia do dia — escolhe o trecho pela data (America/Campo_Grande).
   O pool de trechos vem de data/versiculos-do-dia.json, gerado por
   scripts/extrair_biblia.py a partir do PDF local.
   Também controla: tema de cor (4 opções) e idioma da interface (pt/en).
   Os versículos em si permanecem em português (Almeida); o idioma
   traduz apenas a interface da página. */
(function () {
  "use strict";

  var TZ = "America/Campo_Grande";
  var DATA_URL = "data/versiculos-do-dia.json";
  var DAY_MS = 86400000;

  /* ---------- Textos da interface (pt/en) ---------- */

  var STR = {
    pt: {
      tituloPagina: "Bíblia do dia — um trecho por dia",
      metaDescricao: "Um trecho da Bíblia por dia — Salmos, Provérbios, Evangelhos e outros livros. O texto vem de um PDF local da Bíblia (Almeida Revista e Corrigida), extraído automaticamente e exibido sem notas de estudo.",
      marcaNome: "Bíblia", marcaDoDia: "do dia", marcaAria: "Voltar ao trecho de hoje",
      navPrincipal: "Navegação principal", navHoje: "Trecho de hoje",
      navUltimos: "Últimos dias", navSobre: "Como funciona",
      temaGrupo: "Tema de cor", temaPadrao: "Padrão", temaPreto: "Preto",
      temaVerde: "Verde", temaAzul: "Azul", idiomaAria: "Switch to English",
      dataCarregando: "Carregando o trecho de hoje…",
      tituloInicial: "Um trecho por dia",
      buscando: "Buscando o trecho na página…",
      copiar: "Copiar trecho", compartilhar: "Compartilhar no WhatsApp",
      outroTrecho: "Ver outro trecho", voltarHoje: "Voltar para hoje",
      copiado: "Trecho copiado.",
      copiarFalhou: "Não consegui copiar automaticamente — selecione o texto acima.",
      trechoDeHoje: "Trecho de hoje", trechoDe: "Trecho de ",
      outroTitulo: "Outro trecho", trechoSorteado: "Trecho sorteado só para agora",
      dataEscolhida: "data escolhida",
      diasAnterioresOlho: "Dias anteriores", ultimosTitulo: "Nos últimos dias",
      ultimosIntro: "Cada dia, a página escolhe um trecho diferente pela data. Toque em um dos dias anteriores para reler o trecho daquela data.",
      carregandoAnteriores: "Carregando os dias anteriores…",
      comoFuncionaOlho: "Como funciona", sobreTitulo: "Um versículo ou salmo por dia",
      sobreIntro: "Todo dia, a Bíblia do dia mostra <strong>um versículo ou um salmo</strong> — isto é, um trecho da Bíblia: um versículo, um salmo inteiro ou alguns versículos seguidos. É sempre <strong>um só trecho por dia</strong>, o mesmo para todo mundo que abrir a página naquele dia — e diferente do dia anterior.",
      fonteNota: "Texto: Almeida Revista e Corrigida (edição Revista e Corrigida de 1914, revisão de 2015), conforme o PDF local. As notas de estudo, referências cruzadas e auxílios editoriais dessa edição não são reproduzidos aqui — somente o texto dos versículos. Os trechos em inglês usam a World English Bible (domínio público).",
      rodapeTexto: "Bíblia do dia — um trecho por dia, extraído automaticamente de um PDF local da Bíblia.",
      rodapeDados: "Dados dos trechos (JSON)", rodapeRepo: "Repositório no GitHub",
      versiculoTitulo: "Versículo", lerTrechoDe: "Ler o trecho de",
      erroData: "Não consegui carregar os trechos.",
      erroTitulo: "Tente recarregar a página",
      erroTexto: "O arquivo de dados (data/versiculos-do-dia.json) não pôde ser lido."
    },
    en: {
      tituloPagina: "Bible of the day — one passage a day",
      metaDescricao: "One Bible passage a day — Psalms, Proverbs, Gospels and other books. The text comes from a local Bible PDF (Almeida Revised and Corrected), extracted automatically and shown without study notes.",
      marcaNome: "Bible", marcaDoDia: "of the day", marcaAria: "Back to today's passage",
      navPrincipal: "Main navigation", navHoje: "Today's passage",
      navUltimos: "Recent days", navSobre: "How it works",
      temaGrupo: "Color theme", temaPadrao: "Default", temaPreto: "Black",
      temaVerde: "Green", temaAzul: "Blue", idiomaAria: "Mudar para português",
      dataCarregando: "Loading today's passage…",
      tituloInicial: "One passage a day",
      buscando: "Fetching the passage…",
      copiar: "Copy passage", compartilhar: "Share on WhatsApp",
      outroTrecho: "See another passage", voltarHoje: "Back to today",
      copiado: "Passage copied.",
      copiarFalhou: "Could not copy automatically — please select the text above.",
      trechoDeHoje: "Today's passage", trechoDe: "Passage for ",
      outroTitulo: "Another passage", trechoSorteado: "Random passage, just for now",
      dataEscolhida: "chosen date",
      diasAnterioresOlho: "Previous days", ultimosTitulo: "In recent days",
      ultimosIntro: "Each day, the page picks a different passage based on the date. Tap one of the previous days to read that day's passage again.",
      carregandoAnteriores: "Loading previous days…",
      comoFuncionaOlho: "How it works", sobreTitulo: "One verse or psalm a day",
      sobreIntro: "Every day, Bible of the day shows <strong>one verse or one psalm</strong> — that is, a passage from the Bible: a verse, a whole psalm or a few verses in a row. It is always <strong>just one passage per day</strong>, the same for everyone who opens the page that day — and different from the day before. In this mode, the passages are shown in English (World English Bible, public domain).",
      fonteNota: "Text: Almeida Revista e Corrigida (Revised and Corrected edition of 1914, 2015 revision), from the local PDF. This edition's study notes, cross-references and editorial aids are not reproduced here — only the text of the verses. English passages: World English Bible (public domain).",
      rodapeTexto: "Bible of the day — one passage a day, extracted automatically from a local Bible PDF.",
      rodapeDados: "Passage data (JSON)", rodapeRepo: "GitHub repository",
      versiculoTitulo: "Verse", lerTrechoDe: "Read the passage from",
      erroData: "Could not load the passages.",
      erroTitulo: "Please reload the page",
      erroTexto: "The data file (data/versiculos-do-dia.json) could not be read."
    }
  };

  var CAT_EN = {
    "Salmo": "Psalm", "Provérbio": "Proverb", "Evangelho": "Gospel",
    "Epístola": "Epistle", "Velho Testamento": "Old Testament",
    "Atos dos Apóstolos": "Acts of the Apostles", "Apocalipse": "Revelation"
  };

  var LIVRO_EN = {
    "Gênesis": "Genesis", "Êxodo": "Exodus", "Levítico": "Leviticus",
    "Números": "Numbers", "Deuteronômio": "Deuteronomy", "Josué": "Joshua",
    "Juízes": "Judges", "Rute": "Ruth", "1 Samuel": "1 Samuel",
    "2 Samuel": "2 Samuel", "1 Reis": "1 Kings", "2 Reis": "2 Kings",
    "1 Crônicas": "1 Chronicles", "2 Crônicas": "2 Chronicles",
    "Esdras": "Ezra", "Neemias": "Nehemiah", "Ester": "Esther", "Jó": "Job",
    "Salmos": "Psalms", "Provérbios": "Proverbs", "Eclesiastes": "Ecclesiastes",
    "Cantares de Salomão": "Song of Solomon", "Isaías": "Isaiah",
    "Jeremias": "Jeremiah", "Lamentações": "Lamentations",
    "Ezequiel": "Ezekiel", "Daniel": "Daniel", "Oseias": "Hosea", "Joel": "Joel",
    "Amós": "Amos", "Obadias": "Obadiah", "Jonas": "Jonah",
    "Miqueias": "Micah", "Naum": "Nahum", "Habacuque": "Habakkuk",
    "Sofonias": "Zephaniah", "Ageu": "Haggai", "Zacarias": "Zechariah",
    "Malaquias": "Malachi", "Mateus": "Matthew", "Marcos": "Mark",
    "Lucas": "Luke", "João": "John", "Atos dos Apóstolos": "Acts of the Apostles",
    "Romanos": "Romans", "1 Coríntios": "1 Corinthians", "2 Coríntios": "2 Corinthians",
    "Gálatas": "Galatians", "Efésios": "Ephesians", "Filipenses": "Philippians",
    "Colossenses": "Colossians", "1 Tessalonicenses": "1 Thessalonians",
    "2 Tessalonicenses": "2 Thessalonians", "1 Timóteo": "1 Timothy",
    "2 Timóteo": "2 Timothy", "Tito": "Titus", "Filemom": "Philemon",
    "Hebreus": "Hebrews", "Tiago": "James", "1 Pedro": "1 Peter",
    "2 Pedro": "2 Peter", "1 João": "1 John", "2 João": "2 John",
    "3 João": "3 John", "Judas": "Jude", "Apocalipse": "Revelation"
  };

  var TEMA_KEY = {
    padrao: "temaPadrao", preto: "temaPreto", verde: "temaVerde", azul: "temaAzul"
  };
  var TEMAS = ["padrao", "preto", "verde", "azul"];

  /* ---------- Estado ---------- */

  var pool = null;
  var hoje = null;
  var indiceExibido = -1;
  var totalExtraido = null;
  var estadoAtual = null; // {indice, data, modo: "hoje"|"data"|"aleatorio"}
  var idioma = (document.documentElement.lang || "pt-BR").indexOf("en") === 0
    ? "en" : "pt";

  var el = {};
  ["data-hoje", "categoria", "texto-versiculo", "referencia", "btn-copiar",
   "link-whatsapp", "btn-outro", "btn-hoje", "feedback", "pool-info",
   "grade-anteriores", "titulo-hoje", "marca", "nav-principal",
   "grupo-temas", "btn-idioma", "meta-descricao", "meta-og-titulo"]
   .forEach(function (id) { el[id] = document.getElementById(id); });

  var temaBtns = document.querySelectorAll("[data-tema-btn]");

  function t() { return STR[idioma]; }
  function locale() { return idioma === "en" ? "en-US" : "pt-BR"; }

  function salvarOpcao(chave, valor) {
    try { localStorage.setItem(chave, valor); } catch (e) { /* sem persistência */ }
  }

  /* ---------- Tema de cor ----------
     Os cliques são tratados pelo script inline no index.html (dono único,
     funciona mesmo se este arquivo estiver em cache antigo ou falhar).
     Aqui apenas sincronizamos estado/aria a partir do tema atual. */

  function aplicarTema(tema, salvar) {
    if (TEMAS.indexOf(tema) < 0) tema = "padrao";
    document.documentElement.dataset.tema = tema;
    temaBtns.forEach(function (b) {
      var ativo = b.getAttribute("data-tema-btn") === tema;
      b.setAttribute("aria-pressed", ativo ? "true" : "false");
    });
    if (salvar) salvarOpcao("biblia-tema", tema);
  }

  /* ---------- Idioma da interface ---------- */

  function montarMarca() {
    var m = el["marca"];
    if (!m) return;
    while (m.firstChild) m.removeChild(m.firstChild);
    var s = document.createElement("span");
    s.className = "marca-simbolo";
    s.setAttribute("aria-hidden", "true");
    s.textContent = "✦";
    m.appendChild(s);
    m.appendChild(document.createTextNode(" " + t().marcaNome + " "));
    var g = document.createElement("span");
    g.textContent = t().marcaDoDia;
    m.appendChild(g);
    m.setAttribute("aria-label", t().marcaAria);
  }

  function aplicarIdioma(novo, salvar) {
    idioma = novo === "en" ? "en" : "pt";
    var s = t();
    document.documentElement.lang = idioma === "en" ? "en" : "pt-BR";
    document.title = s.tituloPagina;
    if (el["meta-descricao"]) el["meta-descricao"].setAttribute("content", s.metaDescricao);
    if (el["meta-og-titulo"]) el["meta-og-titulo"].setAttribute("content", s.tituloPagina);
    montarMarca();
    if (el["nav-principal"]) {
      el["nav-principal"].setAttribute("aria-label", s.navPrincipal);
    }
    if (el["grupo-temas"]) {
      el["grupo-temas"].setAttribute("aria-label", s.temaGrupo);
    }
    document.querySelectorAll("[data-i18n]").forEach(function (n) {
      var k = n.getAttribute("data-i18n");
      if (s[k] != null) n.textContent = s[k];
    });
    document.querySelectorAll("[data-i18n-html]").forEach(function (n) {
      var k = n.getAttribute("data-i18n-html");
      if (s[k] != null) n.innerHTML = s[k];
    });
    temaBtns.forEach(function (b) {
      var chave = TEMA_KEY[b.getAttribute("data-tema-btn")];
      if (chave && s[chave]) {
        b.setAttribute("aria-label", s[chave]);
        b.setAttribute("title", s[chave]);
      }
    });
    if (el["btn-idioma"]) {
      el["btn-idioma"].textContent = idioma === "en" ? "PT" : "EN";
      el["btn-idioma"].setAttribute("aria-label", s.idiomaAria);
    }
    if (salvar) salvarOpcao("biblia-idioma", idioma);
    if (pool && estadoAtual) {
      mostrar(pool[estadoAtual.indice], estadoAtual.indice, estadoAtual.data,
              estadoAtual.modo === "hoje", estadoAtual.modo);
      atualizarPoolInfo();
      renderizarAnteriores();
    }
  }

  el["btn-idioma"].addEventListener("click", function () {
    aplicarIdioma(idioma === "en" ? "pt" : "en", true);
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
    var dt = new Date(Date.UTC(p.y, p.m - 1, p.d) + n * DAY_MS);
    return { y: dt.getUTCFullYear(), m: dt.getUTCMonth() + 1, d: dt.getUTCDate() };
  }

  function dataValida(y, m, d) {
    if (!y || !m || !d || m < 1 || m > 12 || d < 1 || d > 31) return false;
    var dt = new Date(Date.UTC(y, m - 1, d));
    return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 &&
           dt.getUTCDate() === d;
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
    var dt = new Date(Date.UTC(p.y, p.m - 1, p.d, 12));
    var fmt = new Intl.DateTimeFormat(locale(), {
      timeZone: "UTC", weekday: "long",
      day: "numeric", month: "long", year: "numeric"
    });
    var s = fmt.format(dt);
    if (!comDiaSemana) s = s.replace(/^[^,]+,\s*/, "");
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  /* ---------- Seleção e referência localizada ---------- */

  function indiceParaData(p) {
    var dias = Math.floor(Date.UTC(p.y, p.m - 1, p.d) / DAY_MS);
    var n = dias % pool.length;
    return n < 0 ? n + pool.length : n;
  }

  function referenciaPara(entry) {
    if (idioma !== "en") return entry.referencia;
    var vs = entry.versiculos;
    var nome = LIVRO_EN[entry.livro] || entry.livro;
    var c1 = vs[0].capitulo, v1 = vs[0].versiculo;
    var c2 = vs[vs.length - 1].capitulo, v2 = vs[vs.length - 1].versiculo;
    if (entry.livro === "Salmos") {
      return v1 === v2 ? "Psalm " + c1 + ":" + v1
                       : "Psalm " + c1 + ":" + v1 + "–" + v2;
    }
    if (c1 === c2) {
      return v1 === v2 ? nome + " " + c1 + ":" + v1
                       : nome + " " + c1 + ":" + v1 + "–" + v2;
    }
    return nome + " " + c1 + ":" + v1 + "–" + c2 + ":" + v2;
  }

  function categoriaPara(entry) {
    if (idioma !== "en") return entry.categoria;
    return CAT_EN[entry.categoria] || entry.categoria;
  }

  function textoVersiculo(v) {
    // No modo EN, usa o texto em inglês da WEB; se um dia faltar, cai para o PT.
    return idioma === "en" && v.textoEn ? v.textoEn : v.texto;
  }

  function textoCompleto(entry) {
    return entry.versiculos.map(function (v) { return textoVersiculo(v); }).join(" ") +
           " (" + referenciaPara(entry) + ")";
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
        sup.title = t().versiculoTitulo + " " + v.versiculo;
        box.appendChild(sup);
      }
      box.appendChild(document.createTextNode(textoVersiculo(v)));
    });
  }

  function mostrar(entry, indice, data, ehHoje, modo) {
    indiceExibido = indice;
    estadoAtual = {
      indice: indice, data: data,
      modo: modo || (ehHoje ? "hoje" : "data")
    };
    renderizarVersiculos(entry);

    var cat = categoriaPara(entry);
    if (cat) {
      el["categoria"].textContent = cat;
      el["categoria"].hidden = false;
    } else {
      el["categoria"].hidden = true;
    }
    el["referencia"].textContent = referenciaPara(entry);

    if (estadoAtual.modo === "aleatorio") {
      el["titulo-hoje"].textContent = t().outroTitulo;
      el["data-hoje"].textContent = t().trechoSorteado;
    } else if (ehHoje) {
      el["titulo-hoje"].textContent = t().trechoDeHoje;
      el["data-hoje"].textContent = rotuloData(data, true);
    } else {
      el["titulo-hoje"].textContent = t().trechoDe + rotuloData(data, false);
      el["data-hoje"].textContent =
        rotuloData(data, true) + " · " + t().dataEscolhida;
    }
    el["btn-hoje"].hidden = estadoAtual.modo === "hoje";
    el["feedback"].textContent = "";

    var texto = textoCompleto(entry);
    el["link-whatsapp"].href =
      "https://wa.me/?text=" + encodeURIComponent(texto);
    el["btn-copiar"].dataset.texto = texto;
  }

  function mostrarData(p) {
    var idx = indiceParaData(p);
    mostrar(pool[idx], idx, p, mesmoDia(p, hoje));
  }

  function mostrarHoje() {
    mostrarData(hoje);
  }

  function atualizarPoolInfo() {
    if (!pool) return;
    el["pool-info"].textContent = idioma === "en"
      ? pool.length + " passages extracted from the local PDF — one a day, " +
        "no repeats until the cycle ends. Total extracted: " +
        (totalExtraido || "—") + " verses."
      : pool.length + " trechos extraídos do PDF local — um por dia, " +
        "sem repetir até acabar o ciclo. Total extraído: " +
        (totalExtraido || "—") + " versículos.";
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
        r.textContent = referenciaPara(entry);

        var tx = document.createElement("p");
        tx.className = "card-texto";
        tx.textContent = textoVersiculo(entry.versiculos[0]);

        card.appendChild(d); card.appendChild(r); card.appendChild(tx);
        card.setAttribute("aria-label",
          t().lerTrechoDe + " " + rotuloData(data, false) + ": " +
          referenciaPara(entry));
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
      el["feedback"].textContent = ok ? t().copiado : t().copiarFalhou;
    });
  });

  el["btn-outro"].addEventListener("click", function () {
    if (!pool || pool.length < 2) return;
    var idx;
    do { idx = Math.floor(Math.random() * pool.length); }
    while (idx === indiceExibido);
    mostrar(pool[idx], idx, hoje, false, "aleatorio");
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

  /* ---------- Inicialização e carga ---------- */

  aplicarTema(document.documentElement.dataset.tema || "padrao", false);
  aplicarIdioma(idioma, false);

  fetch(DATA_URL)
    .then(function (resp) {
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      return resp.json();
    })
    .then(function (data) {
      pool = data.trechos;
      if (!pool || !pool.length) throw new Error("pool vazio");
      totalExtraido = data.totalVersiculosExtraidos;
      hoje = hojeEmCampoGrande();
      atualizarPoolInfo();
      var p = dataDoHash();
      if (p) mostrarData(p); else mostrarHoje();
      renderizarAnteriores();
    })
    .catch(function () {
      el["data-hoje"].textContent = t().erroData;
      el["titulo-hoje"].textContent = t().erroTitulo;
      el["texto-versiculo"].textContent = t().erroTexto;
      var grade = el["grade-anteriores"];
      if (grade) grade.textContent = "";
    });
})();
