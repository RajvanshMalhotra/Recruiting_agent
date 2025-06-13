"""
Utility to list and manage available Gemini models.
Uses the REST API to discover which models are available for your API key.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


def list_available_models():
    """
    List all available Gemini models that support generateContent.
    
    Returns:
        list: List of model names that support generateContent
    """
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not found in environment")
    
    url = f"{BASE_URL}/models"
    headers = {
        "x-goog-api-key": GEMINI_API_KEY
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        data = response.json()
        models = []
        
        if "models" in data:
            for model in data["models"]:
                # Check if model supports generateContent
                supported_methods = model.get("supportedGenerationMethods", [])
                if "generateContent" in supported_methods:
                    model_name = model.get("name", "").replace("models/", "")
                    models.append({
                        "name": model_name,
                        "display_name": model.get("displayName", model_name),
                        "description": model.get("description", ""),
                        "version": model.get("version", ""),
                        "input_token_limit": model.get("inputTokenLimit", 0),
                        "output_token_limit": model.get("outputTokenLimit", 0),
                    })
        
        return models
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to list models: {e}")


def get_recommended_models():
    """
    Get a list of recommended model names based on common availability.
    
    Returns:
        list: List of recommended model names in order of preference
    """
    # Common model names that are typically available
    # These are ordered by preference (fastest/cheapest first)
    recommended = [
        "gemini-2.5-flash",        # Latest stable flash model (fast, cost-effective)
        "gemini-2.0-flash",         # Stable flash model
        "gemini-2.0-flash-exp",     # Experimental flash model
        "gemini-2.5-pro",           # Latest stable pro model (more capable)
        "gemini-1.5-flash",         # Older flash model (fallback)
        "gemini-1.5-flash-8b",      # Smaller flash model
        "gemini-1.5-pro",           # Older pro model (fallback)
        "gemini-1.5-pro-latest",    # Latest 1.5 pro
        "gemini-pro",               # Legacy model
        "gemini-pro-vision",        # Legacy vision model
    ]
    
    return recommended


def find_working_model():
    """
    Try to find a working model by testing recommended models.
    
    Returns:
        str: First working model name, or None if none work
    """
    available_models = list_available_models()
    available_names = [m["name"] for m in available_models]
    
    # Try recommended models in order
    for model_name in get_recommended_models():
        if model_name in available_names:
            return model_name
    
    # If none of the recommended ones work, return the first available
    if available_names:
        return available_names[0]
    
    return None


def print_available_models():
    """
    Print a formatted list of available models to stdout.
    Useful for debugging and configuration.
    """
    try:
        models = list_available_models()
        
        if not models:
            print("No models found that support generateContent.")
            return
        
        print("\n=== Available Gemini Models ===")
        print(f"Found {len(models)} model(s) that support generateContent:\n")
        
        for i, model in enumerate(models, 1):
            print(f"{i}. {model['name']}")
            if model.get('display_name') and model['display_name'] != model['name']:
                print(f"   Display Name: {model['display_name']}")
            if model.get('description'):
                print(f"   Description: {model['description']}")
            if model.get('version'):
                print(f"   Version: {model['version']}")
            if model.get('input_token_limit'):
                print(f"   Input Tokens: {model['input_token_limit']:,}")
            if model.get('output_token_limit'):
                print(f"   Output Tokens: {model['output_token_limit']:,}")
            print()
        
        # Show recommended model
        working_model = find_working_model()
        if working_model:
            print(f"Recommended model: {working_model}")
            print(f"\nTo use this model, set in your .env file:")
            print(f"GEMINI_MODEL_NAME={working_model}")
        else:
            print("Warning: Could not find a recommended model.")
            print("Please check your API key permissions.")
        
    except Exception as e:
        print(f"Error listing models: {e}")
        print("\nTrying fallback recommended models:")
        for model in get_recommended_models():
            print(f"  - {model}")


if __name__ == "__main__":
    # When run as a script, print available models
    print_available_models()

