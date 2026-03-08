"""Run the demo API (episode runner) on port 8001. Start from project root."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("demo.api.main:app", host="0.0.0.0", port=8001, reload=True)
