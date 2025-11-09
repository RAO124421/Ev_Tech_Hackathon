from flask import Flask, request, render_template
import difflib, re, oracledb, subprocess, json

app = Flask(__name__)

# Oracle DB Configuration
oracledb.init_oracle_client(lib_dir=r"C:\oraclexe\instantclient_11_2")

def get_db_connection():
    dsn = "localhost:1521/xe"
    return oracledb.connect(user="system", password="3656", dsn=dsn)

def extract_and_clean(data):
    """Normalize and lowercase text for consistent comparison."""
    return {k: re.sub(r'\s+', ' ', v.strip().lower()) if v else "" for k, v in data.items()}

def calculate_confidence(a, b):
    """Return similarity ratio between two strings."""
    if not a or not b:
        return 0.0
    return round(difflib.SequenceMatcher(None, a, b).ratio(), 2)

def reasoning_agent(scores):
    """Generate decision and explanation based on field scores."""
    if scores["overall"] >= 0.85:
        decision = "Fully Validated ✅"
    elif scores["overall"] >= 0.6:
        decision = "Partially Validated ⚠️"
    else:
        decision = "Rejected ❌"

    issues = []
    if scores["name_conf"] < 0.5: issues.append("Name inconsistent.")
    if scores["phone_conf"] < 0.5: issues.append("Phone mismatch.")
    if scores["address_conf"] < 0.5: issues.append("Address differs.")
    if scores["email_conf"] < 0.5: issues.append("Email mismatch.")
    explanation = " ".join(issues) if issues else "All fields match closely with registry data."

    return {"decision": decision, "explanation": explanation}

def fetch_real_data(npi_id):
    """Fetch data silently using headless Bot.py scraper."""
    try:
        result = subprocess.run(
            ["python", "Bot.py", npi_id],
            capture_output=True, text=True, timeout=25
        )
        return json.loads(result.stdout.strip()) if result.stdout else {}
    except Exception as e:
        print("Error fetching data:", e)
        return {}

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/validate', methods=['POST'])
def validate_data():
    # Get user input
    user_data = {
        "npi_id": request.form.get("npi_id"),
        "name": request.form.get("name"),
        "phone": request.form.get("phone"),
        "email": request.form.get("email"),
        "address": request.form.get("address")
    }

    # Clean data
    cleaned = extract_and_clean(user_data)

    # Fetch actual NPI data
    api_data = fetch_real_data(user_data["npi_id"])

    # Calculate field-level confidence
    scores = {
        "name_conf": calculate_confidence(cleaned["name"], api_data.get("name", "")),
        "phone_conf": calculate_confidence(cleaned["phone"], api_data.get("phone", "")),
        "address_conf": calculate_confidence(cleaned["address"], api_data.get("address", "")),
        "email_conf": calculate_confidence(cleaned["email"], api_data.get("email", ""))
    }
    scores["overall"] = round(sum(scores.values()) / len(scores), 2)

    # Generate reasoning
    reasoning = reasoning_agent(scores)

    # Insert into Oracle DB
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO VALIDATION_LOG
            (LOG_ID, NPI_ID, USER_NAME, USER_PHONE, USER_EMAIL, USER_ADDRESS,
             API_NAME, API_PHONE, API_EMAIL, API_ADDRESS,
             CONF_NAME, CONF_PHONE, CONF_EMAIL, CONF_ADDRESS, OVERALL_CONF,
             STATUS, EXPLANATION, CREATED_AT)
            VALUES (VALIDATION_LOG_SEQ.NEXTVAL,
                    :1, :2, :3, :4, :5,
                    :6, :7, :8, :9,
                    :10, :11, :12, :13, :14,
                    :15, :16, SYSTIMESTAMP)
        """, (
            user_data['npi_id'], user_data['name'], user_data['phone'], user_data['email'], user_data['address'],
            api_data.get('name', ''), api_data.get('phone', ''), api_data.get('email', ''), api_data.get('address', ''),
            scores['name_conf'], scores['phone_conf'], scores['email_conf'], scores['address_conf'], scores['overall'],
            reasoning['decision'], reasoning['explanation']
        ))
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print("DB Error:", e)

    # Render results
    return render_template('result.html', user=user_data, api=api_data, scores=scores, reasoning=reasoning)

if __name__ == '__main__':
    app.run(debug=True)



# --- auto-inserted integration code ---
try:
    from integrations.info_agent_v2_client import perform_task
    print("Info-agent client imported (integration active).")
except Exception as _:
    def perform_task(payload):
        raise RuntimeError("info-agent client not available")
# --- end auto-insert ---



# ## AUTO-EXAMPLE-CALL
if __name__ == "__main__":
    # Example payload to exercise the integrated info-agent functionality.
    try:
        sample = {"example": "hello from Ey Tech", "timestamp": None}
        import datetime
        sample["timestamp"] = datetime.datetime.utcnow().isoformat()
        print("\n--- Running example perform_task(payload) against info-agent (HTTP then fallback) ---")
        res = perform_task(sample)
        print("Result from perform_task:", res)
    except Exception as e:
        print("Example perform_task failed:", e)
# ## END AUTO-EXAMPLE-CALL
