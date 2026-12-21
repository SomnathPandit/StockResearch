import os
from dotenv import load_dotenv
import uvicorn

load_dotenv(override=True)

if __name__ == "__main__":
    port = int(os.environ.get("API_PORT", "8000"))
    uvicorn.run("api.app:app", host="127.0.0.1", port=port)
