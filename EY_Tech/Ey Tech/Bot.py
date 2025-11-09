import sys, json, time, re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def format_phone(phone_raw):
    """Format phone number to 10-digit plain form."""
    digits = re.sub(r"\D", "", phone_raw)
    return digits[-10:] if len(digits) >= 10 else digits

def clean_address_block(raw_text):
    """Clean address and extract phone number."""
    phone_match = re.search(r"Phone:\s*([\d\-\(\)\s]+)", raw_text)
    phone = format_phone(phone_match.group(1)) if phone_match else ""

    # Remove unwanted sections
    cleaned = re.sub(r"Phone:.*", "", raw_text)
    cleaned = re.sub(r"Fax:.*", "", cleaned)
    cleaned = re.sub(r"View Map", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()

    return cleaned, phone

def normalize_case(text):
    """Normalize text to Title Case for consistent comparison."""
    return re.sub(r"\s+", " ", text.strip().title())

def fetch_npi_data(npi_number):
    """Fetch provider details from NPI Registry (headless)."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--log-level=3")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 15)

    driver.get("https://npiregistry.cms.hhs.gov/search")

    try:
        # Search by NPI
        npi_input = wait.until(EC.presence_of_element_located((By.ID, "npiNumber")))
        npi_input.clear()
        npi_input.send_keys(npi_number)

        search_button = wait.until(EC.element_to_be_clickable((By.NAME, "search")))
        driver.execute_script("arguments[0].click();", search_button)
        time.sleep(5)

        # Extract name and sex
        name_raw = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//div[@class='jumbotron']//blockquote/p[1]"))
        ).text.strip()

        sex_raw = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//div[@class='jumbotron']//blockquote/p[2]"))
        ).text.strip()

        # Extract address block
        address_label = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//td[normalize-space(text())='Primary Practice Address']"))
        )
        address_span = address_label.find_element(By.XPATH, "following-sibling::td//span")
        address_text = address_span.text.strip()

        # Clean address & phone
        address, phone = clean_address_block(address_text)

        # Extract email (if available)
        try:
            email_elem = driver.find_element(
                By.XPATH, "//div[@style='max-width: 300px; word-wrap: break-word;']"
            )
            email_text = email_elem.text.strip()
        except Exception:
            email_text = ""

        result = {
            "name": normalize_case(name_raw),
            "sex": sex_raw.capitalize(),
            "address": normalize_case(address),
            "phone": phone,
            "email": email_text
        }

    except Exception as e:
        result = {"error": str(e)}

    finally:
        driver.quit()

    return result

if __name__ == "__main__":
    npi_number = sys.argv[1] if len(sys.argv) > 1 else ""
    data = fetch_npi_data(npi_number)
    print(json.dumps(data))
