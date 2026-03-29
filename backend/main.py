
import uvicorn
import os
import sys
from dotenv import load_dotenv
from app.core.config import HOST, PORT

# Load environment variables from .env file
load_dotenv()

# Add the current directory to python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    # Point to the real application in app/main.py
    # This allows 'python3 main.py' to launch the correct backend
    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=True)
