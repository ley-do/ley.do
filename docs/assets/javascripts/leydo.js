/* Mejoras progresivas. La navegación y las fichas también funcionan sin JavaScript. */
(() => {
  const normalizar = texto => texto.toLowerCase().normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "").replace(/[‐‑–—/]/g, "-")
    .replace(/\b0*(\d{1,4})\s*-\s*(?:20)?(\d{2})\b/g, "$1-$2").trim()

  function iniciarCatalogo(form) {
    const ejemplos = document.querySelector(".library-examples")
    const panel = document.querySelector(".library-results")
    const titulo = panel.querySelector("h2")
    const lista = panel.querySelector(".leydo-doclist")
    const mas = panel.querySelector("[data-more]")
    const { consulta, tipo, anio } = form.elements
    const tipos = { constitucion: "Constitución", leyes: "Ley", decretos: "Decreto" }
    let catalogo, resultados, limite, solicitud = 0

    function preparar([ruta, numero, fecha, texto]) {
      const grupo = ruta.split("/")[0]
      const identificador = normalizar(numero)
      const nombre = tipos[grupo] + " " + identificador
      return { ruta, grupo, nombre, fecha, texto, identificador, anio: numero.slice(-4),
        indice: normalizar(texto) }
    }

    function mostrarPagina() {
      const fragmento = document.createDocumentFragment()
      for (const fila of resultados.slice(limite, limite + 10)) {
        const enlace = document.createElement("a")
        enlace.className = "leydo-doc"
        enlace.href = fila.ruta
        for (const [clase, valor] of [["num", fila.nombre], ["date", fila.fecha], ["title", fila.texto]]) {
          const campo = document.createElement("span")
          campo.className = "leydo-doc-" + clase
          campo.textContent = valor
          enlace.append(campo)
        }
        fragmento.append(enlace)
      }
      const primero = fragmento.firstElementChild
      lista.append(fragmento)
      if (limite) primero?.focus()
      limite += 10
      mas.hidden = limite >= resultados.length
    }

    async function buscar(evento) {
      evento.preventDefault()
      const id = ++solicitud
      lista.replaceChildren()
      mas.hidden = true
      panel.hidden = false
      titulo.textContent = "Consultando el catálogo…"
      try {
        catalogo ??= fetch("assets/catalogo.json").then(async respuesta => {
          if (!respuesta.ok) throw new Error(respuesta.status)
          return (await respuesta.json()).map(preparar)
        })
        const filas = await catalogo
        if (id !== solicitud) return

        const texto = normalizar(consulta.value)
        const prefijo = texto.match(/^(ley|decreto|constitucion)\b\s*/)
        const grupo = prefijo && Object.keys(tipos).find(k => normalizar(tipos[k]) === prefijo[1])
        const palabras = texto.slice(prefijo?.[0].length || 0).replace(/\b(num|numero|no)\.?\s/g, "")
          .split(/\s+/).filter(Boolean)
        const numero = palabras.find(palabra => /^\d+-\d\d$/.test(palabra))
        const coincidencias = numero && new RegExp("\\b" + numero + "\\b")
        const exactas = [], porTitulo = [], otras = []
        for (const fila of filas) {
          if (tipo.value && fila.grupo !== tipo.value) continue
          if (grupo && grupo !== fila.grupo) continue
          if (anio.value && fila.anio !== anio.value) continue
          if (!palabras.every(palabra => {
            if (palabra === numero) return fila.identificador === numero || coincidencias.test(fila.indice)
            if (/^\d{4}$/.test(palabra)) return fila.anio === palabra
            return fila.indice.includes(palabra) || fila.identificador.split("-")[0] === palabra
          })) continue
          if (numero === fila.identificador) exactas.push(fila)
          else if (palabras.length && !numero && fila.indice.includes(palabras.join(" "))) porTitulo.push(fila)
          else otras.push(fila)
        }
        // Un título breve que coincide con la frase pesa más que una mención incidental.
        porTitulo.sort((a, b) => a.texto.length - b.texto.length)
        resultados = exactas.concat(porTitulo, otras)
        limite = 0
        titulo.textContent = resultados.length
          ? resultados.length.toLocaleString("es-DO") + (resultados.length === 1 ? " resultado" : " resultados")
          : "Sin coincidencias en el catálogo"
        mostrarPagina()
      } catch {
        catalogo = null
        if (id !== solicitud) return
        titulo.textContent = "No se pudo cargar el catálogo. Consulta las colecciones."
      }
      titulo.focus()
    }

    form.addEventListener("submit", buscar)
    ejemplos.querySelectorAll("button").forEach(boton => {
      boton.addEventListener("click", () => {
        form.reset()
        consulta.value = boton.textContent
        form.requestSubmit()
      })
    })
    panel.querySelector("[data-clear]").addEventListener("click", () => {
      solicitud++
      form.reset()
      lista.replaceChildren()
      panel.hidden = true
      consulta.focus()
    })
    mas.addEventListener("click", mostrarPagina)
    form.hidden = ejemplos.hidden = false
  }

  // Se conservan los enlaces originales y las anclas de la tabla de contenidos.
  function presentarFicha(encabezado) {
    const datos = encabezado.nextElementSibling
    if (datos?.tagName !== "UL" || !document.getElementById("texto")) return
    const campos = Array.from(datos.children)
    const campo = etiqueta => campos.find(li => li.textContent.startsWith(etiqueta + ":"))
    const acciones = document.createElement("nav")
    acciones.className = "library-tools"
    acciones.setAttribute("aria-label", "Acciones del documento")
    const pdf = campo("PDF original") || campo("Descarga oficial")
    const fuente = campo("Documento oficial") || campo("Fuente oficial")
    for (const [nombre, destino] of [
      ["Leer texto", "#texto"],
      ["PDF original", pdf?.querySelector("a")?.href],
      ["Fuente oficial", fuente?.querySelector("a")?.href]
    ]) {
      if (!destino) continue
      const enlace = document.createElement("a")
      enlace.href = destino
      enlace.textContent = nombre
      acciones.append(enlace)
    }

    const detalle = document.createElement("details")
    detalle.className = "library-data"
    const resumen = document.createElement("summary")
    resumen.textContent = "Datos del documento"
    const estado = campo("Estado de revisión")
    if (estado) {
      const texto = document.createElement("span")
      const valor = estado.textContent.slice("Estado de revisión:".length).trim()
      texto.textContent = valor === "pendiente_revision" ? "Pendiente de revisión" : valor.replaceAll("_", " ")
      resumen.append(texto)
    }
    encabezado.before(acciones)
    encabezado.after(detalle)
    detalle.append(resumen, datos)
    const abrir = () => { if (location.hash === "#metadata") detalle.open = true }
    window.addEventListener("hashchange", abrir)
    abrir()
  }

  const formulario = document.querySelector(".library-search")
  if (formulario) iniciarCatalogo(formulario)
  const datos = document.querySelector(".md-content__inner > #metadata")
  if (datos) presentarFicha(datos)
})()
