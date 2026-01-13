import smtplib
import json
import os
import spacy
import requests
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session
from sentence_transformers import SentenceTransformer, util
from difflib import get_close_matches

EMAIL_ADDRESS = "bon.appetiittt@gmail.com"
EMAIL_PASSWORD = "rpnw qnao nbce ficw"
TO_EMAIL = "udhayatselvan@gmail.com"

SPOONACULAR_API_KEY = "37c5f11df8704f40a431000be103a2f2" # NOTE: API key should be moved to environment variables for production

app = Flask(__name__)
app.secret_key = 'my_super_secret_key'

nlp = spacy.load("en_core_web_sm")
sbert_model = SentenceTransformer('all-MiniLM-L6-v2')

GROCERY_FILE = 'grocery_data.json'

def load_grocery_data():
    if not os.path.exists(GROCERY_FILE):
        return {}
    with open(GROCERY_FILE, 'r') as f:
        return json.load(f)

def save_grocery_data(data):
    with open(GROCERY_FILE, 'w') as f:
        json.dump(data, f, indent=2)

grocery_data = load_grocery_data()

intent_phrases = {
    "get_expiry_date": [
        "when does it expire", "what is the expiry date", "how long is it good for",
        "did it expire", "is it expired", "has it expired"
    ],
    "get_nutrition": [
        "nutritional info", "nutrition facts", "what nutrients", "calories in", "is it healthy",
        "nutritional value", "tell me about the nutritional value", "nutrition information", 
        "nutritional content", "nutrition of", "what is the nutrition of", "tell me the nutrition of"
    ],
    "check_availability": [
        "do I have", "is there any", "check stock", "how much do I have",
        "are there any", "do we have", "are there eggs", "availability of eggs", "eggs availability",
        "do we have yogurt", "is yogurt available"
    ],
    "list_available": [
        "what items are left", "what do we have", "list all available items", "show groceries",
        "what do we have in the pantry", "what is in the kitchen", "what all the items do we have"
    ],
    "list_finished": [
        "what do I need to buy", "what is missing", "what's out of stock", "what have we run out of"
    ],
    "suggest_recipe": [
        "suggest a recipe", "recipe ideas", "what can I cook", "give me a recipe",
        "recipe suggestions", "what to cook with", "recipe with", "what can I make",
        "cook something with what I have", "recipe ideas", "dinner ideas", "what to make"
    ]
}

def suggest_recipe():
    available_items = [item for item, data in grocery_data.items()
                       if data.get("status") == "available" and data.get("quantity", 0) > 0]
    if not available_items:
        return "You don't have any ingredients to suggest a recipe."

    ingredients_query = ",".join(available_items)
    url = "https://api.spoonacular.com/recipes/findByIngredients"
    params = {
        "ingredients": ingredients_query,
        "number": 5,
        "ranking": 1,
        "ignorePantry": True,
        "apiKey": SPOONACULAR_API_KEY
    }

    perfect_matches = []
    partial_matches = []
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        recipes = response.json()

        for recipe in recipes:
            title = recipe['title'].replace("'", "\\'")
            recipe_id = recipe['id']
            used = [i['name'] for i in recipe['usedIngredients']]
            missed = [i['name'] for i in recipe['missedIngredients']]
            recipe_block = (
                f'<a href="#" data-recipe-id="{recipe_id}" data-title="{title}" '
                f'onclick="handleRecipeClick({recipe_id}, \'{title}\')">🍽️ {title}</a>'
            )
            if used:
                recipe_block += f"✅ You have: {', '.join(used)}<br>"
            if missed:
                recipe_block += f"🛒 Missing: {', '.join(missed)}<br>"
            recipe_block += "<br>"
            if not missed:
                perfect_matches.append(recipe_block)
            else:
                partial_matches.append(recipe_block)

        reply = "Here are some recipe ideas based on what you have:<br><br>"
        if perfect_matches:
            reply += "🎯 Perfect matches:<br><br>" + "".join(perfect_matches)
        if partial_matches:
            reply += "🧩 Almost there:<br><br>" + "".join(partial_matches)
        return reply
    except Exception as e:
        return f"Oops! Failed to fetch recipes: {e}"

def find_best_item(user_input, grocery_data):
    user_input = user_input.lower().strip()

    # 1. Exact phrase match
    if user_input in grocery_data:
        return user_input

    # 2. Substring match (asparagus → bundle of asparagus)
    for item in grocery_data.keys():
        if user_input in item or item in user_input:
            return item

    # 3. Fuzzy match for typos (asparagas, dijon, etc.)
    for item in grocery_data.keys():
        item_words = item.split()
        matches = get_close_matches(
            user_input,
            item_words,
            n=1,
            cutoff=0.7
    )
        if matches:
            return item

    # 4. Word-level fallback
    for word in user_input.split():
        matches = get_close_matches(
            word,
            grocery_data.keys(),
            n=1,
            cutoff=0.8
        )
        if matches:
            return matches[0]

    return None

def get_intent_and_item(user_input):
    doc = nlp(user_input.lower())
    user_embedding = sbert_model.encode(user_input, convert_to_tensor=True)
    found_item = find_best_item(user_input, grocery_data)
    best_intent = None
    best_intent_score = 0
    for intent, phrases in intent_phrases.items():
        for phrase in phrases:
            phrase_embedding = sbert_model.encode(phrase, convert_to_tensor=True)
            score = util.cos_sim(user_embedding, phrase_embedding).item()
            if score > best_intent_score:
                best_intent = intent
                best_intent_score = score

    if best_intent_score > 0.55:
        return best_intent, found_item
    if found_item:
        return "check_availability", found_item
    return None, None

def generate_response(intent, item):
    if intent == "suggest_recipe":
        return suggest_recipe()
    if intent == "list_available":
        items = [f"{data['quantity']} {data['unit']} of {name}" 
                 for name, data in grocery_data.items() 
                 if data.get("status") == "available" and data.get("quantity", 0) > 0]
        return "You have: " + ", ".join(items) if items else "No items left in stock."
    if intent == "list_finished":
        items = [name for name, data in grocery_data.items() 
                 if data.get("status") == "finished" or data.get("quantity", 0) == 0]
        return "You’ve run out of: " + ", ".join(items) if items else "Everything is in stock!"
    if not item:
        return "I couldn't figure out which grocery item you're asking about."
    if item not in grocery_data:
        return f"You don't have {item} in your pantry. You can <a href='/add' target='_top'>add it here</a>."

    item_info = grocery_data.get(item, {})
    if intent == "get_expiry_date":
        expiry = item_info.get("expiry", "an unknown date")
        return f"{item.capitalize()} expires on {expiry}."
    elif intent == "get_nutrition":
        nutrition = item_info.get("nutrition", "unknown nutrients")
        return f"{item.capitalize()} has {nutrition}."
    elif intent == "check_availability":
        quantity = item_info.get("quantity", 0)
        unit = item_info.get("unit", "")
        if quantity > 0:
            if unit and unit in item:
                return f"You have {quantity} {item}."
            else:
                return f"You have {quantity} {unit} of {item}."
        else:
            return f"You have run out of {item}."
    return "I'm not sure how to help with that yet."

@app.after_request
def apply_caching(response):
    response.headers["Access-Control-Allow-Origin"] = "http://localhost:8000"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response

@app.route("/get", methods=["GET"])
def get_bot_response():
    user_input = request.args.get("msg")
    intent, possible_item = get_intent_and_item(user_input)
    generic_words = {"value", "information", "info", "nutrients", "nutrition", "expiry", "date", "it", "its"}
    if possible_item and possible_item not in generic_words:
        session["last_item"] = possible_item
    item = session.get("last_item")
    if intent in ["list_available", "list_finished"]:
        return generate_response(intent, item)
    if not intent:
        return "Sorry, I didn't understand that. Try asking about expiry dates, nutrition, or availability." 
    return generate_response(intent, item)

@app.route("/recipe/<int:recipe_id>")
def get_recipe(recipe_id):
    url = f"https://api.spoonacular.com/recipes/{recipe_id}/information"
    params = {
        "apiKey": SPOONACULAR_API_KEY,
        "includeNutrition": False,
        "includeInstructions": True
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        
        # Handle Spoonacular's 402 (payment required) and 404 responses
        if response.status_code == 402:
            return {"error": "API quota exceeded. Please check your Spoonacular plan."}, 402
        elif response.status_code == 404:
            return {"error": f"Recipe {recipe_id} not found in Spoonacular database"}, 404
            
        response.raise_for_status()
        data = response.json()
        
        # If we get empty instructions
        if not data.get('instructions') and not data.get('analyzedInstructions'):
            if data.get('sourceUrl'):
                data['instructions'] = f'<a href="{data["sourceUrl"]}" target="_blank">View original recipe</a>'
            else:
                data['instructions'] = "No instructions available"
                
        return data
        
    except requests.exceptions.RequestException as e:
        return {"error": f"Spoonacular API error: {str(e)}"}, 502
    except Exception as e:
        return {"error": f"Server error: {str(e)}"}, 500

@app.route("/")
def index():
    return render_template("food.html")

@app.route("/add")
def add_item():
    return render_template("add_item.html")

@app.route("/submit", methods=["POST"])
def submit_item():
    try:
        item = request.form["item"].lower()
        expiry = request.form["expiry"]
        nutrition = request.form["nutrition"]
        quantity = float(request.form["quantity"])
        unit = request.form["unit"]
        status = "available" if request.form.get("available") == "on" else "finished"
        
        grocery_data[item] = {
            "expiry": expiry,
            "nutrition": nutrition,
            "quantity": quantity,
            "unit": unit,
            "status": status
        }
        
        save_grocery_data(grocery_data)
        return redirect(url_for("index"))
    except Exception as e:
        return f"Error saving item: {str(e)}", 500

@app.route("/chat_embed")
def chat_embed():
    return render_template("chat.html", embedded=True)

@app.route("/add_embed")
def add_embed():
    return render_template("add_item.html")

if __name__ == "__main__":
    app.run(debug=True)