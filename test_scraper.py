"""
Script de prueba para verificar que el scraper funciona correctamente.

Este script:
1. Prueba la funcion scrape_pdp con una URL de ejemplo
2. Imprime el resultado en formato JSON legible
3. Permite verificar que todos los campos se extraen correctamente

Uso:
    python test_scraper.py
"""

import json
from scraping import scrape_pdp


def test_single_url():
    """
    Prueba el scraper con una URL de ejemplo.
    
    IMPORTANTE: Cambia esta URL por una URL real de Goofish que quieras probar.
    """
    # URL de ejemplo - DEBES CAMBIAR ESTO por una URL real del CSV
    test_url = "https://www.goofish.com/item/995598771021"
    
    print("=" * 60)
    print("PROBANDO SCRAPER DE GOOFISH")
    print("=" * 60)
    print(f"\nURL a scrapear: {test_url}\n")
    
    # Llamar a la funcion de scraping
    result = scrape_pdp(test_url)
    
    # Verificar resultado
    if result:
        print("\nRESULTADO EXITOSO:")
        print("-" * 60)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("-" * 60)
        
        # Verificar que todos los campos requeridos esten presentes
        required_fields = [
            'ITEM_ID', 'CATEGORY_ID', 'TITLE', 'IMAGES', 'SOLD_PRICE',
            'BROWSE_COUNT', 'WANT_COUNT', 'COLLECT_COUNT', 'QUANTITY',
            'GMT_CREATE', 'SELLER_ID'
        ]
        
        missing_fields = [field for field in required_fields if field not in result]
        
        if missing_fields:
            print(f"\nADVERTENCIA: Campos faltantes: {missing_fields}")
        else:
            print("\nTodos los campos requeridos estan presentes.")
        
    else:
        print("\nERROR: No se pudo scrapear el producto.")
       


if __name__ == "__main__":
    test_single_url()
