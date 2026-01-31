import requests
import hashlib
import time
import json
import re
from typing import Dict, Optional
from urllib.parse import urlparse, parse_qs


PROXY_CONFIG = {
    'http': 'http://codify-dc-any:58ADAB79s03h8TJ@gw.netnut.net:5959',
    'https': 'http://codify-dc-any:58ADAB79s03h8TJ@gw.netnut.net:5959'
}

COOKIES = {
    'cna': 'pyYFIqU8JHMBASgDmBDtBYvV',
    'cookie2': '1dcae382bff2e4ec034e6d98d189e5a9',
    'mtop_partitioned_detect': '1',
    '_m_h5_tk': 'd18e59dfde6a88ccc386329dd26d06b3_1769890159389',
    '_m_h5_tk_enc': 'c4f0a305682ebfe3da4787c3c70dea43',
    'xlly_s': '1',
    '_samesite_flag_': 'true',
    't': '62c230091252b806d8fda201383892fd',
    '_tb_token_': 'e55885378eee5',
    'tfstk': 'g7zZI___-NQaBjBua70VzhJq0ZgtuqW5urMjiSVm1ADM5F90Y82KCoZsCIrUnJnsIlMXuruTRlTjCO34i8gVFT_5P5FtJqX5F_sf0QumiZMcAcbjuw3RFT_5RGAnuOW71I9032cxKfcmicfexjGxoE00nvmnZb9ioq2cTDctMfYMjqbn-jDnnq00nWfEGvcioq20t6lxwgPgielSj12EgnatmfoZE5D3h-an_LMusv8DoAlZbGNiLEY08o2-xHHG2BMx5AFs_-QJWVm42SG4QN8g37ULLX2luUMg97ZSXPbJD0uipmag_O74TrkZqPmeGEFrWj2m0kByPfu_Y0zaXsp3s8MaqVFXaONE4ko-tDA2jVZ7NrnuSNJ-d0h4CvwlreunmgWXHXXDKrEwnnoi9Xk5T6JzRPCZ51uRTnKxx4hEF1G6Dnni9EtazU-vDDc-TY1s1',
}

HEADERS = {
    'accept': 'application/json',
    'accept-language': 'es-CO,es-US;q=0.9,es;q=0.8,az-AZ;q=0.7,az;q=0.6,es-419;q=0.5',
    'content-type': 'application/x-www-form-urlencoded',
    'origin': 'https://www.goofish.com',
    'priority': 'u=1, i',
    'referer': 'https://www.goofish.com/',
    'sec-ch-ua': '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-site',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36',
}

def extract_item_id_from_url(url: str) -> Optional[str]:
    """
    Extrae el item_id de la URL del producto.
    Ejemplo: https://www.goofish.com/item/995598771021 -> 995598771021
    """
    try:
        if not isinstance(url, str):
            return None

        parsed = urlparse(url)

        # Caso 1: ID como query param (?id=XXXX)
        query = parse_qs(parsed.query)
        if "id" in query and query["id"]:
            item_id = query["id"][0]
            if item_id.isdigit():
                return item_id

        # Caso 2: ID en el path (/item/XXXX)
        match = re.search(r"/item/(\d+)", parsed.path)
        if match:
            return match.group(1)

        return None
    except Exception as e:
        return None


def generate_sign(token: str, timestamp: str, app_key: str, data: str) -> str:
    """
    Genera la firma MD5 requerida para la autenticación en la API de Goofish.
    """
    string_to_hash = f"{token}&{timestamp}&{app_key}&{data}"
    sign = hashlib.md5(string_to_hash.encode('utf-8')).hexdigest()
    return sign

def extract_image_urls(shareinfo_str: list[dict]) -> list[str]:
    """
    Extrae las URLs de las imágenes desde la lista de diccionarios shareinfo_str.
    """
    try:
        return [
            img["url"]
            for img in shareinfo_str
            if isinstance(img, dict) and img.get("url")
        ]
    except Exception:
        return None


def parse_product_data(response_json: dict) -> Optional[Dict]:
    """
    Parsea la respuesta JSON de la API y extrae los campos requeridos.
    """
    try:
        if 'ret' not in response_json or response_json['ret'][0] != 'SUCCESS::调用成功':
            return None
        
        data = response_json.get('data', {})
        if not data:
            return None
        
        product_info = {
            'ITEM_ID': data.get('trackParams', {}).get('itemId'),
            'CATEGORY_ID': data.get('trackParams', {}).get('categoryId'),
            'TITLE': data.get('itemDO', {}).get('title'),
            'IMAGES': extract_image_urls(data.get('itemDO', {}).get('imageInfos', [])),
            'SOLD_PRICE': data.get('itemDO', {}).get('soldPrice'),
            'BROWSE_COUNT': data.get('itemDO', {}).get('browseCnt', {}) or 0,
            'WANT_COUNT': data.get('itemDO', {}).get('wantCnt') or 0,
            'COLLECT_COUNT': data.get('itemDO', {}).get('collectCnt') or 0,
            'QUANTITY': data.get('itemDO', {}).get('quantity') or 1,
            'GMT_CREATE': data.get('itemDO').get('GMT_CREATE_DATE_KEY'),
            'SELLER_ID': data.get('sellerDO', {}).get('sellerId'),
        }
        
        return product_info
        
    except Exception:
        return None

def scrape_pdp(url: str) -> Optional[Dict]:
    """
    Funcion principal que scrapea un producto de Goofish.
    
    Esta funcion:
    1. Extrae el ID del producto de la URL
    2. Genera la firma de autenticacion
    3. Hace la peticion a la API de Goofish
    4. Parsea y retorna los datos estructurados
    
    Args:
        url: URL completa del producto en Goofish
        
    Returns:
        Diccionario con los 11 campos requeridos, o None si hay error
    """
    try:
        item_id = extract_item_id_from_url(url)
        
        if not item_id:
            print(f"No se pudo extraer item_id de la URL: {url}")
            return None
        
        print(f"Procesando item_id: {item_id}")
        
        
        # Timestamp actual en milisegundos
        timestamp = str(int(time.time() * 1000))
        
        # App Key de Goofish
        app_key = "34839810"
        
        # El payload contiene el ID del producto
        data_payload = json.dumps({"itemId": item_id})
        
        
        # El token es la primera parte de la cookie, antes del guion bajo        
        token = COOKIES['_m_h5_tk'].split('_')[0]
        
        # Generar el sign requerido
        sign = generate_sign(token, timestamp, app_key, data_payload)
        
        # Parametros de la peticion
        params = {
            'jsv': '2.7.2',
            'appKey': app_key,
            't': timestamp,
            'sign': sign,
            'v': '1.0',
            'type': 'originaljson',
            'accountSite': 'xianyu',
            'dataType': 'json',
            'timeout': '20000',
            'api': 'mtop.taobao.idle.pc.detail',
            'sessionOption': 'AutoLoginOnly',
            'spm_cnt': 'a21ybx.item.0.0',
        }
        
        # Hacer la peticion POST a la API de Goofish        
        response = requests.post(
            'https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/',
            params=params,
            cookies=COOKIES,
            headers=HEADERS,
            data={'data': data_payload},
            proxies=PROXY_CONFIG,
            timeout=20
        )
        
        
        if response.status_code != 200:
            print(f"Error HTTP {response.status_code} para item {item_id}")
            return None
        
        
        json_data = response.json()
        
        product_data = parse_product_data(json_data)
        
        if product_data:
            print(f"Producto {item_id} scrapeado exitosamente")
        
        return product_data
        
    except requests.exceptions.ProxyError as e:
        print(f"Error de proxy: {str(e)}")
        return None
    
    except requests.exceptions.Timeout:
        print(f"Timeout al procesar {url}")
        return None
    
    except Exception as e:
        print(f"Error inesperado scrapeando {url}: {str(e)}")
        return None