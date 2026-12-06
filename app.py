import os
import json
from flask import Flask, request, jsonify, send_from_directory
from google import genai

app = Flask(__name__, static_folder='.')

# Инициализация клиента Gemini (ключ берется из переменных окружения Render)
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/app.html')
def serve_app():
    return send_from_directory('.', 'app.html')

@app.route('/api/moderate-post', methods=['POST'])
def moderate_post():
    data = request.json
    title = data.get('title', '')
    text = data.get('text', '')
    mode = data.get('mode', 'news') # 'news' или 'spolu'

    prompt = f"""
    Ты AI-модератор и переводчик городского приложения KrokApp (Кошице, Словакия).
    Проанализируй текст пользователя (режим: {mode}).
    Заголовок: {title}
    Текст: {text}

    1. Проверь на токсичность, мат, оскорбления, спам или мошенничество (просьбы предоплаты, скам-схемы).
    2. Если есть нарушение — верни status: "blocked" и причину.
    3. Если всё чисто — верни status: "approved" и переведи заголовок и текст на три языка: словацкий (sk), украинский (ua) и английский (en).

    Ответь СТРОГО в формате JSON без markdown-обертки:
    {{
      "status": "approved" или "blocked",
      "reason": "причина если blocked",
      "title_sk": "...", "title_ua": "...", "title_en": "...",
      "text_sk": "...", "text_ua": "...", "text_en": "..."
    }}
    """
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        raw = response.text.strip().removeprefix('```json').removesuffix('```').strip()
        return jsonify(json.loads(raw))
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/ai-guide', methods=['POST'])
def ai_guide():
    data = request.json
    topic = data.get('topic', '')
    extra = data.get('extra', '')
    user_info = data.get('user', {})
    lang = data.get('lang', 'sk')

    prompt = f"""
    Ты — Krok AI, умный юридический и бытовой ассистент в Словакии (город {user_info.get('city', 'Košice')}).
    Данные пользователя: {user_info.get('name', '')} {user_info.get('surname', '')}, дата рождения: {user_info.get('dob', '')}.
    Выбранная тема/документ: {topic}
    Запрос или детали пользователя: {extra}
    Язык интерфейса пользователя: {lang}

    Задача:
    1. Если пользователь просит документ/заявление (полиция, živnosť, подтверждение жилья и т.д.) — составь готовый официальный шаблон на СЛОВАЦКОМ языке с подставленными данными пользователя, а сверху добавь краткую инструкцию на языке пользователя ({lang}).
    2. Если пользователь задал вопрос по ситуации — дай четкий, практический пошаговый ответ по законам и реалиям Словакии на языке ({lang}).
    """
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return jsonify({"result": response.text})
    except Exception as e:
        return jsonify({"result": f"Ошибка AI: {str(e)}"}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
