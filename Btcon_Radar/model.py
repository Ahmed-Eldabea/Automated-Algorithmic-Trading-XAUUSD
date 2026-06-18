
import os
import sys
from google import genai

# =========================================================================
# 🔐 SECURE API ENVIRONMENT CONFIGURATION
# =========================================================================
# Fetching the API Key securely from system environment variables to prevent leakage
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_HIDDEN_API_KEY_SECRET")

try:
    # Initialize the modern standard GenAI Client Gateway
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    print("=" * 80)
    print(f"{'AVAILABLE GEMINI MODELS':<40} | {'SUPPORTED METHODS'}")
    print("=" * 80)
    
    # Iterate through the available model registry
    for model in client.models.list():
        # Clean structural alignment for console output diagnostics
        print(f"{model.name:<40} | {model.supported_methods}")
        
    print("=" * 80)

except Exception as e:
    # Standard engineering error routing to console
    print(f"❌ CRITICAL ERROR: Failed to fetch model registry. Details: {e}")