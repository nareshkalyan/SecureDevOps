
import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# PostgreSQL database connection URL
DATABASE_URL = os.getenv("DATABASE_URL")
