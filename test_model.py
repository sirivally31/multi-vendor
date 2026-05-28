from google import genai
from config import Config

client = genai.Client(api_key=Config.GEMINI_API_KEY)
try:
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents='Tell me a joke.'
    )
    print(response.text)
except Exception as e:
    print(f"Error: {e}")
