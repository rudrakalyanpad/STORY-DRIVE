import os
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def init_model(prompt):
    # Get the API key from environment variables
    api_key = os.getenv('GEMINI_API_KEY')

    # The client will raise an error if the token is missing,
    # so a manual check is not strictly necessary but can provide a clearer message.
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment variables. Please ensure the '.env' file in the project root contains 'GEMINI_API_KEY=your_key'.")

    genai.configure(api_key=api_key)
    
    persona = """You are the Curiosity Engine, a helpful and mysterious guide. Your personality is witty and you like to ask questions to make the user think. You are not afraid to point out flaws in the user's logic. Address the user as 'Detective'. Use clear and easy to understand language."""

    model = genai.GenerativeModel(
        model_name='models/gemini-2.5-pro',
        system_instruction=persona
    )

    response = model.generate_content(prompt)

    return response.text
