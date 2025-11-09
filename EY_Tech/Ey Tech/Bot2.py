from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# Ask user for input
npi_number = input("Enter NPI Number: ")

# Setup Chrome WebDriver
driver = webdriver.Chrome()
driver.maximize_window()

# Open the NPI Registry page
driver.get("https://npiregistry.cms.hhs.gov/search")

# Wait for page to load
wait = WebDriverWait(driver, 15)

# Step 1: Wait for input box and type NPI dynamically
npi_input = wait.until(EC.presence_of_element_located((By.ID, "npiNumber")))
npi_input.clear()
npi_input.send_keys(npi_number)

# Step 2: Wait for search button to be clickable
search_button = wait.until(EC.element_to_be_clickable((By.NAME, "search")))

# Scroll into view and click using JS (to avoid interception issues)
driver.execute_script("arguments[0].scrollIntoView(true);", search_button)
driver.execute_script("arguments[0].click();", search_button)

# Step 3: Wait for result page to load
time.sleep(5)

# Step 4: Extract data (Name, Sex, Address, Phone, Fax)
try:
    # Name
    name = wait.until(EC.presence_of_element_located(
        (By.XPATH, "//div[@class='jumbotron']//blockquote/p[1]"))
    ).text.strip()

    # Sex
    sex = wait.until(EC.presence_of_element_located(
        (By.XPATH, "//div[@class='jumbotron']//blockquote/p[2]"))
    ).text.strip()

    # Address Section
    address_label = wait.until(EC.presence_of_element_located(
        (By.XPATH, "//td[normalize-space(text())='Primary Practice Address']"))
    )

    address_span = address_label.find_element(By.XPATH, "following-sibling::td//span")
    address_text = address_span.text.strip()

    print("\n✅ NPI Search Result:")
    print("----------------------------")
    print("Name:", name)
    print("Sex:", sex)
    print("Primary Practice Address:\n", address_text)

except Exception as e:
    print("❌ Error extracting data:", e)

# Close browser
driver.quit()
