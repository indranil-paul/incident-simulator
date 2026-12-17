import uvicorn

APP = "app.main:app"
HOST = "0.0.0.0"
PORT = 8001
LOG_LEVEL = "info"
WORKERS = 1


if __name__ == "__main__":
    uvicorn.run(app=APP, host=HOST, port=PORT, reload=True, workers=WORKERS, log_level=LOG_LEVEL)
