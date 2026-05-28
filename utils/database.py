# pyrefly: ignore [missing-import]
from pymongo import MongoClient
from config import Config

def get_db():
    client = MongoClient("mongodb+srv://admin:admin31@cluster0.nqrzpos.mongodb.net/?appName=Cluster0")
    return client["multi_vendor_db"]

db = get_db()

# Collections
users = db['users']
sellers = db['sellers']
products = db['products']
orders = db['orders']
payments = db['payments']
chatbot_logs = db['chatbot_logs']
