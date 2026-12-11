# API Backend - Diego Fares Assistant

API backend que integra un asistente de OpenAI con búsqueda en Google Drive para contenido de Diego Fares.

## 🚀 Servidor en funcionamiento

**Base URL:** `http://localhost:8000`

**Documentación interactiva:** `http://localhost:8000/docs`

## 🐳 Ejecución con Docker

Requisitos: Docker con Compose v2 y el archivo `.env` en la raíz (ver `CLAUDE.md`
para las variables). El `.env` no se copia a la imagen: se monta en el contenedor
al ejecutarlo.

```bash
docker compose build        # construir la imagen (primera vez o tras cambios)
docker compose up -d api    # levantar la API en http://localhost:8000
docker compose logs -f api  # ver logs
docker compose down         # detener
```

Atajos equivalentes: `make build`, `make up`, `make logs`, `make down` (`make help`
lista todos).

Sin Docker: `pip install -r requirements.txt` y `python main.py`.

## 📅 Calendario litúrgico

El calendario de la home de [diegofares.com.ar](https://diegofares.com.ar)
(“Contemplaciones según el Calendario Litúrgico”) se sirve desde este backend.
Los cambios que lo dejaron así están en el [CHANGELOG](CHANGELOG.md).

### Cómo funciona

```
EWTN News (lecturas del día)
   │  scraping: python -m calendario actualizar
   ▼
calendario/data/contemplaciones_por_fecha/AAAA-MM-DD.json   ← lecturas de cada día
   │  + gospel_index.json / fiestas_fijas.json
   ▼
calendario/dist/ids.json                                    ← fecha → IDs de contemplaciones
   │  + calendario/data/contemplaciones.json                   (título, resumen, link…)
   ▼
GET /calendario/semana?fecha=AAAA-MM-DD                      ← este backend (Railway)
   ▼
Frontend (components/liturgical-calendar.tsx)               ← muestra la semana del próximo domingo
```

- **El frontend no guarda datos del calendario**: en cada cambio de semana pide
  `/calendario/semana` a esta API. Para sumar fechas alcanza con desplegar el
  backend; no hace falta recompilar el frontend.
- **La API relee `ids.json` y `contemplaciones.json` si cambian**, sin reiniciar.

### Actualización automática (mensual)

El workflow de GitHub Actions
[`.github/workflows/calendario-actualizar.yml`](.github/workflows/calendario-actualizar.yml)
corre el **día 1 de cada mes a las 06:00 (hora Argentina)**:

1. Ejecuta `python -m calendario actualizar`: descarga desde el día siguiente al
   último cargado hasta el último publicado y regenera `ids.json`.
2. Si hay días nuevos, commitea las lecturas y `ids.json` a `main` como
   `github-actions[bot]` (“Calendario: actualizar lecturas (N días) e ids.json”).
3. Railway detecta el push y redespliega el backend: las fechas nuevas quedan
   disponibles en el sitio.

Si no hay fechas nuevas, no commitea nada. Para lanzarlo a mano: GitHub →
Actions → **“Actualizar calendario litúrgico”** → **Run workflow**.

La fuente publica las lecturas solo hasta el **fin del año litúrgico en curso**,
así que la mayoría de los meses no hay novedades; los datos nuevos aparecen
cerca del 1er domingo de Adviento (fines de noviembre).

### Qué revisar a mano

- **Domingos sin contemplaciones**: si el evangelio de un día no está en
  `calendario/data/gospel_index.json`, ese día queda vacío (por ejemplo, el
  domingo 13/12/2026). Se revisa con `make calendario-revisar FECHA=AAAA-MM-DD`,
  se completa el índice y se corre `make calendario-indice`.
- **Si falla el workflow**: GitHub avisa por mail. Los errores de descarga quedan
  en el log del paso “Descargar lecturas nuevas…”; si cambió la página de la
  fuente, ver [calendario/README.md](calendario/README.md).
- **Si el repo es público**, GitHub pausa los workflows programados tras 60 días
  sin actividad (avisa por mail; se reactiva con un clic).

### Comandos locales

```bash
make calendario-estado       # hasta qué fecha hay datos
make calendario-actualizar   # descarga los días nuevos y regenera ids.json
make calendario-revisar FECHA=2026-12-13
```

Todos los comandos, el formato de los archivos y qué hacer si la fuente cambia
están en [calendario/README.md](calendario/README.md).

## 📝 Endpoints disponibles

### 1. **POST `/ask`** - Chat con Asistente OpenAI

Envía un mensaje al asistente de Diego Fares y obtiene respuesta con citas automáticas.

**Request:**
```json
{
    "message": "¿Qué dice Diego Fares sobre la cultura del encuentro?",
    "thread_id": "opcional_para_continuar_conversacion"
}
```

**Response:**
```json
{
    "thread_id": "thread_abc123",
    "assistant_message": "Según Diego Fares, la cultura del encuentro...[1]",
    "citations": [
        {
            "file_id": "file-xyz789",
            "file_name": "libros - papa francisco- La Cutura del Encuentro Ed Edhasa.txt",
            "quote": "La cultura del encuentro es...",
            "text": "[1]",
            "download_link": "https://drive.google.com/file/d/..."
        }
    ]
}
```

**Ejemplo JavaScript:**
```javascript
const response = await fetch('http://localhost:8000/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        message: "¿Qué opina Diego Fares sobre la esperanza?",
        thread_id: null // o el thread_id de una conversación previa
    })
});

const result = await response.json();
console.log('Respuesta:', result.assistant_message);
console.log('Citas:', result.citations);
```

---

### 2. **POST `/search-drive`** - Búsqueda en Google Drive

Busca archivos en las carpetas de Google Drive de Diego Fares.

**Carpetas disponibles:**
- `"articulos"`
- `"audios"`
- `"contemplaciones"`
- `"libros"`
- `"videos"`

**Request:**
```json
{
    "query": "cultura encuentro",
    "carpeta": "libros"
}
```

**Response:**
```json
{
    "success": true,
    "total": 3,
    "carpeta_buscada": "libros",
    "archivos": [
        {
            "id": "1ABC123",
            "name": "La Cultura del Encuentro - Diego Fares.pdf",
            "view_link": "https://drive.google.com/file/d/1ABC123/view",
            "download_link": "https://drive.google.com/file/d/1ABC123/view",
            "mime_type": "application/pdf",
            "size": "1234567",
            "modified_time": "2023-01-15T10:30:00Z"
        }
    ]
}
```

**Ejemplo JavaScript:**
```javascript
// Búsqueda en carpeta específica
const searchInFolder = async (query, folder) => {
    const response = await fetch('http://localhost:8000/search-drive', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            query: query,
            carpeta: folder
        })
    });

    const result = await response.json();
    return result.archivos;
};

// Uso
const libros = await searchInFolder("esperanza", "libros");
const audios = await searchInFolder("discernimiento", "audios");
```

**Búsqueda global (sin especificar carpeta):**
```json
{
    "query": "francisco"
}
```

---

### 3. **GET `/calendario/semana`** - Contemplaciones de una semana

Devuelve la semana (domingo a sábado) que contiene `fecha`, con el tiempo
litúrgico, el ciclo y las contemplaciones de cada día. Sin `fecha`, usa el día de
hoy en Argentina. Fecha inválida → `422`.

**Request:** `GET /calendario/semana?fecha=2026-12-20`

**Response:**
```json
{
    "desde": "2026-12-20",
    "hasta": "2026-12-26",
    "tiempo_liturgico": "Adviento",
    "ciclo": "B",
    "dias": [
        {"fecha": "2026-12-20", "lectura": "Lucas 1:26-38", "fiesta": null, "contemplaciones": [12505, 27382, 66726]}
    ],
    "contemplaciones": [
        {
            "id": 12505,
            "titulo": "Gente comprometida (Inmaculada C 2021-2)",
            "resumen": "Tomamos las primeras palabras que se refieren a María…",
            "lecturas": ["Lc 1,26-38"],
            "link": "https://drive.google.com/file/d/…/view?usp=drive_link",
            "ciclo": "C",
            "tiempo_liturgico": "Adviento",
            "dominical": false,
            "fecha": "2026-12-20",
            "fecha_original": "2021-12-08"
        }
    ],
    "datos_disponibles": {"desde": "2024-01-01", "hasta": "2027-11-25"}
}
```

- `fecha` de cada contemplación es el día del calendario al que corresponde;
  `fecha_original`, cuándo fue escrita.
- `tiempo_liturgico`: `Adviento`, `Navidad`, `Cuaresma`, `Triduo Pascual`,
  `Pascua` o `Tiempo Ordinario`.
- `datos_disponibles`: primer y último día con contemplaciones en `ids.json`.

---

### 4. **GET `/health`** - Estado del servidor

Verifica que todos los servicios estén funcionando.

**Response:**
```json
{
    "status": "healthy",
    "openai_enabled": true,
    "drive_enabled": true,
    "assistant_id": "asst_C7z5xqHOSlOFDbXWL9YaFhNR",
    "references_loaded": 980
}
```

## 🎯 Flujo de trabajo recomendado

### Para Chat con Asistente:
1. **Primera consulta**: Enviar mensaje sin `thread_id`
2. **Guardar** el `thread_id` de la respuesta
3. **Conversaciones siguientes**: Enviar con el mismo `thread_id`
4. **Mostrar citas**: Usar los `download_link` para enlaces de descarga

### Para Búsqueda en Drive:
1. **Frontend conoce las carpetas**: `["articulos", "audios", "libros", "videos", "contemplaciones"]`
2. **Usuario selecciona carpeta** en la UI
3. **Usuario escribe término** de búsqueda
4. **Enviar a `/search-drive`** con carpeta + query
5. **Mostrar resultados** con links de descarga

## ⚠️ Manejo de errores

### Error 400 - Carpeta no configurada
```json
{
    "detail": "Carpeta 'inexistente' no configurada en el servidor"
}
```

### Error 500 - Error interno
```json
{
    "detail": "Error interno: descripción del error"
}
```

### Error 504 - Timeout
```json
{
    "detail": "Request timeout - assistant took too long to respond"
}
```

## 🔧 Configuración de CORS

El servidor ya está configurado para aceptar requests desde cualquier origen. Si necesitas configuración específica, contacta al equipo backend.

## 📱 Ejemplo completo React/JS

```javascript
class DiegoFaresAPI {
    constructor() {
        this.baseURL = 'http://localhost:8000';
        this.currentThreadId = null;
    }

    async chat(message) {
        const response = await fetch(`${this.baseURL}/ask`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                thread_id: this.currentThreadId
            })
        });

        if (!response.ok) {
            throw new Error(`Error ${response.status}: ${await response.text()}`);
        }

        const result = await response.json();
        this.currentThreadId = result.thread_id; // Guardar para siguientes mensajes
        return result;
    }

    async searchDrive(query, folder = null) {
        const body = { query };
        if (folder) body.carpeta = folder;

        const response = await fetch(`${this.baseURL}/search-drive`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });

        if (!response.ok) {
            throw new Error(`Error ${response.status}: ${await response.text()}`);
        }

        return await response.json();
    }

    async health() {
        const response = await fetch(`${this.baseURL}/health`);
        return await response.json();
    }

    newConversation() {
        this.currentThreadId = null;
    }
}

// Uso
const api = new DiegoFaresAPI();

// Chat
const chatResult = await api.chat("¿Qué dice Diego Fares sobre la esperanza?");
console.log(chatResult.assistant_message);

// Búsqueda
const searchResult = await api.searchDrive("cultura encuentro", "libros");
console.log(searchResult.archivos);
```

## 📞 Contacto

Para dudas técnicas o problemas con la API, contactar al equipo de backend.