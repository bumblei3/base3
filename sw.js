/*
 * base3 Service Worker — Offline-Fallback, bewusst ohne Staleness.
 *
 * Strategie: network-first für alles. Der Cache ist ausschließlich der
 * Offline-Fall, kein Store. Online bekommt der Besucher also immer die
 * frische Datei — exakt wie ohne Service Worker. Offline bekommt er das,
 * was zuletzt geladen war.
 *
 * Warum kein cache-first: die Dateinamen sind nicht gehasht
 * (`outfit-latin.woff2`). Cache-first würde nach einer Schrift- oder
 * Bildänderung noch die alte Datei ausliefern, bis jemand die
 * Versionsnummer hier hochzählt. Das wollen wir nicht — der
 * Staleness-Verzicht ist der Preis für „online immer frisch“.
 *
 * Praxis: nach dem ersten Online-Besuch ist die Seite offline benutzbar,
 * inklusive Schriften und Icons. Ohne Vorab-Besuch liefert der Precache
 * die Hülle (HTML, 404, Manifest, Icons, Schriften).
 *
 * Scope: /base3/ (GitHub Pages serviert das Repo unter /base3/, ein
 * Service Worker darf nur sein eigenes Verzeichnis kontrollieren).
 */
'use strict';

/* Hochzählen, wenn sich der Precache-Inhalt oder die Strategie ändert —
 * activate räumt dann die alten Caches weg. Der Browser installiert den
 * Worker nur neu, wenn sich sw.js bytegenau ändert; ohne eine neue
 * Cache-Version behält ein bereits aktiver Besucher die alten Dateien
 * dauerhaft. Genau das war der Fall: v2 stand seit 5738521, während
 * index.html und 404.html mehrmals neu gepresst wurden (Footer-Ziele im
 * Druck, Font-Achsen, Fließtext-Sockel) — ein Wiederbesucher hätte die alte
 * 404.html mit geklemmten Schriften behalten. v4 (2026-12-07): index.html
 * neu gepresst (v2.2.0-Sync, Chrome-Landmarks) — ein Test in test_sw.py
 * hält seither fest, dass sw.js nicht älter sein darf als der Precache.
 * v5 (2026-12-07): index.html neu gepresst (Trischach-v1.8.0- und
 * Schach9x9-v2.2.1-Sync).
 * v6 (2026-12-07): index.html neu gepresst (falsches Turnier-/Elo-
 * Versprechen für Trischach korrigiert).
 * v7 (2026-12-07): index.html neu gepresst (forced-colors-Regel für
 * die Gradient-h1).
 * v8 (2026-12-07): index.html neu gepresst (Canonical-Link im Head).
 * v9 (2026-12-07): index.html neu gepresst (Spielerprofil-Abschnitt).
 * v10 (2026-12-07): index.html neu gepresst (Print-Farben für Buttons,
 * Pills und Labels abgedunkelt).
 * v11 (2026-12-07): index.html neu gepresst (Favorit-Badge des
 * Spielerprofils auf den Spielkarten).
 * v12 (2026-12-07): manifest.webmanifest neu gepresst (vier statt drei
 * Feenfiguren im Screenshot-Label).
 * v13 (2026-12-07): index.html neu gepresst (Spielerprofil verwirft
 * beschädigte localStorage-Einträge, statt mit TypeError zu sterben).
 * v14 (2026-12-07): index.html neu gepresst (Button-Hover hellt nicht
 * mehr auf — …500er-Verlauf lag unter AA für die weiße Schrift).
 * v15 (2026-12-07): index.html neu gepresst (Spielerprofil-Chip bricht
 * lange Namen um, statt den Lösch-Button aus dem Sichtfeld zu schieben).
 * v16 (2026-12-07): index.html/404.html neu gepresst (Metrik-Fallbacks
 * gegen CLS 0,21 beim Font-Swap; Profilform ohne Umbruch-Kipppunkt).
 * v17 (2026-12-07): 404.html neu gepresst (Font-URLs absolut — relative
 * Pfade loesen auf tiefen unbekannten URLs falsch auf).
 * v18 (2026-12-07): index.html neu gepresst (Spielkarten im Druck
 * gestapelt und ohne Vorschau-Bild — keine 75-%-Leerseite mehr).
 * v19 (2026-12-07): index.html neu gepresst (Text-Grids mit
 * minmax(0,…) gegen Blowout unter Text-Spacing).
 * v20 (2026-12-07): index.html neu gepresst (main tabindex=-1 für den
 * Skip-Link in WebKit; kein Focus-Rahmen um die Landmarke).
 * v21 (2026-12-07): index.html neu gepresst (Profil-Hinweis nennt die
 * belegte Übernahme des Namens in beiden Spielen).
 * v22 (2026-12-07): index.html neu gepresst (Druck: body/main als Block
 * statt Flex — Flex-Fragmentierung malte Footer über FAQ-Karten).
 * v23 (2026-12-07): index.html neu gepresst (Profil-Monogramm per
 * Grapheme statt UTF-16-Code-Unit — keine halben Emojis mehr).
 * v24 (2026-12-07): index.html neu gepresst (Play-Buttons behalten im
 * forced-colors-Modus eine CanvasText-Begrenzung).
 * v25 (2026-12-07): Vorschau-Bilder neu beschnitten (angeschnittene
 * UI-Ränder entfernt) — Precache-Inhalt geändert.
 * v26 (2026-12-07): index.html neu gepresst (Profilfeld-Fehler per
 * aria-invalid/aria-describedby angebunden).
 * v27 (2026-12-07): index.html neu gepresst (alle 1fr-Spuren mit
 * minmax(0,…) + Nav-Umbruch gegen Blowout bei Schriftvergrößerung).
 * v28 (2026-12-07): index.html neu gepresst (FAQ-Texte mit
 * overflow-wrap:anywhere — lange Komposita bei 200 % Schrift).
 * v29 (2026-12-07): index.html neu gepresst (Profil-Sync zwischen
 * Tabs per storage-Event).
 * v30 (2026-12-07): index.html neu gepresst (Font-Preloads mit
 * crossorigin — Chromium verwirft sie sonst mit Warnung).
 * v31 (2026-12-07): index.html neu gepresst (Trischach v1.9.0 —
 * Version-Pills, JSON-LD und „Was ist neu“-Bullets nachgezogen).
 * v32 (2026-12-07): index.html neu gepresst (prefers-reduced-
 * transparency: kein Backdrop-Blur, Glasflächen deckender).
 * v33 (2026-12-07): index.html neu gepresst (Profil-Platzhalter in
 * Token-Farbe — UA-Grau lag unter AA).
 * v34 (2026-12-07): index.html neu gepresst (prefers-contrast: more —
 * Muted-Text und Rahmen gestärkt).
 * v35 (2026-12-07): index.html neu gepresst (Mobile-Menü-Einträge mit
 * min-height 44px als volle Touch-Ziele).
 * v36 (2026-12-07): index.html neu gepresst (Menü-Knopf 44×44px als
 * volles Touch-Ziel).
 * v37 (2026-12-07): index.html neu gepresst (Desktop-Nav und
 * Footer-Links mindestens 24px hoch).
 * v38 (2026-12-07): index.html neu gepresst (Namensfeld korrigiert und
 * rechtschreibprüft keine Eigennamen: autocorrect/autocapitalize/
 * spellcheck aus, enterkeyhint=done).
 * v39 (2026-12-07): index.html neu gepresst (Safe-Area-Polster an der
 * Leiste, text-size-adjust 100%, kein Smooth-Scroll unter reduced-motion).
 * v40 (2026-12-07): index.html neu gepresst (Buttons erben die
 * Seitenfont per font: inherit statt UA-Arial).
 * v41 (2026-12-07): index.html neu gepresst (color-scheme: dark als
 * Eigenschaft auf :root — Meta allein meldet computed 'normal').
 * v42 (2026-12-07): index.html neu gepresst (Nav-Button type=button;
 * dunkles Autofill für das Namensfeld).
 * v43 (2026-12-07): index.html neu gepresst (Safe-Area-Abstände auch
 * an Hauptinhalt und Footer).
 * v44 (2026-12-07): index.html neu gepresst (Touch-Hygiene: kein
 * Pull-to-Refresh per overscroll-behavior, kein Tap-Flash).
 * v45 (2026-12-07): index.html neu gepresst (Profilname wohlgemacht —
 * einsame Surrogate ließen encodeURIComponent brechen).
 * v46 (2026-12-08): index.html neu gepresst (Karten-Aktionen nennen
 * ihr Spiel — „Schach9x9 spielen“ / „Trischach auf GitHub“ statt zweimal
 * „Spielen →“ / „GitHub ↗“; Linknamen ohne Kontext unterscheidbar).
 * v47 (2026-12-08): index.html neu gepresst (restliche Linknamen
 * eindeutig — Repo-Links „Schach9x9-Repo“ / „… auf GitHub“ statt nacktem
 * „Schach9x9“, Feedback-Links „Feedback zu …“ statt zweimal „Feedback“;
 * kein zugänglicher Name zeigt mehr auf zwei Ziele).
 * v48 (2026-12-08): 404.html auf Stand der Startseite (viewport-fit +
 * Safe-Area-Polster, expliziter 2px-Fokus-Ring statt UA-Outline,
 * prefers-contrast- und Touch-Hygiene-Parität).
 * v49 (2026-12-08): index.html + 404.html neu gepresst (Menü-Glyphe ☰
 * und Marken-♟ in aria-hidden-Spannen — keine Glyphen-Textknoten mehr
 * im Accessibility-Tree).
 * v50 (2026-12-08): index.html neu gepresst (Fokus nach „Profil
 * löschen“ zurück aufs Namensfeld — der Knopf wird mit dem Chip
 * versteckt, der Fokus fiel sonst auf <body>).
 * v51 (2026-12-08): index.html neu gepresst (doppelter Canonical-Link
 * entfernt — genau einer, passend zu og:url).
 * v52 (2026-12-08): index.html neu gepresst (Hover-Feedback für die
 * Repo-Links in der Entwicklungs-Notiz — #fde68a statt No-op).
 * v53 (2026-12-08): index.html neu gepresst (Fehlerzustand des
 * Namensfelds sichtbar: Rahmen in #f87171 bei aria-invalid).
 * v54 (2026-12-08): index.html neu gepresst (Profil-Formular ohne
 * JavaScript per noscript-Style ausgeblendet — kein GET mit dem
 * getippten Namen in der URL mehr).
 * v55 (2026-12-08): index.html neu gepresst (sr-only-Hinweis „öffnet
 * in neuem Tab“ an allen target=_blank-Links).
 * v56 (2026-12-08): index.html neu gepresst (Profilname per
 * data-profile-link jetzt an allen zehn Demo-Links — Nav, FAQ und
 * Footer inklusive).
 * v57 (2026-12-08): index.html neu gepresst (Escape im Mobil-Menü gibt
 * den Fokus an den Menü-Knopf zurück statt auf <body>).
 * v58 (2026-12-08): index.html neu gepresst (Footer-Links in Ruhe
 * unterstrichen — nur 1,03:1 zum Footer-Text; Hover hellt jetzt auf
 * die Primärfarbe auf).
 * v59 (2026-12-08): index.html neu gepresst (Mobil-Menü schließt bei
 * Klick außerhalb und setzt am 768px-Breakpoint zurück).
 * v60 (2026-12-08): index.html neu gepresst (Fokus + Statusmeldung
 * auch bei Löschung aus anderem Tab statt Fokus auf <body>).
 * v61 (2026-12-08): index.html neu gepresst (Storage-Abgleich schont
 * laufende Eingaben — getippter Name und fokussierte Auswahl bleiben,
 * leere Felder folgen dem Speicher).
 * v62 (2026-12-08): index.html neu gepresst (Fokus beim Wechsel auf
 * Desktop-Breite vom versteckten Menü-Knopf auf die Marke statt
 * <body>).
 * v63 (2026-12-08): index.html neu gepresst (Gegenrichtung: Schrumpfen
 * auf Mobil-Breite gibt Fokus vom versteckten Nav-Link an den Knopf).
 * v64 (2026-12-08): index.html neu gepresst (Caret-Position bleibt beim
 * Storage-Abgleich erhalten statt Sprung ans Textende).
 * v65 (2026-12-08): index.html neu gepresst (Trischach v1.9.1 —
 * Pills/Daten nachgezogen, „Was ist neu“-Bullets aus dem Changelog).
 * v66 (2026-12-08): index.html neu gepresst (Standard-Meta
 * mobile-web-app-capable neben der Apple-Variante).
 * v67 (2026-12-08): index.html neu gepresst (Spielkarte hebt sich bei
 * Hover und Fokus im Button — :focus-within-Parität; Eingangs-
 * Animation pinnt den Transform nicht mehr fest).
 * v68 (2026-12-08): manifest.webmanifest (Wide-Screenshot aus dem
 * OG-Bild für breite Install-Dialoge ergänzt).
 * v69 (2026-12-08): index.html neu gepresst (kein Überlauf bei
 * Text-Zoom: schmalere Polsterung am Speichern-Knopf, lange Wörter und
 * How-to-Labels brechen notfalls um).
 * v70 (2026-12-08): 404.html neu gepresst (color-scheme als :root-
 * Eigenschaft wie auf der Startseite statt nur Meta).
 * v71 (2026-12-08): index.html neu gepresst (Profil-Hinweis per
 * aria-describedby am Namensfeld — Status zuerst, Hinweis danach).
 * v72 (2026-12-08): index.html neu gepresst (Beschreibung an der
 * Favoriten-Auswahl per sr-only-Hinweis).
 * v73 (2026-12-08): index.html + 404.html neu gepresst (::selection
 * in der Seitenpalette statt System-Blau).
 * v74 (2026-12-08): index.html neu gepresst (Kopfleiste mit Position +
 * z-index über dem Hero — Mobil-Menü nicht mehr verdeckt; Skip-Link
 * z-index 200 darüber).
 * v75 (2026-12-08): index.html neu gepresst (Skip-Link bekommt im
 * Fokus 2px Abstand, damit sein Fokusring nicht abgeschnitten wird).
 * v76 (2026-12-08): index.html + 404.html neu gepresst (touch-action:
 * manipulation an Controls; Silbentrennung hyphens:auto).
 * v77 (2026-12-08): index.html + 404.html neu gepresst (stabile
 * Viewport-Höhe per svh-Fallback und reservierte Scrollbalken-Rinne).
 * v78 (2026-12-08): index.html neu gepresst (Überschriften balanciert,
 * Absätze ohne verwaiste Wörter in der letzten Zeile).
 * v79 (2026-12-08): manifest.webmanifest (launch_handler expliziert:
 * navigate-existing statt Plattform-Default).
 * v80 (2026-12-08): index.html + 404.html neu gepresst (overscroll-
 * behavior beidachsig gesperrt statt nur vertikal; Mobil-Panel per
 * max-width im Viewport gehalten).
 * v81 (2026-12-08): index.html + 404.html neu gepresst (Scrollbalken in
 * der Seitenpalette per scrollbar-color).
 * v82 (2026-12-08): index.html neu gepresst (Safari-Pinned-Tab-Icon als
 * mask-icon-Silhouette ergänzt).
 * v83 (2026-12-08): 404.html neu gepresst (Touch-/Mask-Icon und
 * Standalone-Metas wie die Startseite für Home-Screen-Clips).
 * v84 (2026-12-08): 404.html neu gepresst (große 404-Zahl als
 * Dekoration aria-hidden — kein Pseudo-Heading vor dem H1).
 * v85 (2026-12-08): Icons neu gepresst (Touch-/Any-Icons randlos
 * geflutet statt transparente Ecken → Plattenfarbe statt Schwarz).
 * v86 (2026-12-08): index.html neu gepresst (Pointer-Cursor an allen
 * Links/Ghost-Buttons; Vorschau-Bilder draggable=false).
 * v87 (2026-12-08): manifest.webmanifest (Shortcut-Icons aus den
 * Spiel-Vorschauen ergänzt).
 * v88 (2026-12-08): index.html + 404.html neu gepresst (SVG-Favicon als
 * Pfad-Silhouette statt Schrift-Glyphe — fontunabhängig).
 * v89 (2026-12-08): index.html + Manifest (theme/background_color auf
 * den Gradient-Startwert #05071a angeglichen).
 * v90 (2026-12-08): 404.html neu gepresst (Reduced-Transparency hebt
 * die Karten-Deckkraft auf 0,92 wie die Startseite).
 * v91 (2026-12-08): index.html neu gepresst (accent-color an den
 * Profilfeldern in der Seitenpalette).
 * v92 (2026-12-08): index.html + 404.html + Manifest (dir="ltr"
 * expliziert, prefer_related_applications: false deklariert).
 * v93 (2026-12-08): index.html neu gepresst (Press-Zustand :active an
 * den Play-/Ghost-Buttons — Anhebung geht beim Klicken zurück).
 * v94 (2026-12-08): index.html neu gepresst (Menü-Knopf mit Hover-Farbe
 * und Press-Scale wie alle anderen Controls).
 * v95 (2026-12-08): index.html neu gepresst (Feld-Hover-Rahmen und
 * Pointer-Cursor an der Auswahl wie an den Karten).
 * v96 (2026-12-08): 404.html neu gepresst (Main-Landmarke wie die
 * Startseite benannt: „Hauptinhalt“). */
const CACHE_VERSION = 'v102';
const CACHE_PREFIX = 'base3-';
const CACHE_NAME = `${CACHE_PREFIX}${CACHE_VERSION}`;

/* Was offline unbedingt gehen muss. Kleiner, expliziter Kernel statt
 * „alles“: Unterseiten kommen beim ersten Online-Besuch ohnehin in den Cache.
 *
 * Die Karten-Vorschauen sind eine bewusste Ausnahme: Sie sind das, was die
 * Seite eigentlich zeigt, aber `loading="lazy"` liegt sie unterhalb der
 * ersten Ansicht — ohne Precache waren sie offline Platzhalter (der
 * Laufzeit-Cache legt sie nicht immer ab). Nur die WebP-Variante, das ist
 * das kleine Teil (23 KB statt 191 KB für beide PNGs). */
const SHELL = [
  'index.html',
  '404.html',
  'manifest.webmanifest',
  'apple-touch-icon.png',
  'icon-192.png',
  'icon-512.png',
  'icon-maskable-512.png',
  'favicon.ico',
  'favicon-32.png',
  'assets/fonts/outfit-latin.woff2',
  'assets/fonts/jetbrains-mono-latin.woff2',
  'assets/preview-schach9x9.webp',
  'assets/preview-trischach.webp',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(async (cache) => {
      /* Einzeln statt cache.addAll(): addAll bricht ab, sobald eine Datei
       * fehlt oder einen Nicht-2xx-Status liefert — dann bliebe gar kein
       * Offline-Fallback. Einzeln mit Abfangen ist robuster. */
      await Promise.all(
        SHELL.map(async (url) => {
          try {
            const response = await fetch(url, { cache: 'no-cache' });
            /* 404.html antwortet absichtlich mit Status 404 — trotzdem
             * cachen, sie ist unsere Offline-Fehlerseite. */
            if (response.ok || url.endsWith('404.html')) {
              await cache.put(url, response);
            }
          } catch (_) {
            /* Schon offline während install: der Precache entfällt, der
             * Rest funktioniert beim nächsten Besuch. */
          }
        })
      );
    }).then(() => self.skipWaiting())
  );
});

/* Nur eigene Caches löschen: CacheStorage gilt pro Origin, und unter
 * bumblei3.github.io liegen auch die Spiele. Ohne das Präfix verloren sie
 * bei jedem base3-Update ihren Offline-Stand. */
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key.startsWith(CACHE_PREFIX) && key !== CACHE_NAME)
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

/* Frische Antwort aus dem Netz; bei Erfolg nebenbei in den Cache legen.
 * Der Cache-Schritt ist Teil der Promise-Kette — so wartet der Browser
 * darauf, und wir brauchen kein event.waitUntil() in einem Callback. */
const fromNetwork = (request) =>
  fetch(request).then((response) => {
    if (response.ok && response.type === 'basic') {
      const copy = response.clone();
      return caches
        .open(CACHE_NAME)
        .then((cache) => cache.put(request, copy))
        .then(() => response);
    }
    return response;
  });

/* Offline-Navigation: exakte URL, dann der Verzeichnis-Index, dann die
 * 404-Seite, zuletzt die Startseite — nie ein weißer Screen.
 *
 * Der Verzeichnis-Index ist kein Extra: Pages liefert /base3/ als
 * /base3/index.html aus, der Cache kennt aber nur die zweite Form. Ohne
 * diesen Schritt bekam ein Besucher, der offline neu lädt, die 404-Seite
 * statt der Startseite. */
const offlineNavigation = (request) =>
  caches
    .match(request)
    .then(
      (hit) =>
        hit ||
        (request.url.endsWith('/') && caches.match(`${request.url}index.html`)),
    )
    .then((hit) => hit || caches.match('404.html'))
    .then((hit) => hit || caches.match('index.html'))
    .then((hit) => hit || Response.error());

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;

  let url;
  try {
    url = new URL(request.url);
  } catch (_) {
    return;
  }
  /* Nur der eigenen Origin: fremde Requests (Demos, GitHub) gehen
   * unbehelligt ins Netz. */
  if (url.origin !== self.location.origin) return;

  if (request.mode === 'navigate') {
    event.respondWith(fromNetwork(request).catch(() => offlineNavigation(request)));
    return;
  }

  event.respondWith(
    fromNetwork(request).catch(() =>
      caches.match(request).then((hit) => hit || Response.error())
    )
  );
});
