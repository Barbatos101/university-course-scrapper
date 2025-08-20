import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    
    # Ollama Configuration - Updated for Phi
    OLLAMA_BASE_URL = os.environ.get('OLLAMA_BASE_URL') or 'http://localhost:11434'
    OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL') or 'phi3:mini'  # Changed to phi3:mini
    
    # Scraping settings
    REQUEST_TIMEOUT = int(os.environ.get('REQUEST_TIMEOUT', 30))
    MAX_RETRIES = int(os.environ.get('MAX_RETRIES', 3))
    DELAY_BETWEEN_REQUESTS = float(os.environ.get('DELAY_BETWEEN_REQUESTS', 1.0))
    
    # Content limits (adjusted for Phi's context window)
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 8000))  # Reduced for Phi
    MAX_PAGES_TO_SCRAPE = int(os.environ.get('MAX_PAGES_TO_SCRAPE', 5))
    
    # User agent for web scraping
    USER_AGENT = os.environ.get('USER_AGENT') or 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    
    # Development settings
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
