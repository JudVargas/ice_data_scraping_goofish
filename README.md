# Goofish Scraper - Technical Assessment

Microservicio FastAPI para scraping de productos de Goofish (Taobao Idle). Desarrollado por Juan David Vargas Machete para Iceberg Data.

## Requisitos

- Python 3.8+
- Proxy Netnut configurado (proporcionado por Iceberg Data)
- Cookies válidas de Goofish

## Instalación

```bash
pip install -r requirements.txt
```

## Configuración

### Actualizar Cookies

Las cookies en `scraping.py` pueden expirar. Para obtener nuevas:

1. Abre Chrome DevTools en www.goofish.com
2. Ve a Network tab
3. Busca peticiones a `mtop.taobao.idle.pc.detail`
4. Copia las cookies y actualiza `COOKIES` en `scraping.py`

### Proxy

El proxy ya está configurado en `scraping.py`. Asegúrate de que tu IP esté autorizada contactando a info@iceberg-data.com.

## Uso

### Iniciar Servidor

```bash
python main.py
```

El servidor inicia en `http://localhost:8080`

### API Endpoints

#### 1. Scrapear URL Individual

```bash
curl "http://localhost:8080/scrapePDP?url=https://www.goofish.com/item/995598771021"
```

Retorna los 11 campos requeridos del producto.

#### 2. Procesar CSV Masivo

```bash
curl "http://localhost:8080/scrapePDP?csv_file=goofish_urls.csv&limit=100&workers=5&delay=0.2"
```

Parámetros:
- `csv_file`: Archivo CSV con columna 'URL'
- `limit`: Número de URLs a procesar (opcional)
- `workers`: Hilos paralelos (1-10, default: 5)
- `delay`: Segundos entre requests (default: 0.2)

Respuesta inmediata:
```json
{
  "message": "Procesamiento iniciado en segundo plano con hilos paralelos",
  "status_url": "/status"
}
```

#### 3. Consultar Progreso

```bash
curl "http://localhost:8080/status"
```

Retorna estado en tiempo real:
```json
{
  "is_processing": true,
  "total": 100,
  "processed": 45,
  "successful": 42,
  "failed": 3,
  "start_time": "2026-01-31T10:30:00",
  "workers": 5
}
```

## Estructura de Archivos

```
ice_data_test/
├── main.py              # FastAPI server y endpoints
├── scraping.py          # Lógica de scraping individual
├── csv_processor.py     # Procesamiento paralelo con threads
├── requirements.txt     # Dependencias
├── goofish_urls.csv     # Input: URLs a procesar
└── scraped_products.csv # Output: Datos extraídos
```

## Campos Extraídos

1. ITEM_ID
2. CATEGORY_ID
3. TITLE
4. IMAGES (separadas por |)
5. SOLD_PRICE
6. BROWSE_COUNT
7. WANT_COUNT
8. COLLECT_COUNT
9. QUANTITY
10. GMT_CREATE
11. SELLER_ID
12. URL

## Características

- Procesamiento paralelo con ThreadPoolExecutor (hasta 10 hilos)
- Hasta 2 reintentos automáticos por URL
- No reintenta errores 404
- Progreso guardado cada 10 productos
- Ejecución en segundo plano
- Consulta de estado en tiempo real
- Output CSV con encoding UTF-8

## Recomendaciones

- Para balance óptimo: `workers=5` y `delay=0.2`
- Para velocidad máxima: `workers=10` y `delay=0.1`
- Para evitar rate limiting: `workers=3` y `delay=0.5`

## Formato CSV de Entrada

El archivo debe tener una columna llamada `URL`:

```csv
URL
https://www.goofish.com/item/995598771021
https://www.goofish.com/item/123456789
```

## Troubleshooting

### Error: Proxy Error
- Verifica que tu IP esté autorizada con Iceberg Data
- Contacta a info@iceberg-data.com

### Error: FAIL_SYS_ILLEGAL_ACCESS
- Las cookies han expirado
- Actualiza `COOKIES` en `scraping.py` desde DevTools

### Procesamiento muy lento
- Aumenta `workers` (máximo 10)
- Reduce `delay` (mínimo 0.1)

### Caracteres chinos no se ven bien
- El CSV usa UTF-8 con BOM
- Abre con Excel o editor que soporte UTF-8

## Documentación API

Visita `http://localhost:8080/docs` para documentación interactiva Swagger.

## Autor

Juan David Vargas Machete
Technical Assessment - Iceberg Data
