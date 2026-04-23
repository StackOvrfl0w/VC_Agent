import google.generativeai as genai
from config import GEMINI_API_KEY, SYSTEM_PROMPT

genai.configure(api_key=GEMINI_API_KEY)

def get_llm_response(conversation_history: list) -> str:
    """
    conversation_history: list of {"role": "user"/"assistant", "content": "..."}
    """
    # Format conversation for Gemini
    messages = []
    for msg in conversation_history:
        messages.append({
            "role": "user" if msg["role"] == "user" else "model",
            "content": msg["content"]
        })
    
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        system_instruction=SYSTEM_PROMPT
    )
    
    response = model.generate_content(
        messages,
        generation_config={
            "max_output_tokens": 150,
            "temperature": 0.7,
        }
    )
    
    return response.text.strip()