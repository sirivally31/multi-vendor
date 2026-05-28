from flask import Blueprint, render_template, request, redirect, url_for, session, flash
import bcrypt
from utils.database import users, sellers

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role') # 'buyer' or 'seller'

        collection = sellers if role == 'seller' else users
        user = collection.find_one({'email': email})

        if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
            session['user_id'] = str(user['_id'])
            session['role'] = role
            session['name'] = user['name']
            
            if role == 'seller':
                return redirect(url_for('seller.dashboard'))
            return redirect(url_for('buyer.index'))
        else:
            flash('Invalid email or password', 'error')

    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')

        collection = sellers if role == 'seller' else users
        
        if collection.find_one({'email': email}):
            flash('Email already registered', 'error')
            return redirect(url_for('auth.register'))

        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        collection.insert_one({
            'name': name,
            'email': email,
            'password': hashed_password
        })

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('buyer.index'))
