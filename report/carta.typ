// DOTS / Campo — Carta de recomendaciones de una localidad (Typst). Datos desde cuenca_report.letter_data.
#let d = json(bytes(sys.inputs.data))
#let ink = rgb("#101828")
#let muted = rgb("#5b6675")
#let line-c = rgb("#dfe4ea")
#let dark = rgb("#0b2b33")
#let brand = rgb("#0b7d83")
#let c = if d.tone == "ok" { rgb("#067647") } else if d.tone == "warn" { rgb("#b54708") } else if d.tone == "alert" { rgb("#c4460a") } else if d.tone == "risk" { rgb("#b42318") } else { muted }
#set document(title: d.title, author: "DOTS y Diario Federal")
#set text(font: "IBM Plex Sans", size: 11pt, fill: ink, lang: "es")
#set par(leading: 0.62em, spacing: 0.95em)
#set list(indent: 2pt, body-indent: 7pt, spacing: 0.72em, marker: text(fill: brand)[•])
#set page(paper: "a4", margin: (top: 17mm, bottom: 19mm, x: 19mm), footer: context {
  set text(size: 8.5pt, fill: muted)
  line(length: 100%, stroke: 0.5pt + line-c)
  v(-3pt)
  grid(columns: (1fr, auto), [Información orientativa. La evacuación la ordena Defensa Civil.], [#counter(page).display() de #counter(page).final().first()])
})
#show heading: it => block(above: 1.35em, below: 0.7em, sticky: true, text(size: 13pt, weight: "bold", fill: dark, it.body))

#grid(columns: (1fr, auto), align: (left + bottom, right + bottom),
  text(size: 12pt, weight: "bold", fill: dark)[DOTS #text(fill: muted, weight: "regular")[con] Diario Federal],
  text(size: 9.5pt, fill: muted)[#d.generated])
#v(-4pt)
#line(length: 100%, stroke: 1.2pt + dark)
#v(3pt)
#text(size: 21pt, weight: "bold", fill: dark)[Recomendaciones para #d.place]
#v(-7pt)
#text(fill: muted)[A las autoridades y a los vecinos. Servicio gratuito a la comunidad.]

#block(width: 100%, fill: c.transparentize(91%), stroke: (left: 4pt + c), inset: (x: 13pt, y: 11pt), {
  text(size: 13pt, weight: "bold", fill: c)[#d.level_text]
  if d.now != "" [ #linebreak() #d.now ]
})

= Las cinco variables y qué preparar
#let tono(t) = if t == "ok" { rgb("#067647") } else if t == "warn" { rgb("#b54708") } else if t == "alert" { rgb("#c4460a") } else if t == "risk" { rgb("#b42318") } else { muted }
#for (n, x) in d.cinco.enumerate() [
  #block(breakable: false, width: 100%, inset: (y: 5pt), stroke: (top: 0.5pt + line-c), grid(columns: (8mm, 1fr), 
    text(size: 15pt, weight: "bold", fill: tono(x.tono))[#(n + 1)],
    [#text(weight: "bold")[#x.titulo.] #x.hoy \ #text(weight: "semibold", fill: dark)[Contingencia:] #x.hacer]))
]
#text(size: 9.5pt, fill: muted)[La demora sale de crecidas medidas de #d.period: el rango reúne a 8 de cada 10. #if d.beyond [La de hoy es más alta que todas las de esos años, así que puede tardar distinto.] else [Con el río sobre el alerta tarda más, porque el agua se derrama en el valle.] El plazo es para el punto más alto: el agua empieza a subir antes.]

= Qué conviene hacer ahora
#text(weight: "semibold")[El municipio y Defensa Civil]
#list(..d.rec.municipio)
#text(weight: "semibold")[Las familias]
#list(..d.rec.vecinos)
#block(breakable: false)[#text(weight: "semibold")[En el campo]
#list(..d.farm)]

= Lo propio de este lugar
#for p in d.rec.lugar [#p #parbreak()]
= Salud
#d.rec.agua

#d.rec.salud

= Qué es DOTS y de dónde saca la información
DOTS es un observatorio argentino que junta datos públicos de satélites, ríos y clima, y los explica en forma simple. No tiene satélites ni escalas propias: toma lo que publican estos organismos y dice de dónde sale cada dato.
#v(2pt)
#grid(columns: (33mm, 1fr), row-gutter: 8pt, column-gutter: 10pt, ..d.sources.map(s => (text(size: 10pt, weight: "semibold")[#s.at(0)], text(size: 10pt)[#s.at(1)])).flatten())

= Dónde mirar cada cosa
Se entra gratis desde el celular o la computadora. Al tocar cada línea se abre la página justa. Todas empiezan con #d.site.
#v(2pt)
#table(columns: (1fr, auto), stroke: (x, y) => (top: if y > 0 { 0.5pt + line-c }), inset: (x: 0pt, y: 6pt), align: (left + horizon, right + horizon),
  ..d.guide.map(g => (link("https://" + d.site + g.at(1))[#text(size: 10pt)[#g.at(0)]], link("https://" + d.site + g.at(1))[#text(size: 9pt, fill: brand)[#g.at(1)]])).flatten())

#let W = 158mm
#let H = 163mm
#block(breakable: false)[
  = El mapa: la lluvia del norte y el agua que baja
  #box(width: W, height: H, fill: rgb("#f4f7f8"), radius: 4pt, clip: true, {
    for x in d.mapa.rain {
      let rr = calc.min(9mm, 2.2mm + x.mm * 0.032mm)
      place(dx: x.p.at(0) * W - rr, dy: x.p.at(1) * H - rr, circle(radius: rr, fill: rgb("#2f7fc1").transparentize(62%), stroke: 0.6pt + rgb("#2f7fc1"), align(center + horizon, text(size: 7.5pt, weight: "bold", fill: rgb("#123f66"))[#x.mm])))
    }
    for rv in d.mapa.rivers { for (p, q) in rv.zip(rv.slice(1)) { place(line(start: (p.at(0) * W, p.at(1) * H), end: (q.at(0) * W, q.at(1) * H), stroke: 1.6pt + rgb("#7fb0d6"))) } }
    for x in d.mapa.places {
      let rr = if x.me { 2.6mm } else { 1.5mm }
      place(dx: x.p.at(0) * W - rr, dy: x.p.at(1) * H - rr, circle(radius: rr, fill: tono(x.tone), stroke: 0.8pt + white))
      if x.name != "" { place(dx: x.p.at(0) * W + rr + 1mm, dy: x.p.at(1) * H - 1.4mm, text(size: if x.me { 10pt } else { 8pt }, weight: if x.me { "bold" } else { "regular" })[#x.name]) }
    }
  })
  #v(-2pt)
  #text(size: 9.5pt, fill: muted)[Puntos: nivel del río hoy (#text(fill: tono("risk"), weight: "bold")[evacuación], #text(fill: tono("alert"), weight: "bold")[alerta], #text(fill: tono("warn"), weight: "bold")[atención], #text(fill: tono("ok"), weight: "bold")[normal], gris sin dato). Círculos celestes: milímetros de lluvia que esperan los modelos en 15 días. El trazo de los ríos es un esquema.]
]

#block(width: 100%, breakable: false, above: 1.4em, stroke: 0.7pt + line-c, radius: 5pt, inset: 12pt)[
  #text(weight: "semibold")[Teléfonos de emergencia, #d.country:] #d.phones \
  #text(size: 9.5pt, fill: muted)[Esta carta se arma con los datos del momento y reglas fijas. No reemplaza al INA, la Prefectura, los servicios meteorológicos ni Defensa Civil. Antes de decidir, confirmar la altura del día. Los consejos siguen las guías de SINAGIR y de los ministerios de Salud.]
]
