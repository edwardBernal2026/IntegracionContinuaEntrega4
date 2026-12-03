# Historial de cambios

Todos los cambios importantes del proyecto se registran en este archivo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa
[Versionado Semántico](https://semver.org/lang/es/): MAJOR.MINOR.PATCH.

- **MAJOR**: cambios incompatibles con la versión anterior (por ejemplo, otra estructura del repositorio).
- **MINOR**: funcionalidad nueva compatible (por ejemplo, un servicio de CI más).
- **PATCH**: correcciones compatibles.

Cada versión tiene su etiqueta en GitHub (`v1.0.0`, `v2.0.0`, `v2.1.0`, `v2.1.1`). Las versiones 1.0.0, 2.0.0 y 2.1.0
corresponden a las tres entregas del curso; 2.1.1 es una corrección posterior a la entrega final.
Al lado de cada cambio va el commit que lo introdujo.

## [Sin publicar]

### Agregado
- `evidencias/medicion/`: el script `medir_tiempos.py`, que consulta las APIs de Jenkins, GitHub Actions y CircleCI, y los datos que produjo (`tiempos.csv` y `resumen.txt`), en los que se basa la comparación de los tres motores.

### Cambiado
- `.mailmap` une las dos formas del nombre del autor («Edward» y «Edward Alonso Aguirre Bernal», mismo correo) para que `git shortlog` muestre un solo integrante.

## [2.1.1] - 2026-12-03 - Mantenimiento de la CI

Versión PATCH: corrige avisos y huecos de la CI sin agregar funcionalidad.

### Corregido
- GitHub Actions usaba `actions/upload-artifact@v4`, que corre en Node.js 20 y generaba el aviso «Node.js 20 is deprecated»; ahora usa `@v7`, que corre en Node.js 24 (`f5baff3`).
- CircleCI no ejecutaba el workflow en las etiquetas de versión (pipeline «Not Run» en `v2.1.0`); ahora el job tiene un filtro de etiquetas `/^v.*/` y prueba cada versión publicada (`f5baff3`).

## [2.1.0] - 2026-12-03 - Entrega final (Escenario 7)

Versión MINOR: agrega dos servicios de CI en la nube y la publicación de las imágenes sin cambiar
la API, los contenedores ni la forma de levantarlos.

### Agregado
- Historial de la Entrega 1 (repositorio `IntegracionContinuaEntrega3`) incorporado a este repositorio con un merge que no cambia archivos, para versionar las tres entregas en un solo lugar (`077459a`).
- **CircleCI** como primer servicio de CI en la nube: `.circleci/config.yml` construye las dos imágenes, levanta los contenedores y ejecuta la prueba de comunicación en cada push, con reporte JUnit (`a055e69`).
- **GitHub Actions** como segundo servicio de CI en la nube: además de construir y probar, publica `ghcr.io/edwardbernal2026/notas-app` y `ghcr.io/edwardbernal2026/notas-db` en GitHub Container Registry en cada push a `main` (etiquetas `main` y `sha-<commit>`) y en cada versión `vX.Y.Z` (etiquetas `X.Y.Z` y `latest`) (`a055e69`).
- GitHub Actions guarda el reporte JUnit de la prueba de comunicación como artefacto `reporte-comunicacion` (`a055e69`).
- README con la tabla de los tres motores de CI, los badges de GitHub Actions y CircleCI y los comandos para descargar las imágenes (`69a4ee8`, `cb67210`).
- Este CHANGELOG y las etiquetas `v1.0.0`, `v2.0.0` y `v2.1.0`.

### Corregido
- Error a propósito para demostrar la detección en los tres motores: `GET /notas/:id` concatenaba texto (`"1" + 1 = "11"`) y respondía 404 (`d25378e`). Jenkins (#11), CircleCI (#2) y GitHub Actions lo detectaron con la prueba `4_leer_nota_get_200`, y GitHub Actions no publicó las imágenes. Corregido en `5c6d345`.

## [2.0.0] - 2026-11-26 - Entrega proyecto 2 (Jenkins)

Versión MAJOR: la raíz del repositorio cambió de estructura. El ejercicio de la aplicación de inventario,
que ocupaba la raíz cuando se entregó por primera vez (`e85b395`), pasó a `ejercicio-escenario4/`,
y la raíz quedó con los dos contenedores de la Entrega 1 más Jenkins.

### Agregado
- `Jenkinsfile` declarativo: revisión de la API en un contenedor efímero `node:20.18.1-alpine3.20`, `.env` armado con la credencial de Jenkins, construcción de `entrega3-app:N` y `entrega3-db:N`, levantamiento con `docker compose up --wait`, prueba de comunicación y limpieza en `post` (`b1c0655`).
- Carpeta `jenkins/`: Jenkins LTS con Java 21 en un contenedor, plugins en `plugins.txt`, configuración como código (JCasC) con el usuario, la credencial `notas-db-password` y el job `notas-pipeline`, y el volumen persistente `jenkins_entrega2_home` (`b1c0655`).
- Disparo automático con Poll SCM (`H/2 * * * *`) (`b1c0655`).
- Reporte de la prueba de comunicación como artefacto del build (`0943c6d`) y como reporte JUnit en *Test Result* (`2deb64e`).

### Cambiado
- `docker-compose.yml` acepta `TAG`, `PREFIJO`, `RED` y `APP_HOST_PORT` para que cada build levante una copia aislada; los valores por defecto son los de la Entrega 1 (`b1c0655`).
- `scripts/prueba-comunicacion.sh` usa curl, falla si el POST no responde 201 o el GET no responde 200 y escribe un reporte JUnit (`b1c0655`, `2deb64e`).

### Corregido
- Error a propósito: la API buscaba la base de datos en `localhost` (`428fda3`); el healthcheck lo detectó en el build #3. Corregido en `973f79a`.
- Error a propósito: la API leía el campo `text` en lugar de `texto` (`39f5c45`); la prueba de comunicación lo detectó en el build #6. Corregido en `720229f`.

### Antecedente
- Ejercicio práctico del Escenario 4 (aplicación de inventario con Jenkinsfile y GitHub Actions): `5a6f4e5`, `232a62d`, `e85b395`. Fue lo que se entregó primero como Entrega 2; la retroalimentación del docente pidió construir los contenedores de la Entrega 1, y eso es esta versión.

## [1.0.0] - 2026-11-09 - Entrega proyecto 1 (dos contenedores)

### Agregado
- `.gitignore` inicial (`f5c88c0`) y plantilla de variables `.env.example` (`eb061be`).
- API de notas en Node.js con Express conectada a PostgreSQL por el nombre del servicio `db` (`f0f52a2`).
- Dockerfile de la API sobre `node:20.18.1-alpine3.20` con usuario sin privilegios y HEALTHCHECK (`8b99bde`).
- Contenedor de PostgreSQL 16 con `init.sql` que crea la tabla `notas` (`d103aec`).
- `docker-compose.yml` con los dos servicios, la red `red_notas` y el volumen `notas_db_data` (`263f337`).
- Script de prueba de ida y vuelta app → db → app (`12f5c2d`).
- Pipeline de GitHub Actions que construye y prueba los dos contenedores (`0aa8c62`).
- README con los pasos para levantar los contenedores (`09cedcf`).

[2.1.1]: https://github.com/edwardBernal2026/IntegracionContinuaEntrega4/compare/v2.1.0...v2.1.1
[2.1.0]: https://github.com/edwardBernal2026/IntegracionContinuaEntrega4/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/edwardBernal2026/IntegracionContinuaEntrega4/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/edwardBernal2026/IntegracionContinuaEntrega4/releases/tag/v1.0.0
