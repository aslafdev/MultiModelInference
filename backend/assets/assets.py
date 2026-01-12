import os
import secrets
import zipfile
import shutil
from typing import List
from uuid import uuid4
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, HTTPException
from contextlib import asynccontextmanager
from pymongo import MongoClient
from pymongo.server_api import ServerApi
from shared.config import ASSETS_DIR
from datetime import datetime, timezone


# =========================
# MongoDB
# =========================

uri = os.getenv("MONGO_URI", "mongodb+srv://admin:admin@db.xhkot03.mongodb.net/?appName=DB")


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_client = MongoClient(uri, server_api=ServerApi("1"))
    db = mongo_client["analyzer_system"]
    app.state.collection = db["assets"]
    yield
    mongo_client.close()


app = FastAPI(lifespan=lifespan)


from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# =========================
# Background task
# =========================

def process_zip_task(asset_id: str, zip_path: str):
    collection = app.state.collection
    target_dir = os.path.join(ASSETS_DIR, asset_id)

    try:
        os.makedirs(target_dir, exist_ok=True)

        extracted_files: List[str] = []

        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            for member in zip_ref.infolist():
                if member.is_dir():
                    continue

                # --- Zip Slip protection ---
                dest_path = os.path.abspath(
                    os.path.join(target_dir, member.filename)
                )
                if not dest_path.startswith(os.path.abspath(target_dir)):
                    raise RuntimeError("Invalid ZIP entry (path traversal)")

                zip_ref.extract(member, target_dir)
                extracted_files.append(member.filename)

        collection.update_one(
            {"asset_id": asset_id},
            {
                "$set": {
                    "status": "ready",
                    "files_count": len(extracted_files),
                    "files": extracted_files,
                }
            }
        )

    except Exception as e:
        collection.update_one(
            {"asset_id": asset_id},
            {
                "$set": {
                    "status": "error",
                    "error_message": str(e),
                }
            }
        )

    finally:
        if os.path.exists(zip_path):
            os.remove(zip_path)
        
        print("done processing zip for asset:", asset_id)


# =========================
# API endpoint
# =========================

@app.post("/assets/upload")
def upload_asset(
    background_tasks: BackgroundTasks,
    asset_name: str = Form(...),
    files: List[UploadFile] = File(...)
):
    collection = app.state.collection

    asset_id = secrets.token_hex(3)
    asset_dir = os.path.join(ASSETS_DIR, asset_id)
    os.makedirs(asset_dir, exist_ok=True)

    is_zip = len(files) == 1 and files[0].filename.lower().endswith(".zip")

    saved_zip_path: str | None = None
    saved_files: List[str] = []

    

    try:
        for file in files:
            file_path = os.path.join(asset_dir, file.filename)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            saved_files.append(file.filename)

        asset_document = {
            "asset_id": asset_id,
            "display_name": asset_name,
            "status": "processing" if is_zip else "ready",
            "files_count": len(files),
            "created_at": datetime.now(timezone.utc),
        }

        if not is_zip:
            asset_document["files"] = saved_files

        collection.insert_one(asset_document)

        if is_zip:
            saved_zip_path = os.path.join(asset_dir, files[0].filename)
            background_tasks.add_task(
                process_zip_task,
                asset_id,
                saved_zip_path,
            )

        return {
            "status": "accepted",
            "asset_id": asset_id,
        }

    except Exception as e:
        if os.path.exists(asset_dir):
            shutil.rmtree(asset_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        for file in files:
            try:
                file.file.close()
            except Exception:
                pass
