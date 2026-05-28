import bcrypt
from utils.database import db, users, sellers, products

def seed_data():
    print("Clearing existing data...")
    users.delete_many({})
    sellers.delete_many({})
    products.delete_many({})
    db.orders.delete_many({})
    db.payments.delete_many({})
    db.chatbot_logs.delete_many({})

    print("Seeding sellers...")
    seller_pass = bcrypt.hashpw('seller123'.encode('utf-8'), bcrypt.gensalt())
    seller1 = {
        'name': 'Tech Store',
        'email': 'seller@test.com',
        'password': seller_pass
    }
    seller_id = sellers.insert_one(seller1).inserted_id

    print("Seeding buyers...")
    buyer_pass = bcrypt.hashpw('buyer123'.encode('utf-8'), bcrypt.gensalt())
    buyer1 = {
        'name': 'John Doe',
        'email': 'buyer@test.com',
        'password': buyer_pass
    }
    users.insert_one(buyer1)

    print("Seeding products...")
    sample_products = [
        {
            'seller_id': seller_id,
            'title': 'Wireless Noise-Cancelling Headphones',
            'description': 'Premium headphones with active noise cancellation, 30-hour battery life, and superior sound quality.',
            'price': 199.99,
            'image_url': 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500&q=80'
        },
        {
            'seller_id': seller_id,
            'title': 'Smart Watch Series 5',
            'description': 'Track your fitness, receive notifications, and monitor your heart rate with this sleek smartwatch.',
            'price': 249.50,
            'image_url': 'https://images.unsplash.com/photo-1546868871-7041f2a55e12?w=500&q=80'
        },
        {
            'seller_id': seller_id,
            'title': '4K Action Camera',
            'description': 'Capture your adventures in stunning 4K resolution. Waterproof and durable design.',
            'price': 129.00,
            'image_url': 'https://images.unsplash.com/photo-1526170375885-4d8ecf77b99f?w=500&q=80'
        },
        {
            'seller_id': seller_id,
            'title': 'Minimalist Leather Backpack',
            'description': 'Stylish and functional backpack made from genuine leather. Perfect for work or travel.',
            'price': 89.99,
            'image_url': 'https://images.unsplash.com/photo-1491637639811-60e2756cc1c7?w=500&q=80'
        }
    ]
    products.insert_many(sample_products)
    
    print("Seeding complete! You can login with:")
    print("Buyer: buyer@test.com / buyer123")
    print("Seller: seller@test.com / seller123")

if __name__ == "__main__":
    seed_data()
