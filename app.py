# app.py
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_pymongo import PyMongo
from dotenv import load_dotenv
from bson.objectid import ObjectId

# Load environment variables from .env file (for local testing)
load_dotenv()

app = Flask(__name__)

# CONFIGURATION
app.secret_key = os.environ.get("SECRET_KEY", "default_secret_for_dev")
app.config["MONGO_URI"] = os.environ.get("MONGO_URI")

# Initialize PyMongo
try:
    mongo = PyMongo(app)
    # Test connection
    mongo.db.command('ping')
    print("MongoDB Connected Successfully!")
except Exception as e:
    print(f"MongoDB Connection Error: {e}")
    mongo = None # Handle connection failure gracefully

# --- ROUTES ---

@app.route('/')
def index():
    """Landing Page showing product."""
    return render_template('index.html')

@app.route('/order/step1', methods=['GET', 'POST'])
def personal_info():
    """Step 1: Mandatory Personal Details."""
    if request.method == 'POST':
        # Collect data and store in session (temporary)
        session['customer_name'] = request.form.get('name')
        session['customer_email'] = request.form.get('email')
        session['customer_number'] = request.form.get('number')
        session['customer_place'] = request.form.get('place')
        return redirect(url_for('address_info'))
    
    return render_template('form_personal.html')

@app.route('/order/step2', methods=['GET', 'POST'])
def address_info():
    """Step 2: Destination Address."""
    # Security check: Ensure they did Step 1
    if 'customer_name' not in session:
        return redirect(url_for('personal_info'))

    if request.method == 'POST':
        session['customer_address'] = request.form.get('address')
        session['customer_city'] = request.form.get('city')
        session['customer_state'] = request.form.get('state')
        return redirect(url_for('payment_info'))

    return render_template('form_address.html')

@app.route('/order/step3', methods=['GET', 'POST'])
def payment_info():
    """Step 3: Payment Option."""
    # Security check: Ensure they did preceding steps
    if 'customer_address' not in session:
        return redirect(url_for('address_info'))

    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        
        # Structure the final order data
        order_data = {
            "personal": {
                "name": session.get('customer_name'),
                "email": session.get('customer_email'),
                "number": session.get('customer_number'),
                "place": session.get('customer_place')
            },
            "shipping": {
                "address": session.get('customer_address'),
                "city": session.get('customer_city'),
                "state": session.get('customer_state')
            },
            "payment_method": payment_method,
            "status": "Pending" # Default status
        }

        # SAVE TO MONGODB
        if mongo:
            try:
                orders_collection = mongo.db.orders
                result = orders_collection.insert_one(order_data)
                session['last_order_id'] = str(result.inserted_id)
                
                # Clear session data after successful submission
                session.pop('customer_name', None)
                session.pop('customer_email', None)
                # ... pop other session data ...

                return redirect(url_for('success'))
            except Exception as e:
                flash(f"Error saving order: {e}", "error")
                return render_template('form_payment.html')
        else:
            flash("Database not connected.", "error")
            return render_template('form_payment.html')

    return render_template('form_payment.html')

@app.route('/success')
def success():
    """Confirmation page."""
    order_id = session.get('last_order_id')
    if not order_id:
        return redirect(url_for('index'))
    return render_template('success.html', order_id=order_id)

if __name__ == "__main__":
    # Render requires 0.0.0.0 and will provide the PORT env var
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)