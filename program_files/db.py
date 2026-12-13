from pymongo import MongoClient
from pymongo.errors import PyMongoError
import os

uri = os.getenv("CONNECTION_STRING")

if not uri:
    raise ValueError("Connection string saknas.")

client = MongoClient(uri)

try:
    client.admin.command("ping")

except PyMongoError as e:
    raise Exception("Följande fel inträffade: ", e)

db = client.get_database("wel")
