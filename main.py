from fastapi import FastAPI
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
import re
import time
import math

app = FastAPI()

def get_data_from_site(product_name):
    options = Options()
    options.add_argument("--headless")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    
    # חיפוש (כרגע באתר אחד כדוגמה, אפשר להוסיף את כולם באותה שיטה)
    search_url = f"https://www.ace.co.il/catalogsearch/result/?q={product_name.replace(' ', '+')}"
    
    result = {"price": 0, "coverage": 0}
    
    try:
        driver.get(search_url)
        time.sleep(5)
        
        body_text = driver.find_element(By.TAG_NAME, "body").text
        
        # חילוץ מחיר
        prices = re.findall(r'(\d{2,4}(?:\.\d{1,2})?)', body_text)
        if prices:
            result["price"] = min([float(p) for p in prices if float(p) > 20])
        
        # חילוץ כושר כיסוי (מנסה למצוא מספר לפני המילה מ"ר)
        coverage_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:מ"ר|כיסוי)', body_text)
        if coverage_match:
            result["coverage"] = float(coverage_match.group(1))
        else:
            # הגדרות ברירת מחדל חכמות אם לא נמצא באתר
            if "צבע" in product_name: result["coverage"] = 8 # מ"ר לליטר
            elif "דבק" in product_name: result["coverage"] = 5 # ק"ג למ"ר
            elif "שליכט" in product_name: result["coverage"] = 12 # מ"ר לפח
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        driver.quit()
    return result

@app.get("/estimate")
def estimate(product: str, area: float, waste_factor: float = 1.1):
    """
    area: השטח שהקבלן הזין
    waste_factor: מקדם פחת (1.1 = 10% תוספת ביטחון)
    """
    data = get_data_from_site(product)
    
    if data["coverage"] > 0:
        # חישוב שטח כולל עם פחת
        total_area_with_waste = area * waste_factor
        
        # עיגול כלפי מעלה של כמות היחידות (אי אפשר לקנות חצי פח צבע)
        units_needed = math.ceil(total_area_with_waste / data["coverage"])
        
        total_cost = units_needed * data["price"]
    else:
        units_needed = 0
        total_cost = 0

    return {
        "מוצר": product,
        "שטח_נטו": f"{area} מ\"ר",
        "שטח_כולל_פחת": f"{total_area_with_waste:.1f} מ\"ר",
        "כושר_כיסוי_ליחידה": f"{data['coverage']} מ\"ר",
        "כמות_לקנייה": f"{units_needed} יחידות (מעוגל למעלה)",
        "מחיר_ליחידה": f"{data['price']} ₪",
        "סהכ_לתשלום": f"{total_cost:.2f} ₪"
    }