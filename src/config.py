import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if not GEMINI_API_KEY:
    raise ValueError('GEMINI_API_KEY environment variable is missing.')

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
KB_DIR = BASE_DIR / 'knowledge-base'

def load_json(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_tickets():
    return load_json(DATA_DIR / 'tickets.json')

def get_accounts():
    return load_json(DATA_DIR / 'accounts.json')
