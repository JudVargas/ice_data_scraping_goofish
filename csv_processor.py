import pandas as pd
import time
import requests
from typing import Optional, Dict, List, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from scraping import scrape_pdp


MAX_RETRIES = 2
RETRY_DELAY = 2
MAX_WORKERS = 5

results_lock = Lock()
status_callback = None


def scrape_with_retry(url: str, max_retries: int = MAX_RETRIES) -> Optional[Dict]:
    attempt = 0
    
    while attempt <= max_retries:
        try:
            result = scrape_pdp(url)
            if result is not None:
                return result
            
        except requests.exceptions.HTTPError as e:
            if e.response and e.response.status_code == 404:
                return None
            
        except (requests.exceptions.ProxyError, requests.exceptions.Timeout, Exception):
            pass
        
        attempt += 1
        if attempt <= max_retries:
            time.sleep(RETRY_DELAY)
    
    return None


def process_single_url(url: str, idx: int, total: int) -> tuple:
    product_data = scrape_with_retry(url, max_retries=MAX_RETRIES)
    
    if product_data:
        if isinstance(product_data.get('IMAGES'), list):
            product_data['IMAGES'] = ' | '.join(product_data['IMAGES'])
        product_data['URL'] = url
        return (idx, product_data, True)
    else:
        empty_row = {
            'ITEM_ID': None,
            'CATEGORY_ID': None,
            'TITLE': None,
            'IMAGES': None,
            'SOLD_PRICE': None,
            'BROWSE_COUNT': None,
            'WANT_COUNT': None,
            'COLLECT_COUNT': None,
            'QUANTITY': None,
            'GMT_CREATE': None,
            'SELLER_ID': None,
            'URL': url
        }
        return (idx, empty_row, False)


def process_csv(
    csv_file: str,
    output_file: str = 'scraped_products.csv',
    limit: Optional[int] = None,
    delay: float = 1.0,
    save_interval: int = 10,
    max_workers: int = MAX_WORKERS,
    progress_callback: Optional[Callable] = None
) -> Dict:
    df_input = pd.read_csv(csv_file)
    
    if 'URL' not in df_input.columns:
        raise ValueError("El CSV debe tener una columna llamada 'URL'")
    
    urls = df_input['URL'].tolist()
    if limit:
        urls = urls[:limit]
    
    total_urls = len(urls)
    results_dict = {}
    successful = 0
    failed = 0
    processed = 0
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {
            executor.submit(process_single_url, url, idx, total_urls): (idx, url)
            for idx, url in enumerate(urls)
        }
        
        for future in as_completed(future_to_url):
            idx, url = future_to_url[future]
            try:
                result_idx, product_data, success = future.result()
                
                with results_lock:
                    results_dict[result_idx] = product_data
                    processed += 1
                    if success:
                        successful += 1
                    else:
                        failed += 1
                    
                    if progress_callback:
                        progress_callback(processed, successful, failed, total_urls)
                    
                    if processed % save_interval == 0 or processed == total_urls:
                        results_list = [results_dict[i] for i in sorted(results_dict.keys())]
                        df_output = pd.DataFrame(results_list)
                        df_output.to_csv(output_file, index=False, encoding='utf-8-sig', sep=',')
                
            except Exception as e:
                with results_lock:
                    failed += 1
                    processed += 1
                    if progress_callback:
                        progress_callback(processed, successful, failed, total_urls)
            
            time.sleep(delay / max_workers)
    
    results_list = [results_dict[i] for i in sorted(results_dict.keys())]
    df_output = pd.DataFrame(results_list)
    df_output.to_csv(output_file, index=False, encoding='utf-8-sig', sep=',')
    
    return {
        "status": "completed",
        "total_processed": total_urls,
        "successful": successful,
        "failed": failed,
        "success_rate": round((successful / total_urls * 100), 2) if total_urls > 0 else 0,
        "output_file": output_file
    }
