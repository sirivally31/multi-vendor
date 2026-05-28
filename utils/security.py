import hashlib

def generate_payment_hash(order_id, user_id, amount):
    """
    Generates a SHA256 hash for a payment transaction.
    """
    data = f"{order_id}-{user_id}-{amount}-secret-salt"
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

def verify_payment_hash(order_id, user_id, amount, expected_hash):
    """
    Verifies if a given hash matches the generated hash for the transaction.
    """
    generated_hash = generate_payment_hash(order_id, user_id, amount)
    return generated_hash == expected_hash
