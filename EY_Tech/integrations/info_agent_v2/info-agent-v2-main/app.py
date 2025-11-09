# app.py

from flask import Flask, render_template, request
from agent.enrichment_agent import *
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)


TAVILY_API_KEY = os.environ.get("tavily_api_key")
GEOAPIFY_KEY = os.environ.get("geoapify_api_key")

from flask import Flask, render_template, request
from agent.enrichment_agent import enrich_data

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route("/enrich", methods=["POST"])
def enrich():
    name = request.form.get("name")
    speciality = request.form.get("speciality", "")
    location = request.form.get("location", "")
    notes = request.form.get("notes", "")

    query_data = {
        "name": name,
        "speciality": speciality,
        "location": location,
        "notes": notes
    }

    result = enrich_data(query_data)
    return render_template("result.html", result=result)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
