import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
BOT_TOKEN = os.getenv('BOT_TOKEN', '8763461638:AAGKM3pHWNeExZWpd7NMoHAhbQhuTwUaxgk')

# Paths
TEMPLATE_PATH = 'templates/id_template.png'
OUTPUT_PATH = 'output/'

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_PATH, exist_ok=True)