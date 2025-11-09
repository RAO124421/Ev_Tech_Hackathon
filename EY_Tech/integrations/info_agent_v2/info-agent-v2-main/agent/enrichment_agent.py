# agent/enrichment_agent.py

import re, json, requests, pdfplumber
from bs4 import BeautifulSoup
from langgraph.graph import StateGraph
from rich.console import Console
from dotenv import load_dotenv
import os

load_dotenv()

TAVILY_API_KEY = os.environ.get("tavily_api_key")
GEOAPIFY_KEY = os.environ.get("geoapify_api_key")

console = Console()


# ---------------------------------
# Tavily Search Tool 
# ---------------------------------

def tavily_search_tool(query: str):
    console.print(f"[yellow]Searching Tavily for:[/yellow] {query}")
    url = "https://api.tavily.com/search"
    payload = {"query": query, "page": 1}
    headers = {"Authorization": f"Bearer {TAVILY_API_KEY}"}
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        console.print(f"[blue]Raw Tavily response (first 500 chars):[/blue]\n{resp.text[:500]}")
        data = resp.json()
     
        links = [r.get("url") for r in data.get("results", []) if r.get("url")]
        console.print(f"[green]✅ Found {len(links)} result links[/green]")
        return links, data
    except Exception as e:
        console.print(f"[red]❌ Tavily search failed:[/red] {e}")
        return [], {}


# DuckDuckGo Search Tool
def duckduckgo_search(query: str):
    console.print(f"[yellow]🔍 DuckDuckGo searching for:[/yellow] {query}")
    url = f"https://duckduckgo.com/html/?q={query.replace(' ', '+')}"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        console.print(f"[blue]Raw DuckDuckGo response (first 500 chars):[/blue]\n{r.text[:500]}")
        soup = BeautifulSoup(r.text, "lxml")
        results = []
        for a in soup.select("a.result__a"):
            href = a.get("href")
            if href and href.startswith("http"):
                results.append(href)
        console.print(f"[green]✅ Found {len(results)} DuckDuckGo links[/green]")
        return results, r.text  # return raw HTML for debug
    except Exception as e:
        console.print(f"[red]❌ DuckDuckGo search failed:[/red] {e}")
        return [], ""

# Geoapify Search Tool
def geoapify_search(query: str, location: str):
    console.print(f"[yellow]📍 Searching Geoapify for:[/yellow] {query}, {location}")
    url = "https://api.geoapify.com/v2/places"
    params = {
        "text": f"{query} {location}",
        "apiKey": GEOAPIFY_KEY,
        "limit": 5
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        console.print(f"[blue]Raw Geoapify response (first 500 chars):[/blue]\n{r.text[:500]}")
        data = r.json()
        results = data.get("features", [])
        if results:
            first = results[0]["properties"]
            console.print(f"[green]✅ Found via Geoapify: {first.get('name')}[/green]")
            return {
                "name": first.get("name"),
                "practice_location": first.get("formatted"),
                "specialties": [],
                "board_certifications": [],
                "education": "",
                "experience_years": "",
                "hospital_affiliations": []
            }, data  # return full JSON
        else:
            console.print("[red]⚠️ No results from Geoapify.[/red]")
            return None, data
    except Exception as e:
        console.print(f"[red]❌ Geoapify API failed:[/red] {e}")
        return None, {}

# ---------------------------------
# Web/PDF Scraper
# ---------------------------------
def scrape_tool(url: str):
    console.print(f"[yellow]Scraping:[/yellow] {url}")
    try:
        if url.lower().endswith(".pdf"):
            r = requests.get(url, timeout=10)
            with open("temp.pdf", "wb") as f:
                f.write(r.content)
            text = ""
            with pdfplumber.open("temp.pdf") as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""
            console.print(f"[green]📄 Extracted text from PDF ({len(text)} chars)[/green]")
            return text
        else:
            r = requests.get(url, timeout=10)
            soup = BeautifulSoup(r.text, "lxml")
            text = " ".join(p.get_text(strip=True) for p in soup.find_all(["p", "li", "td"]))
            console.print(f"[green]🌐 Extracted {len(text)} chars from HTML[/green]")
            return text
    except Exception as e:
        console.print(f"[red]❌ Failed to scrape {url}: {e}[/red]")
        return ""

# ---------------------------------
# Local Ollama Query
# ---------------------------------
def ollama_query(prompt):
    console.print("[yellow]🧠 Sending prompt to local Ollama...[/yellow]")
    payload = {"model": "deepseek-r1:1.5b", "prompt": prompt, "stream": False}
    try:
        r = requests.post("http://localhost:11434/api/generate", json=payload, timeout=240) 
        response = r.json().get("response", "").strip()
        console.print(f"[green]✅ Ollama response received ({len(response)} chars)[/green]")
        console.print(response)
        return response
    except Exception as e:
        console.print(f"[red]❌ Ollama call failed:[/red] {e}")
        return ""


# ---------------------------------
# Graph Pipeline

graph = StateGraph(dict)

# ------------------------------
# Search Provider
# ------------------------------
def search_provider(state):
    user_input = state.get("query") or {}
    name = user_input.get("name", "")
    speciality = user_input.get("speciality", "")
    location = user_input.get("location", "")

    query_text = f"{name} {speciality} {location} doctor profile".strip()
    links, raw_json = tavily_search_tool(query_text)

    if not links:
        links, _ = duckduckgo_search(query_text)

    if not links:
        geo_data, _ = geoapify_search(query_text, location)
        if geo_data:
            return {"links": [], "raw_content": json.dumps(geo_data)}

    return {"links": links, "query": user_input}


# ------------------------------
# Extract Content
# ------------------------------
def extract_content(state):
    contents = []
    for link in state.get("links", []):
        text = scrape_tool(link)
        if text:
            contents.append(text)

    combined_text = " ".join(contents)
    console.print(f"[yellow]🗂️ Total scraped text length:[/yellow] {len(combined_text)}")
    console.print(f"[yellow]Links to scrape:[/yellow] {state.get('links', [])}")

    return {
        "raw_content": combined_text,
        "query": state.get("query", {})  # pass query forward
    }


# ------------------------------
# Summarize Provider
# ------------------------------
def summarize_provider(state):
    console.print("[yellow]🔎 Summarizing extracted info...[/yellow]")

    raw_text = state.get("raw_content", "")[:30000]
    chunk_size = 3000
    chunks = [raw_text[i:i+chunk_size] for i in range(0, len(raw_text), chunk_size)]

    final_data = {
        "name": "",
        "education": "",
        "specialties": [],
        "board_certifications": [],
        "practice_location": "",
        "experience_years": "",
        "hospital_affiliations": []
    }

    for idx, chunk in enumerate(chunks, 1):
        console.print(f"[yellow]🧩 Processing chunk {idx}/{len(chunks)} ({len(chunk)} chars)...[/yellow]")
        prompt = f"""
        You are a doctor profile enrichment agent. Go through provided data and get the recent and most accurate information. Extract JSON info with only the following fields.
        If you find nothing, return all fields with empty values.

        {{
          "name": "",
          "education": "",
          "specialties": [],
          "board_certifications": [],
          "practice_location": "",
          "experience_years": "",
          "hospital_affiliations": []
        }}

        Text: {chunk}
        """
        resp = ollama_query(prompt)
        clean_resp = re.sub(r"```json|```", "", resp).strip()
        if not clean_resp:
            continue

        try:
            data = json.loads(clean_resp)
        except json.JSONDecodeError:
            console.print(f"[red]⚠️ Chunk {idx} JSON parsing failed, skipping.[/red]")
            continue

 
        for key in final_data:
            if isinstance(final_data[key], list) and isinstance(data.get(key, []), list):
                final_data[key] = list(set(final_data[key] + data.get(key, [])))
            elif not final_data[key] and data.get(key):
                final_data[key] = data[key]

    # Fallbacks
    query = state.get("query", {})
    if not final_data["name"] and query.get("name"):
        final_data["name"] = query["name"]
    if not final_data["practice_location"] and query.get("location"):
        final_data["practice_location"] = query.get("location", "")

    console.print("[blue]🧩 Final parsed JSON:[/blue]")
    console.print_json(data=final_data)
    return {"summary": final_data}


# ------------------------------
# Graph Definition
# ------------------------------
graph.add_node("search_provider", search_provider)
graph.add_node("extract_content", extract_content)
graph.add_node("summarize_provider", summarize_provider)
graph.set_entry_point("search_provider")
graph.add_edge("search_provider", "extract_content")
graph.add_edge("extract_content", "summarize_provider")

compiled_graph = graph.compile()


# ------------------------------
# Main Enrichment Function
# ------------------------------
def enrich_data(query_data):
    console.print(f"[cyan]\n=== Enriching Data for: {query_data.get('name', '')} ===[/cyan]")
    state = compiled_graph.invoke({"query": query_data})

    result = {
        "name": query_data.get("name", ""),
        "profile": state.get("summary", {}),
        "sources": state.get("links", [])
    }

    console.print("[green]\n✅ Enrichment completed successfully![/green]")
    console.print_json(data=result)
    return result