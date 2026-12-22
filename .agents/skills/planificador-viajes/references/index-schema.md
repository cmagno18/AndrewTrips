# Esquema del Directorio Maestro (`index.html`)

Referencia técnica basada en el `index.html` actual de `AndrewTrips`. Al agregar o actualizar viajes, respetar exactamente esta estructura y no eliminar viajes previos.

## 1. Estructura obligatoria de la página

- **Sin barra superior (`<header>`):** prohibido incluir etiqueta `<header>` en `index.html`.
- **Hero principal (`Mis Viajes Planificados`):**
  - Selector de moneda integrado junto al título: botones `#btn-curr-COP` y `#btn-curr-USD`.
  - **Sin enlace al repositorio de GitHub** en ninguna parte de la interfaz.
  - Métricas dinámicas actualizadas desde `TRIPS`:
    - `#stat-trips`: cantidad de viajes (`TRIPS.length`).
    - `#stat-options`: suma de `optionsCount` de cada viaje.
    - `#stat-updated`: toma `TRIPS[0].updated` (el viaje más reciente primero).
- **Buscador, filtros rápidos y grilla:**
  - Input de búsqueda `#trip-search` (filtra por `title`, `subtitle`, `country`, `dates`, `origin`, `categories` y `tags`).
  - Chips de filtro: `Todos`, `Favoritos ★` (`#filter-fav`), `Playa`, `Naturaleza`, `Multi-City`, y botón `Ocultos (N)` (`#btn-view-hidden`) con `Restaurar todos` (`#btn-restore-all`).
  - Selector de presupuesto (`#budget-filter`) y botón `Compartir selección` (`#btn-share-view`) que genera URL compartible con `?hide=id1,id2&cat=...&fav=1&budget=...&q=...`.
  - Favoritos y ocultados locales guardados en `localStorage` (`andrewtrips_favorites`, `andrewtrips_hidden`). Los parámetros de URL `?hide=...` se aplican solo a la vista sin sobrescribir el almacenamiento local.
  - Los viajes con `visible: false` se excluyen de la vista principal y de los contadores (`#stat-trips`, `#stat-options`); si existen, aparece el enlace discreto `Ver archivados (N)` en el footer.
  - Contenedor de tarjetas `#trips-grid`.
  - Estado vacío `#empty-state` con botón `#btn-clear-search`.
- **Layout base:** `<body>` con `overflow-x-hidden`, Tailwind CSS `3.4.17`, Lucide Icons `0.460.0` y fuente `Inter`.

## 2. Contrato de cada objeto en `const TRIPS = [...]`

Cada viaje dentro de `const TRIPS = [...]` usa los siguientes campos:

```js
{
  id: "bolivia-uyuni-2027",           // string único en kebab-case
  title: "Bolivia & Salar de Uyuni",  // título corto del destino
  subtitle: "Temporada de Efecto Espejo · La Paz, Uyuni, Lagunas y Titicaca",
  country: "Bolivia",                 // país principal (usado por el buscador)
  dates: "12 – 18 Ene 2027",          // rango legible de fechas
  duration: "6 a 7 días",             // duración aproximada o rango
  travelers: "2 adultos",             // texto descriptivo de pasajeros
  origin: "PEI / CLO",                // aeropuertos de origen cotizados
  optionsCount: 3,                    // número de rutas/propuestas comparadas
  minTotalCOP: 6865159,               // entero: costo total mínimo del grupo en COP
  minTotalUSD: 2003,                  // entero: costo total mínimo del grupo en USD
  badge: "Verificado · 3 Opciones",   // etiqueta superior de la tarjeta
  badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
  status: "Listo para reservar",      // estado del plan
  updated: "Dic 2026",                // mes y año de última verificación
  href: "./bolivia_uyuni_2027.html",  // ruta relativa exacta al HTML del viaje
  img: "https://...",                 // OBLIGATORIO: URL real verificada HTTP 200 (image/*)
  fallbackClass: "trip-fallback-1",   // clase CSS de gradiente de respaldo
  categories: ["Playa", "Naturaleza"], // usado por los chips de filtro en index.html
  visible: true,                      // true = activo público | false = archivado global
  tags: ["Salar de Uyuni", "La Paz", "Laguna Colorada", "Lago Titicaca", "Habitación privada"]
}
```

> Nota: Para viajes nuevos, usar la convención de nombres `<destino>_<mes>_<anio>.html` (ej. `bolivia_uyuni_ene_2027.html`). Los viajes ya existentes conservan su `href` original para no romper enlaces.

## 3. Reglas de actualización

1. **Orden cronológico inverso (`newest first`):** insertar cada viaje nuevo al **inicio** del arreglo `TRIPS`, porque `#stat-updated` muestra `TRIPS[0].updated`.
2. **Actualizaciones sin duplicados:** si el viaje ya existe, editar su objeto ubicándolo por `id` o `href` en lugar de añadir otro elemento.
3. **Conservación total:** mantener intactos todos los demás objetos de `TRIPS`.
4. **Cálculo por persona (`formatPerPerson`):**
   - Actualmente `formatPerPerson(trip)` en `index.html` divide `minTotalCOP` y `minTotalUSD` por `2`.
   - Si se agrega un viaje con una cantidad distinta de pasajeros, añadir el campo `travelersCount` (ej. `travelersCount: 3`) en ese objeto y actualizar `formatPerPerson(trip)` para dividir por `trip.travelersCount || 2`.
5. **Sincronización con archivos:** cada `href` listado en `TRIPS` debe corresponder a un archivo `.html` existente en la raíz del proyecto, y cada HTML de viaje en la raíz debe figurar en `TRIPS` (si está archivado, mantener su entrada con `visible: false`).
6. **Archivar vs. Eliminar:**
   - **Archivar globalmente:** cambiar `visible: false` (mantiene el `.html` accesible por link directo y reversible).
   - **Eliminar definitivamente:** borrar el `.html` tras confirmación del usuario y remover su objeto de `TRIPS`.
