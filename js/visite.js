/* Visite: Google Analytics parte SOLO dopo «Accetto» nell'avviso sui cookie (stessa evidenza ai due pulsanti; chiudere
   la pagina senza scegliere = nessun conteggio). La scelta resta nel browser (localStorage 'vdp-cookie').
   La pagina progetto.html#visite spiega tutto e ha il pulsante per cambiare scelta (window.vdpCookie()).
   Fuori da vocabolariodelparlamento.it (prove in locale, controlli automatici) Analytics non parte mai;
   con navigator.webdriver (i controlli automatici) l'avviso non si mostra. Modello: avviso di Milano in dati. */
(function () {
  "use strict";
  var ID = "G-HWMM9RZD37", CHIAVE = "vdp-cookie";
  var SITO = /(^|\.)vocabolariodelparlamento\.it$/.test(location.hostname);
  function leggi() { try { return localStorage.getItem(CHIAVE); } catch (e) { return null; } }
  function scrivi(v) { try { localStorage.setItem(CHIAVE, v); } catch (e) { /* niente */ } }
  var partito = false;
  function avvia() {
    if (partito || !SITO) return;
    partito = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("js", new Date());
    window.gtag("config", ID, { allow_google_signals: false, allow_ad_personalization_signals: false });
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + ID;
    document.head.appendChild(s);
  }
  function togliCookie() {
    document.cookie.split(";").forEach(function (c) {
      var n = c.split("=")[0].trim();
      if (!/^_ga/.test(n)) return;
      ["", location.hostname, "." + location.hostname.replace(/^www\./, "")].forEach(function (d) {
        document.cookie = n + "=; Max-Age=0; path=/" + (d ? "; domain=" + d : "");
      });
    });
  }
  var box = null;
  function chiudi() { if (box && box.parentNode) box.parentNode.removeChild(box); box = null; }
  function scegli(v) {
    var prima = leggi();
    scrivi(v);
    chiudi();
    if (v === "si") avvia();
    else {
      window["ga-disable-" + ID] = true; // blocca subito Analytics
      togliCookie();
      if (prima === "si" && partito) location.reload();
    }
  }
  function mostra() {
    if (box || !document.body) return;
    if (!document.getElementById("vdp-ck-stile")) {
      var st = document.createElement("style");
      st.id = "vdp-ck-stile";
      st.textContent =
        "#vdp-ck{position:fixed;left:12px;right:12px;bottom:12px;z-index:2147483000;max-width:560px;margin:0 auto;box-sizing:border-box;" +
        "background:#fff;color:#15181C;border:2px solid #15181C;border-top:5px solid #D2281F;padding:14px 16px;font-size:15px;line-height:1.4;" +
        "box-shadow:0 6px 24px rgba(0,0,0,.18)}" +
        "#vdp-ck p{margin:0 0 12px}" +
        "#vdp-ck a{color:#15181C;text-decoration:underline;text-underline-offset:2px}" +
        "#vdp-ck .vdp-ck-b{display:flex;gap:10px}" +
        "#vdp-ck button{flex:1 1 0;min-height:44px;font:inherit;font-weight:700;cursor:pointer;background:#15181C;color:#fff;border:2px solid #15181C;padding:8px 12px}" +
        "#vdp-ck button:hover{background:#3A3F4A}" +
        "#vdp-ck button:focus-visible{outline:2px solid #D2281F;outline-offset:2px}" +
        "@media print{#vdp-ck{display:none}}";
      document.head.appendChild(st);
    }
    box = document.createElement("div");
    box.id = "vdp-ck";
    box.setAttribute("role", "region");
    box.setAttribute("aria-label", "Avviso sui cookie");
    box.innerHTML =
      '<p>Questo sito conta le visite con Google Analytics, che usa dei cookie. Serve solo a sapere quali pagine vengono lette: niente pubblicità. <a href="progetto.html#visite">Come funziona</a></p>' +
      '<div class="vdp-ck-b"><button type="button" data-v="si">Accetto</button><button type="button" data-v="no">Rifiuto</button></div>';
    box.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("button[data-v]") : null;
      if (b) scegli(b.getAttribute("data-v"));
    });
    document.body.appendChild(box);
  }
  window.vdpCookie = mostra;
  var scelta = leggi();
  if (scelta === "si") avvia();
  else if (scelta === "no") togliCookie();
  else if (!navigator.webdriver) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mostra); else mostra();
  }
})();
