from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
from rag_service import fetch_and_index_wikipedia, query_rag_system

app = FastAPI(title="Wikipedia RAG Chatbot")

# Define Pydantic models for request bodies
class IndexRequest(BaseModel):
    topic: str

class ChatRequest(BaseModel):
    message: str

# API Endpoints
@app.post("/api/index")
async def index_topic(request: IndexRequest):
    result = fetch_and_index_wikipedia(request.topic)
    if "Error" in result:
        raise HTTPException(status_code=400, detail=result)
    return {"status": "success", "message": result}

@app.post("/api/chat")
async def chat(request: ChatRequest):
    try:
        response = query_rag_system(request.message)
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Mount static files for the frontend
static_dir = os.path.join(os.path.dirname(__file__), "public")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def serve_frontend():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Frontend not found. Please create public/index.html"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
