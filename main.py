import uvicorn
from core.call_handler import app

if __name__ == "__main__":
    uvicorn.run("core.call_handler:app", host="0.0.0.0", port=8080, reload=True)