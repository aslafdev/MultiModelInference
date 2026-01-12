# mongo.py
import os
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from shared.schemas.results import JobResult # Import schematu

uri = os.getenv("MONGO_URI", "mongodb+srv://admin:admin@db.xhkot03.mongodb.net/?appName=DB")
mongo_client = MongoClient(uri, server_api=ServerApi('1'))

db = mongo_client["analyzer_system"]
results_collection = db["job_results"]

def ping_mongo():
    mongo_client.admin.command('ping')

def save_job_result(result: JobResult):
    """
    Zapisuje lub aktualizuje wynik zadania w MongoDB.
    Używamy upsert=True, aby uniknąć duplikatów dla tego samego job_id.
    """
    # model_dump() zamienia Pydantic na czysty dict
    document = result.model_dump()
    
    results_collection.update_one(
        {"job_id": result.job_id},
        {"$set": document},
        upsert=True
    )