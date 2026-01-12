import uvicorn
import os
from assets.assets import app

uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", 8001)))