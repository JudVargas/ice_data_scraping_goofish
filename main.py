
import uvicorn
import os
import threading
from datetime import datetime
from fastapi.responses import RedirectResponse
from fastapi.openapi.utils import get_openapi
from fastapi import FastAPI, Query, BackgroundTasks
from scraping import scrape_pdp
from csv_processor import scrape_with_retry, process_csv


YOUR_NAME = "JUAN DAVID VARGAS MACHETE"

processing_status = {
    "is_processing": False,
    "total": 0,
    "processed": 0,
    "successful": 0,
    "failed": 0,
    "start_time": None,
    "end_time": None,
    "output_file": None
}

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=f"Goofish Scraping API - Developed by {YOUR_NAME}",
        version="1.0.0",    
        description="Technical Assesment Test for the position of Backend Engineer at Iceberg Data. This API is used to scrape the Goofish website and extract product information.", 
        routes=app.routes
    )
    
    if "HTTPValidationError" in openapi_schema["components"]["schemas"]:
        del openapi_schema["components"]["schemas"]["HTTPValidationError"]
    if "ValidationError" in openapi_schema["components"]["schemas"]:
        del openapi_schema["components"]["schemas"]["ValidationError"]
    
    for path in openapi_schema["paths"].values():
        for method in path.values():
            method.pop("servers", None)
            if "responses" in method:
                if "422" in method["responses"]:
                    del method["responses"]["422"]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app = FastAPI()
app.openapi = custom_openapi


def process_in_background(csv_file: str, output_file: str, limit: int, delay: float, workers: int):
    global processing_status
    
    def update_progress(processed, successful, failed, total):
        processing_status["processed"] = processed
        processing_status["successful"] = successful
        processing_status["failed"] = failed
        processing_status["total"] = total
    
    try:
        processing_status["is_processing"] = True
        processing_status["start_time"] = datetime.now().isoformat()
        processing_status["output_file"] = output_file
        
        stats = process_csv(
            csv_file=csv_file,
            output_file=output_file,
            limit=limit,
            delay=delay,
            save_interval=10,
            max_workers=workers,
            progress_callback=update_progress
        )
        
        processing_status["total"] = stats["total_processed"]
        processing_status["processed"] = stats["total_processed"]
        processing_status["successful"] = stats["successful"]
        processing_status["failed"] = stats["failed"]
        processing_status["end_time"] = datetime.now().isoformat()
        
    except Exception as e:
        processing_status["error"] = str(e)
    finally:
        processing_status["is_processing"] = False


# =================================================================
# API ENDPOINTS
# =================================================================
# Redirect to the documentation
@app.get("/", include_in_schema=False, response_class=RedirectResponse, tags=["Root"])
async def redirect_to_docs():
    return "/docs"

# Scraping function
@app.get("/scrapePDP", tags=["Scraping"])
async def scrape_pdp_endpoint(
            url: str = Query(None, description="The URL of the Goofish product to scrape"),
            csv_file: str = Query(None, description="Nombre del CSV a procesar (ej: goofish_urls.csv)"),
            limit: int = Query(None, description="Límite de URLs a procesar del CSV"),
            delay: float = Query(0.2, description="Delay en segundos entre requests"),
            workers: int = Query(5, description="Número de hilos paralelos (1-10)")
        ):
    
    if url:
        result = scrape_with_retry(url, max_retries=2)
        if result is None:
            return {"error": "No se pudo obtener datos del producto", "url": url}
        return result
    
    elif csv_file:
        global processing_status
        
        if processing_status["is_processing"]:
            return {"error": "Ya hay un procesamiento en curso. Consulta /status para ver el progreso"}
        
        if not os.path.exists(csv_file):
            return {"error": f"No se encontró el archivo {csv_file}"}
        
        if workers < 1 or workers > 10:
            return {"error": "workers debe estar entre 1 y 10"}
        
        processing_status = {
            "is_processing": True,
            "total": limit if limit else "desconocido",
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "start_time": datetime.now().isoformat(),
            "end_time": None,
            "output_file": "scraped_products.csv",
            "workers": workers
        }
        
        thread = threading.Thread(
            target=process_in_background,
            args=(csv_file, "scraped_products.csv", limit, delay, workers)
        )
        thread.daemon = True
        thread.start()
        
        return {
            "message": "Procesamiento iniciado en segundo plano con hilos paralelos",
            "csv_file": csv_file,
            "limit": limit,
            "workers": workers,
            "output_file": "scraped_products.csv",
            "status_url": "/status"
        }
    
    else:
        return {"error": "Debes proporcionar 'url' o 'csv_file'"}


@app.get("/status", tags=["Scraping"])
async def get_status():
    return processing_status


# =================================================================
# TESTING
# =================================================================
if __name__ == "__main__":
    
    uvicorn.run(app, host="0.0.0.0", port=8080)