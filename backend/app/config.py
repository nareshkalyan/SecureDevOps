import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# PostgreSQL database connection URL
DATABASE_URL = os.getenv("DATABASE_URL")

# JWT authentication settings
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "text/plain",
    "text/csv"
}