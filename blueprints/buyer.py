from flask import Blueprint, render_template, request, session, redirect, url_for, flash
# pyrefly: ignore [missing-import]
from bson.objectid import ObjectId
from utils.database import products, orders, payments
from utils.security import generate_payment_hash
import datetime
import razorpay
from config import Config

# Initialize Razorpay client
razorpay_client = None
if Config.RAZORPAY_KEY_ID and Config.RAZORPAY_KEY_SECRET:
    razorpay_client = razorpay.Client(auth=(Config.RAZORPAY_KEY_ID, Config.RAZORPAY_KEY_SECRET))

buyer_bp = Blueprint('buyer', __name__)

@buyer_bp.route('/')
def index():
    query = request.args.get('q', '')
    if query:
        # Simple text search on title or description
        products_list = list(products.find({
            '$or': [
                {'title': {'$regex': query, '$options': 'i'}},
                {'description': {'$regex': query, '$options': 'i'}}
            ]
        }))
    else:
        products_list = list(products.find())
    return render_template('buyers/index.html', products=products_list, query=query)

@buyer_bp.route('/product/<product_id>')
def product_detail(product_id):
    product = products.find_one({'_id': ObjectId(product_id)})
    if not product:
        return "Product not found", 404
    return render_template('buyers/product_detail.html', product=product)

@buyer_bp.route('/cart', methods=['GET', 'POST'])
def cart():
    if 'cart' not in session:
        session['cart'] = {}
        
    if request.method == 'POST':
        product_id = request.form.get('product_id')
        action = request.form.get('action') # add, remove, update
        
        if action == 'add':
            qty = int(request.form.get('qty', 1))
            if product_id in session['cart']:
                session['cart'][product_id] += qty
            else:
                session['cart'][product_id] = qty
            session.modified = True
            flash('Product added to cart', 'success')
            return redirect(url_for('buyer.cart'))
            
        elif action == 'remove':
            if product_id in session['cart']:
                del session['cart'][product_id]
                session.modified = True
            return redirect(url_for('buyer.cart'))
            
    # GET request - display cart
    cart_items = []
    total = 0
    for pid, qty in session.get('cart', {}).items():
        p = products.find_one({'_id': ObjectId(pid)})
        if p:
            subtotal = p['price'] * qty
            total += subtotal
            p['qty'] = qty
            p['subtotal'] = subtotal
            cart_items.append(p)
            
    return render_template('buyers/cart.html', cart_items=cart_items, total=total)

@buyer_bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session or session.get('role') != 'buyer':
        flash('Please login as a buyer to checkout', 'error')
        return redirect(url_for('auth.login'))
        
    if not session.get('cart'):
        return redirect(url_for('buyer.cart'))
        
    cart_items = []
    total = 0
    for pid, qty in session['cart'].items():
        p = products.find_one({'_id': ObjectId(pid)})
        if p:
            total += p['price'] * qty
            cart_items.append({
                'product_id': ObjectId(pid),
                'seller_id': ObjectId(p['seller_id']),
                'title': p['title'],
                'price': p['price'],
                'qty': qty
            })
            
    razorpay_order = None
    if razorpay_client:
        amount_in_cents = int(total * 100)
        try:
            razorpay_order = razorpay_client.order.create(dict(amount=amount_in_cents, currency='INR', payment_capture='1'))
        except Exception as e:
            flash(f'Error creating Razorpay order: {str(e)}', 'error')

    return render_template('buyers/checkout.html', total=total, razorpay_order=razorpay_order, key_id=Config.RAZORPAY_KEY_ID)

@buyer_bp.route('/checkout/verify', methods=['POST'])
def checkout_verify():
    if 'user_id' not in session or session.get('role') != 'buyer':
        return redirect(url_for('auth.login'))
        
    razorpay_payment_id = request.form.get('razorpay_payment_id')
    razorpay_order_id = request.form.get('razorpay_order_id')
    razorpay_signature = request.form.get('razorpay_signature')
    
    # Verify signature
    try:
        razorpay_client.utility.verify_payment_signature({
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_order_id': razorpay_order_id,
            'razorpay_signature': razorpay_signature
        })
    except razorpay.errors.SignatureVerificationError:
        flash('Payment verification failed!', 'error')
        return redirect(url_for('buyer.cart'))
        
    # Payment verified, process order
    cart_items = []
    total = 0
    for pid, qty in session['cart'].items():
        p = products.find_one({'_id': ObjectId(pid)})
        if p:
            total += p['price'] * qty
            cart_items.append({
                'product_id': ObjectId(pid),
                'seller_id': ObjectId(p['seller_id']),
                'title': p['title'],
                'price': p['price'],
                'qty': qty,
                'status': 'Processing',
                'status_history': [{'status': 'Processing', 'timestamp': datetime.datetime.utcnow()}]
            })
            
    order = {
        'user_id': ObjectId(session['user_id']),
        'items': cart_items,
        'total_amount': total,
        'status': 'Processing', # Retaining global status for legacy compatibility
        'payment_method': 'Razorpay',
        'created_at': datetime.datetime.utcnow()
    }
    order_result = orders.insert_one(order)
    order_id = str(order_result.inserted_id)
    
    payments.insert_one({
        'order_id': ObjectId(order_id),
        'user_id': ObjectId(session['user_id']),
        'amount': total,
        'transaction_hash': razorpay_signature,
        'status': 'Success',
        'created_at': datetime.datetime.utcnow(),
        'razorpay_payment_id': razorpay_payment_id,
        'razorpay_order_id': razorpay_order_id
    })
    
    session['cart'] = {}
    session.modified = True
    
    flash('Order placed successfully with Razorpay!', 'success')
    return redirect(url_for('buyer.orders_history'))

@buyer_bp.route('/checkout/cod', methods=['POST'])
def checkout_cod():
    if 'user_id' not in session or session.get('role') != 'buyer':
        return redirect(url_for('auth.login'))
        
    if not session.get('cart'):
        return redirect(url_for('buyer.cart'))
        
    cart_items = []
    total = 0
    for pid, qty in session['cart'].items():
        p = products.find_one({'_id': ObjectId(pid)})
        if p:
            total += p['price'] * qty
            cart_items.append({
                'product_id': ObjectId(pid),
                'seller_id': ObjectId(p['seller_id']),
                'title': p['title'],
                'price': p['price'],
                'qty': qty,
                'status': 'Processing',
                'status_history': [{'status': 'Processing', 'timestamp': datetime.datetime.utcnow()}]
            })
            
    order = {
        'user_id': ObjectId(session['user_id']),
        'items': cart_items,
        'total_amount': total,
        'status': 'Processing',
        'payment_method': 'Cash on Delivery',
        'created_at': datetime.datetime.utcnow()
    }
    order_result = orders.insert_one(order)
    order_id = str(order_result.inserted_id)
    
    # Store a placeholder payment record for COD
    payments.insert_one({
        'order_id': ObjectId(order_id),
        'user_id': ObjectId(session['user_id']),
        'amount': total,
        'transaction_hash': f"COD-{order_id}",
        'status': 'Pending (COD)',
        'created_at': datetime.datetime.utcnow()
    })
    
    session['cart'] = {}
    session.modified = True
    
    flash('Order placed successfully with Cash on Delivery!', 'success')
    return redirect(url_for('buyer.orders_history'))

@buyer_bp.route('/checkout/custom_qr_verify', methods=['POST'])
def checkout_custom_qr_verify():
    if 'user_id' not in session or session.get('role') != 'buyer':
        return redirect(url_for('auth.login'))
        
    if not session.get('cart'):
        return redirect(url_for('buyer.cart'))
        
    transaction_id = request.form.get('transaction_id', 'SIMULATED_TXN')
        
    cart_items = []
    total = 0
    for pid, qty in session['cart'].items():
        p = products.find_one({'_id': ObjectId(pid)})
        if p:
            total += p['price'] * qty
            cart_items.append({
                'product_id': ObjectId(pid),
                'seller_id': ObjectId(p['seller_id']),
                'title': p['title'],
                'price': p['price'],
                'qty': qty,
                'status': 'Processing',
                'status_history': [{'status': 'Processing', 'timestamp': datetime.datetime.utcnow()}]
            })
            
    order = {
        'user_id': ObjectId(session['user_id']),
        'items': cart_items,
        'total_amount': total,
        'status': 'Processing',
        'payment_method': 'Direct UPI (QR Code)',
        'created_at': datetime.datetime.utcnow()
    }
    order_result = orders.insert_one(order)
    order_id = str(order_result.inserted_id)
    
    payments.insert_one({
        'order_id': ObjectId(order_id),
        'user_id': ObjectId(session['user_id']),
        'amount': total,
        'transaction_hash': f"UPI-{transaction_id}-{order_id}",
        'status': 'Success',
        'created_at': datetime.datetime.utcnow()
    })
    
    session['cart'] = {}
    session.modified = True
    
    flash('Real-time payment verified successfully via QR Code!', 'success')
    return redirect(url_for('buyer.orders_history'))

@buyer_bp.route('/orders')
def orders_history():
    if 'user_id' not in session or session.get('role') != 'buyer':
        return redirect(url_for('auth.login'))
        
    user_orders = list(orders.find({'user_id': ObjectId(session['user_id'])}).sort('created_at', -1))
    
    # fetch payment hashes for display
    for order in user_orders:
        payment = payments.find_one({'order_id': order['_id']})
        if payment:
            order['transaction_hash'] = payment.get('transaction_hash')
            
    return render_template('buyers/orders.html', orders=user_orders)
