# Changelog

Cambios relevantes del backend y, cuando se hicieron juntos, del frontend
(`manosabiertas/FARES-FRONTEND`). Las fechas son de despliegue en Railway.

## 2026-12-11 — Calendario litúrgico servido por el backend

### Problema

- **Todas las peticiones a la API respondían 502** desde el deploy que agregó el
  `Dockerfile`: Railway empezó a construir con él, y uvicorn escuchaba en el
  puerto fijo `8000` en lugar del `$PORT` que asigna Railway. En el navegador se
  veía como error de CORS (la respuesta 502 del proxy no trae los headers).
- **El calendario de la home no mostraba contemplaciones después del
  26/11/2026**: el frontend traía una copia de `ids.json` embebida al compilar,
  que terminaba en esa fecha. Los datos nuevos del backend nunca le llegaban.

### Backend (`manosabiertas/FARES-BACKEND`)

- **Arreglado:** la API escucha en `$PORT` (con `8000` por defecto en local), en
  el `Dockerfile` y en `python main.py`. (`cc1fa42`)
- **Nuevo:** endpoint `GET /calendario/semana?fecha=AAAA-MM-DD` con las
  contemplaciones de la semana (domingo a sábado), el tiempo litúrgico y el
  ciclo. Lee `calendario/dist/ids.json` y `calendario/data/contemplaciones.json`
  y los relee si cambian (`calendario/semana.py`). Se agregó `tzdata` a
  `requirements.txt`. (`28ee2bd`)
- **Nuevo:** workflow mensual de GitHub Actions
  (`.github/workflows/calendario-actualizar.yml`) que corre
  `python -m calendario actualizar` el día 1 de cada mes y commitea las fechas
  nuevas a `main`; Railway redespliega solo. (`dc7a111`)
- **Probado:** se borraron las lecturas del 1 al 27/11/2027 (`c572a6f`) y el
  workflow las volvió a descargar (`20c2e00`): las 27 lecturas y `ids.json`
  quedaron idénticos a los originales.
- **Documentación:** `README.md` (cómo funciona el calendario, endpoint nuevo),
  `calendario/README.md` y `CLAUDE.md`.

### Frontend (`manosabiertas/FARES-FRONTEND`)

- **Cambiado:** `components/liturgical-calendar.tsx` pide la semana a
  `/calendario/semana` en vez de usar la copia embebida de `ids.json`. Se
  mantiene el comportamiento anterior (muestra la semana del próximo domingo) y
  se agregaron estados de carga y de error con “Reintentar”. Nuevo método
  `calendarioSemana()` en `lib/api-client.ts`. (`71a69a0`)
- **Eliminado:** la página pública `/test-calendar`, que seguía embebiendo el
  `ids.json` viejo (147 kB). (`51c884b`)
- **Seguridad:** `next` actualizado de 14.2.16 a 14.2.35 (CVE-2025-55184,
  CVE-2025-67779); Railway bloqueaba el build. Se actualizaron
  `package-lock.json` y `pnpm-lock.yaml` (Railway instala con pnpm).
  (`6e1b897`, `76572e7`)
- **Arreglado:** se quitó Vercel Analytics (`/_vercel/insights/script.js` daba
  404 porque el sitio está en Railway; Google Analytics sigue activo) y el
  favicon apunta a `logo.svg` en lugar del `logo.png` que ya no existía.
  (`d5bafa1`)

### Pendiente

- `next` 14.2.35 todavía tiene avisos de seguridad que se corrigen recién en
  Next 15.5+. Railway hoy no los bloquea y los críticos de optimización de
  imágenes no aplican (`images.unoptimized: true`), pero conviene planificar la
  migración a Next 15 / React 19.
- El domingo 13/12/2026 no tiene contemplaciones: falta su evangelio en
  `calendario/data/gospel_index.json`.
