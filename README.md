# 🥗 Smart Food & Grocery Assistant (FoodieBot)

A smart food and grocery assistant chatbot that helps users:
- Track grocery inventory
- Check availability, nutrition, and expiry
- Get recipe suggestions based on available ingredients
- Reduce food waste using intelligent recommendations

---

## 🚀 Features

- 🧠 NLP-powered intent recognition (spaCy + Sentence Transformers)
- 🛒 Smart grocery tracking with quantity & units
- 🍽️ Recipe suggestions using Spoonacular API
- 🤖 Chatbot UI embedded inside a web application
- 🔁 Handles typos, partial names, and multi-word items
- 🌍 Designed for zero-waste food management

---

## 🛠️ Tech Stack

### Backend
- Python
- Flask
- spaCy
- Sentence Transformers
- HuggingFace Transformers
- difflib (fuzzy matching)

### Frontend
- HTML
- CSS
- JavaScript (jQuery)
- iframe-based chatbot embedding

### APIs
- Spoonacular Recipe API

---

## 📂 Project Structure

```
FoodieBot/
├── foodie.py
├── requirements.txt
├── grocery_data.json
├── templates/
│   ├── food.html
│   ├── chat.html
│   └── add_item.html
├── static/
│   └── style.css
```

---

## ⚙️ Setup Instructions (Local)

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/foodiebot.git
cd foodiebot
```

### 2. Create and activate virtual environment
```bash
python -m venv my_env
my_env\Scripts\activate
```

### 3. Install dependencies
```bash
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

### 4. Install spaCy model
```bash
python -m spacy download en_core_web_sm
```

If the downloader fails:
```bash
pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
```

Verify installation:
```bash
python -c "import spacy; spacy.load('en_core_web_sm'); print('spaCy model loaded successfully')"
```

### 5. Run the application
```bash
python foodie.py
```

### 6. Open in browser
```
http://localhost:5000
```

---

## 🧪 Example Queries

```
Do I have eggs?
asparagas
dijon mustard
Suggest a recipe
What items are left?
```
---

🚧 Deployment Note:
This project is currently configured for local execution. Cloud deployment can be added later using Gunicorn and a hosting provider such as Render.

---

## 👨‍💻 Authors

Udhaya Selvan and Rithika Venkatesh
