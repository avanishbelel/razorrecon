import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print("Key loaded:", "YES" if api_key else "NO — check your .env file")

genai.configure(api_key=api_key)
model = genai.GenerativeModel("gemini-3.6-flash")

response = model.generate_content("Say 'RazorRecon test successful' and nothing else.")
print(response.text)