import requests
import json
from app.core.config import settings
from app.ocr.engines.base import BaseLLMEngine
from app.core.logger import logger
from typing import Dict, Any

class OllamaLLMEngine(BaseLLMEngine):
    """Wrapper for the local Ollama Llama 3.1 model."""
    
    def __init__(self, model_name: str = None):
        self.url = settings.OLLAMA_URL
        # Fallback to config if not overridden, default to llama3.1
        self.model = model_name or settings.OLLAMA_MODEL
        if self.model == "llama3.2-vision":
            # If config is still llama3.2-vision, force llama3.1 for text-based mapping
            self.model = "llama3.1"
        logger.info(f"OllamaLLMEngine initialized with model: {self.model} at URL: {self.url}")

    def map_to_schema(self, structured_context: str, prompt_template: str) -> Dict[str, Any]:
        """
        Sends the layout text context to Ollama Llama 3.1 and retrieves structured JSON.
        """
        # Format prompt
        prompt = prompt_template.format(structured_context=structured_context)
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.0,    # Fully deterministic
                "num_ctx": 16384,      # Large context for processing tables + OCR lines
                "num_predict": 2048    # Keep it compact to save generation time
            }
        }
        
        logger.info(f"Submitting request to Ollama ({self.model})...")
        
        try:
            # 15 minutes timeout (900 seconds) is required for CPU-only local runs
            response = requests.post(self.url, json=payload, timeout=900)
            response.raise_for_status()
            
            result_text = response.json().get("response", "{}").strip()
            logger.info("Ollama response received successfully.")
            
            # Robust JSON extraction by finding the outermost curly braces
            first_brace = result_text.find("{")
            last_brace = result_text.rfind("}")
            if first_brace != -1 and last_brace != -1:
                clean_text = result_text[first_brace:last_brace+1]
            else:
                clean_text = result_text
                
            data = json.loads(clean_text.strip())
            return data
            
        except json.JSONDecodeError as jde:
            logger.error(f"Ollama returned invalid JSON: {jde}")
            logger.error(f"Raw Ollama output: {result_text}")
            raise Exception(f"Failed to parse LLM response as JSON: {str(jde)}")
        except Exception as e:
            logger.error(f"Failed calling Ollama LLM endpoint: {str(e)}")
            raise e
