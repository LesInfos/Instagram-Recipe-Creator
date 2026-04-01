import requests
import pandas as pd
import re
import json
from tqdm import tqdm

OLLAMA_URL = "http://localhost:11435/api/generate"
MODEL = "llama3.1:8b"
INPUT_FILES = ["Textfiles\\recipecaptions1.txt", "\Textfiles\\recipecaptions2.txt:", "Textfiles\\recipecaptions3.txt"]
INPUT_FILE = "recipecaptionsFull.txt"
OUTPUT_FILE = "recipes.csv"


def combine_text_files(files, output_file):
    with open(output_file, "w", encoding="utf-8") as outfile:
        for fname in files:
            with open(fname, "r", encoding="utf-8") as infile:
                outfile.write(infile.read())
                outfile.write("\n")  # optional: add a newline between files



def split_recipes(text):
    """
    Split by Instagram URLs – works for your exact scrape format.
    """
    chunks = re.split(r"(https://www\.instagram\.com/reel/[^\\s]+)", text)
    recipes = []

    for i in range(1, len(chunks), 2):
        url = chunks[i].strip()
        content = chunks[i + 1].strip()
        recipes.append(url + "\n" + content)

    return recipes


def call_llm(text):
    prompt = f"""
You are a data extraction system.

Extract these fields from the Instagram recipe text and return ONLY valid JSON:

{{
  "recipe_name": string,
  "instagram_link": string,
  "meal_type": one of ["breakfast","lunch","dinner","dessert","snack","drink","coffee"],
  "prep_time_minutes": integer or null,
  "ingredients": list of strings
}}

Rules:
- Meal type MUST be inferred from hashtags & description if not explicit.
- Prep time should be estimated if missing.
- Ingredients should be cleaned (no emojis, no quantities merged).
- If a value is missing, return null.
- Output ONLY valid JSON. No commentary.

TEXT:
{text}
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "temperature": 0,
            "stream": False
        },
        timeout=120
    )

    raw = response.json()["response"]

    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None

    try:
        return json.loads(match.group())
    except:
        return None


def main():
    # combine_text_files(INPUT_FILES, INPUT_FILE)



    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        raw_text = f.read()

    recipes = split_recipes(raw_text)

    print(f"✅ Found {len(recipes)} recipes\n")

    rows = []

    for recipe in tqdm(recipes):
        data = call_llm(recipe)

        if not data:
            print("❌ Failed to parse:\n", recipe[:200])
            continue

        rows.append({
            "Recipe Name": data.get("recipe_name"),
            "Instagram Link": data.get("instagram_link"),
            "Meal Type": data.get("meal_type"),
            "Prep Time (min)": data.get("prep_time_minutes"),
            "Ingredients": ", ".join(data.get("ingredients", [])) if data.get("ingredients") else ""
        })

    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_FILE, index=False)

    print(f"\n✅ Saved CSV → {OUTPUT_FILE}")


if __name__ == "__main__":
    main()