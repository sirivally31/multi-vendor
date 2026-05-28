from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from bson.objectid import ObjectId
from utils.database import products, orders, payments
import datetime

seller_bp = Blueprint('seller', __name__, url_prefix='/seller')

def login_required():
    if 'user_id' not in session or session.get('role') != 'seller':
        return False
    return True

@seller_bp.route('/dashboard')
def dashboard():
    if not login_required(): return redirect(url_for('auth.login'))
    
    seller_id = ObjectId(session['user_id'])
    my_products = list(products.find({'seller_id': seller_id}))
    
    # Simple aggregate to get orders containing this seller's products
    my_orders = []
    all_orders = list(orders.find({'items.seller_id': seller_id}))
    
    # Filter only relevant items
    for order in all_orders:
        relevant_items = [item for item in order['items'] if item['seller_id'] == seller_id]
        if relevant_items:
            order_copy = order.copy()
            order_copy['items'] = relevant_items
            order_copy['subtotal'] = sum(i['price'] * i['qty'] for i in relevant_items)
            my_orders.append(order_copy)
            
    return render_template('sellers/dashboard.html', products=my_products, orders=my_orders)

@seller_bp.route('/product/add', methods=['GET', 'POST'])
def add_product():
    if not login_required(): return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        image_url = request.form.get('image_url') or 'https://via.placeholder.com/400x300'
        
        products.insert_one({
            'seller_id': ObjectId(session['user_id']),
            'title': title,
            'description': description,
            'price': price,
            'image_url': image_url
        })
        flash('Product added successfully', 'success')
        return redirect(url_for('seller.dashboard'))
        
    return render_template('sellers/manage_product.html', action='Add')

@seller_bp.route('/product/edit/<product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if not login_required(): return redirect(url_for('auth.login'))
    
    product = products.find_one({'_id': ObjectId(product_id), 'seller_id': ObjectId(session['user_id'])})
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('seller.dashboard'))
        
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        image_url = request.form.get('image_url') or 'https://via.placeholder.com/400x300'
        
        products.update_one({'_id': ObjectId(product_id)}, {
            '$set': {
                'title': title,
                'description': description,
                'price': price,
                'image_url': image_url
            }
        })
        flash('Product updated successfully', 'success')
        return redirect(url_for('seller.dashboard'))
        
    return render_template('sellers/manage_product.html', action='Edit', product=product)

@seller_bp.route('/product/delete/<product_id>', methods=['POST'])
def delete_product(product_id):
    if not login_required(): return redirect(url_for('auth.login'))
    products.delete_one({'_id': ObjectId(product_id), 'seller_id': ObjectId(session['user_id'])})
    flash('Product deleted', 'success')
    return redirect(url_for('seller.dashboard'))

@seller_bp.route('/order/<order_id>/item/<product_id>/update_status', methods=['POST'])
def update_item_status(order_id, product_id):
    if not login_required(): return redirect(url_for('auth.login'))
    
    new_status = request.form.get('status')
    if new_status not in ['Processing', 'Shipped', 'Out for Delivery', 'Delivered']:
        flash('Invalid status', 'error')
        return redirect(url_for('seller.dashboard'))
        
    seller_id = ObjectId(session['user_id'])
    
    # We need to update the specific item within the items array of the order
    result = orders.update_one(
        {'_id': ObjectId(order_id), 'items': {'$elemMatch': {'product_id': ObjectId(product_id), 'seller_id': seller_id}}},
        {
            '$set': {'items.$.status': new_status},
            '$push': {'items.$.status_history': {'status': new_status, 'timestamp': datetime.datetime.utcnow()}}
        }
    )
    
    if result.modified_count > 0:
        flash('Item status updated successfully', 'success')
    else:
        flash('Failed to update status or item not found', 'error')
        
    return redirect(url_for('seller.dashboard'))
