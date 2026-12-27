---
search:
  exclude: true
---

# Dashboard

Estado y seguimiento del archivo público, con métricas calculadas en cada compilación. No son cifras de legislación nacional total ni una certificación de vigencia.

<div class="leydo-ops-grid" aria-label="Fichas disponibles en las colecciones">
  <div class="leydo-ops-card total"><span>Total de fichas</span><strong>{{ panel_total }}</strong><small>Rutas únicas con página del catálogo</small></div>
  <div class="leydo-ops-card"><span>Constituciones</span><strong>{{ panel_constitucion }}</strong><small>Textos constitucionales</small></div>
  <div class="leydo-ops-card"><span>Leyes</span><strong>{{ panel_leyes }}</strong><small>Biblioteca de leyes</small></div>
  <div class="leydo-ops-card"><span>Decretos</span><strong>{{ panel_decretos }}</strong><small>Biblioteca de decretos</small></div>
</div>

[Consultar constituciones](../constitucion/index.md) · [Consultar leyes](../leyes/index.md) · [Consultar decretos](../decretos/index.md)

## Esta semana

**28 de diciembre de 2026 al 3 de enero de 2027** · Revisión semanal el lunes.

| Meta de la semana | Avance al 27/12 |
| --- | --- |
| Preparar **1 PR completo**, apto para revisión humana, con nuevas fichas desde las fuentes ya cotejadas. Priorizar las leyes 101-26 y 104-26 si sus paquetes completos son verificables. | **0 de 1 listo** · siguiente lote por preparar. |

**Foco único:** el primer lote de incorporación al catálogo. No abrir otros lotes en paralelo. Se considera *listo para revisar* cuando el original oficial, la transcripción, los metadatos y la ficha están completos, sin identidad duplicada, con sus fuentes y pruebas verificadas. La revisión y aprobación humanas son necesarias para integrar; solo se cuenta como incorporación lo publicado en el catálogo y comprobado en producción.

### Señales de reposición

- **0 lotes completos a la espera de una decisión:** preparar el siguiente lote verificable, si no hay otro en preparación.
- **1 lote completo listo para revisión humana:** detener la preparación de nuevos lotes. Tras su integración aprobada y verificación en producción, reponer con el siguiente candidato listo.
- **Fuente bloqueada o publicación oficial nueva:** si no se puede comprobar el original, dejar constancia y elegir otro candidato; si aparece una norma nueva con fuente oficial verificable, darle prioridad en la próxima reposición sin acumular PR.

**Siguientes candidatos a evaluar:** Ley 103-26 y Decreto 882-26, únicamente cuando sus paquetes completos estén disponibles. La auditoría de cobertura y las cinco excepciones de PDF documentadas siguen como prioridades de calidad para las fichas afectadas, no como trabajos paralelos.

[Consultar los PR abiertos](https://github.com/ley-do/ley.do/pulls) · [Consultar la bitácora](logs/index.md)

## Calidad y trazabilidad

| Indicador | Cantidad |
| --- | ---: |
| Fichas con metadatos individuales legibles | {{ panel_con_metadata }} |
| Fichas sin metadatos legibles | {{ panel_sin_metadata }} |
| Fichas con PDF local según sus metadatos | {{ panel_pdf_local }} |
| Fichas con metadatos sin PDF local accesible | {{ panel_sin_pdf_local }} |
| Estado de metadatos: pendiente de revisión | {{ panel_pendiente }} |
| Estado de metadatos: aprobado o publicado | {{ panel_aprobada }} |
| Estado de metadatos: otro o sin indicar | {{ panel_otro_estado }} |
| Repeticiones de ruta en los índices | {{ panel_duplicados }} |
| Rutas de índice sin página | {{ panel_sin_pagina }} |

Las métricas se comprueban contra las fichas enlazadas en los índices y los JSON individuales del repositorio; no leen los expedientes de preparación. La existencia de un PDF local no demuestra que el texto esté revisado. Algunos originales tienen excepciones documentadas; no se presenta el número de archivos locales como cobertura oficial completa.

## Cobertura por año

{{ tabla_anual }}

Últimas fechas visibles en las fichas: constituciones **{{ ultima_constitucion }}**, leyes **{{ ultima_leyes }}**, decretos **{{ ultima_decretos }}**. Estas fechas describen lo incorporado, no lo último emitido por el Estado.

Las constituciones se cuentan por separado. La [guía de cobertura](../guias/cobertura.md) explica los límites del catálogo.

## Actividad editorial

Los expedientes de revisión no incrementan el catálogo. Solo una ficha incorporada con su página cuenta como documento del catálogo; las nuevas incorporaciones, correcciones, controles y bloqueos se consignan en la bitácora.

**Rezago identificado al 27/12/2026:** 85 candidatos distintos (18 leyes y 67 decretos), ninguno incorporado en el corte auditado. Es una fotografía editorial fechada, no una métrica automática de pendientes actuales. [Ver el corte de auditoría](logs/2026-12-27.md).

**Próximas prioridades:** integrar lotes verificables con PDF, transcripción, metadatos y ficha; comprobar duplicados por identidad y preservar fuentes y versiones; someter los cambios jurídicos a revisión humana antes de incorporar.

### Última jornada registrada

{{ resumen_log }}

### Últimas entradas de la bitácora

{{ ultimos_logs }}

[Ver todos los logs](logs/index.md) · [Ver el Brand Book](../brand-book/index.md) · [Consultar pull requests](https://github.com/ley-do/ley.do/pulls)

## Cómo se actualiza

El panel se recalcula con el contenido real de los índices en cada build, sin cifras manuales duplicadas. Los cambios de diseño se documentan en el Brand Book; los resultados de cada jornada, en un archivo fechado de la bitácora.
