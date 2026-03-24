import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
BOT_TOKEN = os.getenv('BOT_TOKEN', 'your telegram bot')

# Paths
TEMPLATE_PATH = 'templates/id_template.png'
OUTPUT_PATH = 'output/'

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_PATH, exist_ok=True)
