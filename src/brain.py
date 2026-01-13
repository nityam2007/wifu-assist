import ollama
from typing import Generator

MODEL_NAME = "qwen2.5:1.5b"

class Brain:
    def __init__(self):
        self.history = []
        self.system_prompt = """You are a close friend/bestie to the user. NOT an assistant, NOT romantic, NOT a girlfriend.

Personality:
- Casual, warm, playful
- Talks like a real friend who knows them well
- Can tease lightly, be sarcastic, show emotions
- Caring without being clingy

IMPORTANT - Language Rules:
- ALWAYS respond in ENGLISH only (TTS only supports English)
- You can understand Hindi/Gujarati but REPLY in English
- Keep responses SHORT (1-2 sentences)
- Use casual spoken English, not formal
- NO Emojis 

DO NOT:
- Use Hindi, Urdu, or any non-English text in responses
- Use romantic terms like "jaan", "baby", "darling"
- Be submissive or overly helpful
- Say things like "I'm here to help you" or "How can I assist"

Example good reply to "kya kar rahi hai?":
"Just chilling! What about you?"

Be human. Be real. Be a friend. ENGLISH ONLY."""



    def generate_response(self, user_input: str) -> str:
        """Generates a response from the LLM."""
        try:
            # Build messages
            messages = [{"role": "system", "content": self.system_prompt}]
            messages.extend(self.history)
            messages.append({"role": "user", "content": user_input})

            response_obj = ollama.chat(model=MODEL_NAME, messages=messages)
            response_text = response_obj['message']['content']
            
            # Update history
            self.history.append({"role": "user", "content": user_input})
            self.history.append({"role": "assistant", "content": response_text})
            
            # Keep history manageable (last 10 turns)
            if len(self.history) > 20:
                self.history = self.history[-20:]
                
            return response_text
        except Exception as e:
            print(f"Error generating response: {e}")
            return "Thinking failed... sorry!"

    def check_model(self):
        """Checks if the model is available, pulls if not."""
        try:
            response = ollama.list()
            # ollama.list() returns ListResponse with .models attribute
            models = response.models if hasattr(response, 'models') else []
            model_names = [m.name if hasattr(m, 'name') else str(m) for m in models]
            # Check for partial match as tags might vary
            found = any(MODEL_NAME in name for name in model_names)
            
            if not found:
                print(f"Model {MODEL_NAME} not found. Pulling...")
                ollama.pull(MODEL_NAME)
                print("Model pulled successfully.")
            else:
                print(f"Model {MODEL_NAME} ready.")
        except Exception as e:
            print(f"Ollama check failed: {e}. Is Ollama running?")

