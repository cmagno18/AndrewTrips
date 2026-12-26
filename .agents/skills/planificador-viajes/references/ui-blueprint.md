# Blueprint UI Mobile-First (Páginas de Viaje)

Referencia técnica basada en `bolivia_uyuni_2027.html` para mantener consistencia visual, estructural y funcional entre todos los viajes de `AndrewTrips`.

## 1. Stack técnico exacto (HTML autocontenido)

- **Fuente:** Google Fonts `Inter` (`wght@400;500;600;700;800`).
- **Estilos:** Tailwind CSS `3.4.17` (`https://cdn.tailwindcss.com/3.4.17`).
- **Mapas:** Leaflet `1.9.4` (`https://unpkg.com/leaflet@1.9.4/dist/leaflet.css` y `leaflet.js`) con tiles Esri ArcGIS sin API key:
  - Callejero: `https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}`
  - Satelital: `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}`
- **Gráficas:** Chart.js `4.4.1` (`https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js`).
- **Iconos:** Lucide Icons `0.460.0` (`https://unpkg.com/lucide@0.460.0/dist/umd/lucide.min.js`).

## 2. Shell global y barra superior ocultable

- `<body>` siempre con clase `overflow-x-hidden` (cero scroll horizontal en móvil y escritorio).
- **Barra superior fija (`#top-header`):**
  - Incluye enlace **`Mis Viajes`** apuntando a `./index.html`.
  - Controles de origen (ej. PEI / CLO), tipo de conexión aérea, selector de moneda (`COP`, `USD` y moneda local), botón `Copiar resumen` y botón `Ocultar`.
  - Versión móvil compacta en una sola fila con panel desplegable (`#mobile-controls-panel`).
- **Colapso sin franja blanca:**
  - Al ocultar `#top-header`, pasa a `display: none` y `#app-shell` cambia `padding-top` a `0px`.
  - Se muestra la píldora flotante de alto contraste `#btn-show-header` fijada en la **esquina superior derecha** (`top-2.5 right-3`) con el texto `Mostrar barra` para restaurar en 1 toque.
- **Notificación `#toast`:** confirmación breve al copiar el resumen.

## 3. Navegación unificada en 2 vistas

### Vista 1: Comparador (`#view-compare`)

1. **Hero principal:**
   - Enlace visible **`Volver a Mis Viajes`** apuntando a `./index.html` (sigue accesible aunque `#top-header` esté oculto).
   - Badge de verificación con fecha explícita: **`Datos verificados el DD mes AAAA`** (o `Tarifas en vivo DD Mes AAAA`).
   - Título, resumen de parámetros (pasajeros, fechas, habitaciones/baños) y tira de 4 macro-indicadores (mejor tarifa aérea, tasas de cambio, clima/temporada).
2. **Comparador de opciones (`#comparador`):**
   - De 2 a 3 tarjetas comparativas con **1 solo botón principal** (`Ver detalle completo`).
   - Toggles opcionales de ajustes (si aplican al destino).
   - **Gráfica comparativa de presupuesto total (`<canvas id="costChart">`) en Chart.js — obligatoriamente de barras horizontales apiladas (`indexAxis: "y"`):**
     - Misma orientación, orden de categorías y paleta exacta de `bolivia_uyuni_2027.html`:
       1. `Vuelos` / `Vuelos Internacionales`: `#0284c7`
       2. `Transporte` / `Transporte Interno`: `#0ea5e9`
       3. `Hospedaje` / `Hospedaje Privado`: `#6366f1`
       4. `Tours y Tasas` / `Tours y Entradas`: `#d97706`
       5. `Alimentación`: `#10b981`
     - Eje `y` apilado con etiquetas descriptivas (`font: { size: 11, weight: "600" }`), por ejemplo `Opción 1: Clásico 7D`.
     - Eje `x` apilado con formato compacto `(val / 1e6).toFixed(1) + "M"` en COP y separador de miles en USD/moneda local.
     - Tooltip leyendo `ctx.parsed.x`.
3. **Validación de ventanas y aeropuertos alternos (`#analisis-rutas`):**
   - Etiqueta explícita visible indicando **"Solo vuelos (N personas)"** (o `"SOLO de vuelos"`).
   - Formato numérico uniforme en el separador de miles en toda la página.
   - Enlaces directos verificados a las búsquedas de aeropuertos/ventanas comparadas.
4. **Auditoría del Árbitro Adversarial (`#arbitro`):**
   - **Colapsada por defecto** (`#audit-body` con `style="display: none;"`, `aria-expanded="false"` en `#btn-toggle-audit`).
   - Botón mostrar/ocultar (`#btn-toggle-audit`) que alterna la visibilidad del grid de pruebas (`#audit-grid`).
5. **Checklist interactivo (`#checklist`):**
   - Barra de progreso (`#checklist-bar`), contador (`#checklist-pct`) e items marcables (`#checklist-items`).

### Vista 2: Detalle Unificado (`#view-detail`)

- Inicia oculta (`style="display: none;"`).
- Barra superior de detalle con botón **`Volver al Comparador`** (`#btn-back-compare`) y selector rápido de opción (`#detail-switch-1`, `#detail-switch-2`, `#detail-switch-3`).
- Banner resumen de la opción seleccionada (`#detail-hero-card`) **incluyendo imagen de fondo real verificada (`<img src="${opt.img}" ...>`)** sobre gradiente de respaldo, igual que en `bolivia_uyuni_2027.html`.
- **3 pestañas sincronizadas a la opción activa (cero repetición y máximo valor):**
  1. **`Itinerario y Reservas`** (`#subtab-btn-itinerary` → `#panel-itinerary`, etiqueta corta `Itinerario` en móvil): cuadro de vuelos con link directo (`#detail-flight-box`), cronograma día a día (`#timeline-container`) integrando en cada actividad accionable tanto su **costo** como su **botón/link directo de reserva o referencia oficial (`url`, `cta`)**, además de tarjetas de hospedajes (con tipo de habitación/baño) y sugerencias gastronómicas genéricas.
  2. **`Mapa`** (`#subtab-btn-map` → `#panel-map`): mapa Leaflet con ruta y paradas enfocables; ejecutar `map.invalidateSize()` (con breve `setTimeout`) cada vez que se activa la pestaña para evitar renderizado incompleto.
  3. **`Presupuesto Inteligente`** (`#subtab-btn-costs` → `#panel-costs`, etiqueta corta `Presupuesto` en móvil): **prohibido repetir la lista de ítems del itinerario.** Debe funcionar como centro financiero y de reserva estratégica con 5 bloques obligatorios:
     - **4 KPIs financieros:** Total del grupo (y por persona), **Costo por día / persona**, **Prepagado online vs. En destino / efectivo** (montos y %), y **Diferencia vs. la opción más económica** explicando qué beneficio aporta.
     - **Resumen ejecutivo por rubro:** barra proporcional + tabla compacta de 5 filas (`Rubro · Grupo · Por Persona · %`).
     - **Cronograma de Reservas y Pagos:** 3 fases (`60–90+ días antes`, `10–30 días antes`, `En destino / efectivo` con monto sugerido en moneda local y enlaces críticos).
     - **Palancas de Optimización (Ahorro y Upgrades Inteligentes):** ajustes accionables con impacto numérico real (`-$X` / `+$Y`) y enlace directo cuando aplica.
     - **Portales Oficiales (`#official-links-box`):** accesos rápidos a trámites y proveedores clave.

## 4. Resiliencia visual y datos

- **Imágenes reales obligatorias y verificadas:** el hero principal, cada tarjeta de opción y `#detail-hero-card` deben cargar una imagen real verificada con respuesta **HTTP `200` y `Content-Type: image/*`** (validar con `check_web_app.py --check-images`; prohibido inventar URLs de memoria). Toda imagen remota debe incluir `onerror="this.style.display='none'"` sobre un contenedor con clase CSS de gradiente de respaldo (`hero-fallback`, `card-img-fallback-*`).
- Todo enlace externo debe abrir con `target="_blank" rel="noopener noreferrer"`.
- No inventar tarifas, horarios, coordenadas GPS ni URLs.
