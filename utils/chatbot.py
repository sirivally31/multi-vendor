from google import genai
from config import Config
import logging

# Configure basic logging for error tracking
logging.basicConfig(level=logging.INFO)

# Create Gemini client using the modern SDK
try:
    client = genai.Client(api_key=Config.GEMINI_API_KEY)
except Exception as e:
    logging.error(f"Failed to initialize Gemini client: {e}")
    client = None

from utils.database import products, orders
from bson.objectid import ObjectId

def get_chatbot_response(user_message, role=None, user_id=None):
    try:
        if not client:
            raise Exception("Gemini client is not initialized.")

        # Fetch active products for general inventory context
        inventory = list(products.find({}, {'title': 1, 'price': 1, 'description': 1, '_id': 0}).limit(20))
        inventory_context = "\n".join([f"- {p.get('title')}: ${p.get('price', 'N/A')} - {p.get('description', '')}" for p in inventory])

        # Initialize role-specific context
        role_context = "You are speaking to an anonymous user."
        
        if role == 'buyer' and user_id:
            try:
                user_orders = list(orders.find({'user_id': ObjectId(user_id)}).sort('created_at', -1).limit(5))
                if user_orders:
                    order_info = []
                    for o in user_orders:
                        items_str = ", ".join([f"{i['qty']}x {i['title']} ({i['status']})" for i in o.get('items', [])])
                        order_info.append(f"Order on {o.get('created_at', '').strftime('%Y-%m-%d') if o.get('created_at') else 'N/A'}: {items_str} - Total: ${o.get('total_amount')}")
                    role_context = "You are speaking to a REGISTERED BUYER (Customer). Here are their 5 most recent orders:\n" + "\n".join(order_info)
                else:
                    role_context = "You are speaking to a REGISTERED BUYER (Customer). They currently have no order history."
            except Exception as e:
                logging.error(f"Error fetching buyer context: {e}")
                
        elif role == 'seller' and user_id:
            try:
                seller_products = list(products.find({'seller_id': ObjectId(user_id)}, {'title': 1, 'price': 1, '_id': 0}))
                
                # Fetch pending orders for this seller
                pending_orders_count = 0
                all_orders = list(orders.find({'items.seller_id': ObjectId(user_id)}))
                for order in all_orders:
                    for item in order.get('items', []):
                        if item.get('seller_id') == ObjectId(user_id) and item.get('status') in ['Processing', 'Shipped', 'Out for Delivery']:
                            pending_orders_count += 1
                            
                role_context = f"You are speaking to a REGISTERED SELLER (Business Partner). They currently have {len(seller_products)} products listed. They have {pending_orders_count} pending order items that need processing/delivery."
            except Exception as e:
                logging.error(f"Error fetching seller context: {e}")

        prompt = f"""
        You are an advanced AI assistant for the B2World Multi-Vendor E-Commerce Platform.
        
        {role_context}
        
        CURRENT PLATFORM INVENTORY HIGHLIGHTS:
        {inventory_context if inventory else "No products currently available."}
        
        Responsibilities:
        - For Buyers: Answer questions about their specific orders based on the data provided above. Recommend products SPECIFICALLY from the inventory.
        - For Sellers: Help with their business queries, update them on their pending orders count, and provide seller support.
        - General: Keep your answers concise, professional, and directly address the user's query. Do not invent fake products or fake orders.
        
        User Message:
        {user_message}
        """

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        return response.text

    except Exception as e:
        logging.error(f"Chatbot AI Error: {str(e)}")
        # Fallback response if the API call fails
        return fallback_response(user_message)


def fallback_response(message):
    msg = message.lower()
    if "laptop" in msg:
        return "Recommended laptops: Dell, HP Pavilion, Lenovo Legion."
    elif "mobile" in msg or "phone" in msg:
        return "Top mobiles include iPhone, Samsung Galaxy, and OnePlus."
    elif "refund" in msg:
        return "Refunds are processed within 5-7 business days."
    elif "payment" in msg:
        return "We support UPI, cards, wallets, and net banking."
    elif "delivery" in msg:
        return "Delivery usually takes 3-5 days."
    elif "order" in msg:
        return "Track orders from the My Orders section."
    elif "seller" in msg or "listing" in msg:
        return "As a seller, you can manage your listings and track your payouts from your seller dashboard."
    else:
        return "Welcome to our AI shopping assistant. How can I help you today?"