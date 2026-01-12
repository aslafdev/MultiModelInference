from pymongo import AsyncMongoClient
from pymongo.server_api import ServerApi
import os

uri = os.getenv("MONGO_URI", "mongodb+srv://admin:admin@db.xhkot03.mongodb.net/?appName=DB")

async_mongo_client = AsyncMongoClient(uri, server_api=ServerApi('1'))

db = async_mongo_client['analyzer_system']

from pymongo import ASCENDING, DESCENDING

async def ensure_job_result_indexes(collection):

    print("Ensuring indexes for job_results collection...")
   
    await collection.create_index(
        [("job_id", ASCENDING)],
        unique=True,
        name="job_id_unique"
    )

    # 2. Batch wyników + sortowanie po dacie (NAJWAŻNIEJSZY)
    await collection.create_index(
        [("model_id", ASCENDING), ("finished_at", DESCENDING)],
        name="model_finished_at_desc"
    )

    await collection.create_index(
        [("finished_at", DESCENDING)],
        name="finished_at_desc"
    )




