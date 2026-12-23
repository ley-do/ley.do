<section class="library-landing" aria-labelledby="portada">
  <div class="library-lead">
    <span class="library-overline">Biblioteca jurídica independiente</span>
    <h1 id="portada">Legislación <em>dominicana</em></h1>
    <p>Busca una norma por número o tema y consulta su fuente oficial.</p>
  </div>
  <form class="library-search" role="search" aria-label="Buscar en las colecciones" hidden>
    <label class="library-query">
      <svg width="24" height="24" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7.5"/><path d="m15.5 15.5 6 6"/></svg>
      <input type="search" name="consulta" aria-label="Número o tema" placeholder="Número o tema" maxlength="160">
    </label>
    <label>Tipo<select name="tipo">
      <option value="">Todos</option>
      <option value="constitucion">Constituciones</option>
      <option value="leyes">Leyes</option>
      <option value="decretos">Decretos</option>
    </select></label>
    <label>Año<input name="anio" inputmode="numeric" placeholder="Todos" pattern="[0-9]{4}" maxlength="4" title="Escribe el año con cuatro cifras"></label>
    <button type="submit">Buscar</button>
  </form>
  <div class="library-examples" hidden>
    <span>Prueba con</span>
    <button type="button">47-25</button>
    <button type="button">Alquileres</button>
    <button type="button">Constitución 2024</button>
  </div>
  <section class="library-results" hidden aria-label="Resultados del catálogo">
    <div class="library-heading">
      <h2 role="status" tabindex="-1"></h2>
      <button type="button" data-clear>Limpiar búsqueda</button>
    </div>
    <div class="leydo-doclist"></div>
    <button type="button" data-more hidden>Ver más resultados</button>
  </section>
  <nav id="colecciones" aria-labelledby="titulo-colecciones">
    <div class="library-heading">
      <h2 id="titulo-colecciones">Explora las colecciones</h2>
      <span>{{ total }} documentos</span>
    </div>
    <div class="library-catalog">
      <a href="constitucion/">
        <svg width="40" height="40" fill="none" stroke="currentColor" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 10Q13 5 3 7v25q10-2 17 3 7-5 17-3V7Q27 5 20 10v25M8 13q4-1 8 1m-8 5q4-1 8 1m-8 5q4-1 8 1m8-12q4-2 8-1m-8 7q4-2 8-1m-8 7q4-2 8-1"/></svg>
        <span>Constituciones</span>
        <small><strong class="library-count">{{ constitucion }}</strong> <span class="library-range">documentos · {{ periodo_constitucion }}</span></small>
      </a>
      <a href="leyes/">
        <svg width="40" height="40" fill="none" stroke="currentColor" viewBox="0 0 40 40" aria-hidden="true"><path d="M4 11 20 3l16 8v3H4zM7 17v12m4-12v12m7-12v12m4-12v12m7-12v12m4-12v12M5 33h30M2 37h36"/><circle cx="20" cy="9" r="1"/></svg>
        <span>Leyes</span>
        <small><strong class="library-count">{{ leyes }}</strong> <span class="library-range">documentos · {{ periodo_leyes }}</span></small>
      </a>
      <a href="decretos/">
        <svg width="40" height="40" fill="none" stroke="currentColor" viewBox="0 0 40 40" aria-hidden="true"><path d="M21 35H6V4h27v14M12 11h15m-15 5h15m-15 5h7m-7 5h5M25 30l-2 7 5-2 4 2-1-7"/><circle cx="28" cy="25" r="6"/><circle cx="28" cy="25" r="2.5"/></svg>
        <span>Decretos</span>
        <small><strong class="library-count">{{ decretos }}</strong> <span class="library-range">documentos · {{ periodo_decretos }}</span></small>
      </a>
    </div>
  </nav>
  <p class="library-scope"><a href="guias/cobertura/">Cobertura y gacetas recientes</a> <span aria-hidden="true">·</span> <a href="guias/#fuentes-oficiales">Buscar en fuentes oficiales</a></p>
</section>

<section class="library-picks" aria-labelledby="titulo-seleccion">
  <header class="library-heading"><h2 id="titulo-seleccion">En la colección</h2><span>Selección para comenzar</span></header>
  <div class="library-picks-grid">
    <a class="library-pick" href="constitucion/constitucion-2024/"><span class="pick-label">Constitución · 2024</span><strong>Constitución de la República Dominicana</strong><span class="pick-link">Consultar documento →</span></a>
    <a class="library-pick" href="leyes/2025/ley-047-2025/"><span class="pick-label">Ley 47-25</span><strong>Contrataciones públicas</strong><span class="pick-link">Consultar documento →</span></a>
    <a class="library-pick" href="leyes/2025/ley-074-2025/"><span class="pick-label">Ley 74-25 · documento original</span><strong>Código Penal y sus reformas</strong><span class="pick-link">Consultar ficha y versiones →</span></a>
  </div>
</section>

<section class="library-reading" aria-labelledby="titulo-guias">
  <header class="library-heading"><h2 id="titulo-guias">Guías de consulta</h2><a href="guias/">Ver las guías <span aria-hidden="true">→</span></a></header>
  <div class="library-reading-grid">
    <div><p>Documentos y contexto</p><h3><a href="guias/ia-y-justicia/">Inteligencia artificial y justicia</a></h3><p>La sentencia del TC, la iniciativa del Senado y el decreto de servicios públicos, con enlaces oficiales y sin confundir su alcance.</p></div>
    <div><p>Verificación de fuentes</p><h3><a href="guias/verificar-una-norma/">¿Es la versión que necesito?</a></h3><p>Distinga texto original, edición consolidada y reformas posteriores. Vea el ejemplo del Código Penal dominicano.</p></div>
  </div>
</section>

<section class="library-disclaimer" aria-label="Descargo legal">
  <h2>Independiente, no oficial.</h2>
  <p>LEY.DO no interpreta, certifica ni autentica la ley y no ofrece asesoría legal. Cada documento debe comprobarse contra la fuente oficial indicada.</p>
  <a href="acerca/descargo/">Ver el descargo <span aria-hidden="true">→</span></a>
</section>

<section class="library-method" id="metodo">
  <h2>Cómo verificar un documento</h2>
  <p>Abre la ficha, consulta el PDF original y coteja el texto con la fuente oficial. En los datos del documento puedes revisar su procedencia, su estado de revisión y la huella digital del PDF.</p>
  <a href="acerca/">Acerca de LEY.DO <span aria-hidden="true">→</span></a>
</section>

<p class="library-repo">Proyecto abierto. Consulta el <a href="https://github.com/ley-do/ley.do">repositorio de LEY.DO en GitHub</a> para conocer su estructura y colaborar.</p>
