from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import stripe
import os
from app.models.order import Order
from app.models.user import User
from app.extensions import db

payment_bp = Blueprint("payments", __name__)

# Configure Stripe
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")


@payment_bp.route("/create-payment-intent", methods=["POST"])
@jwt_required()
def create_payment_intent():
    """Create a Stripe Payment Intent for the order."""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json() or {}
        
        amount = data.get("amount")  # Amount in dollars
        order_id = data.get("order_id")
        
        if not amount:
            return jsonify({"error": "Amount is required"}), 400
        
        # Convert to cents (Stripe expects smallest currency unit)
        amount_cents = int(float(amount) * 100)
        
        # Create Payment Intent
        intent = stripe.PaymentIntent.create(
            amount=amount_cents,
            currency="usd",
            metadata={
                "user_id": user_id,
                "order_id": order_id or "pending"
            },
            automatic_payment_methods={
                "enabled": True,
            },
        )
        
        return jsonify({
            "clientSecret": intent.client_secret,
            "paymentIntentId": intent.id
        }), 200
        
    except stripe.error.StripeError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "Failed to create payment intent"}), 500


@payment_bp.route("/confirm-payment", methods=["POST"])
@jwt_required()
def confirm_payment():
    """Confirm payment and update order status."""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json() or {}
        
        payment_intent_id = data.get("payment_intent_id")
        order_id = data.get("order_id")
        
        if not payment_intent_id or not order_id:
            return jsonify({"error": "Payment intent ID and order ID are required"}), 400
        
        # Retrieve the payment intent from Stripe
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        
        if intent.status != "succeeded":
            return jsonify({"error": "Payment not completed", "status": intent.status}), 400
        
        # Update order with payment information
        order = Order.query.filter_by(id=order_id, user_id=user_id).first()
        if not order:
            return jsonify({"error": "Order not found"}), 404
        
        order.payment_method = "STRIPE"
        order.stripe_payment_intent_id = payment_intent_id
        order.status = "PROCESSING"
        db.session.commit()
        
        return jsonify({
            "message": "Payment confirmed successfully",
            "order": order.to_dict()
        }), 200
        
    except stripe.error.StripeError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "Failed to confirm payment"}), 500


@payment_bp.route("/webhook", methods=["POST"])
def stripe_webhook():
    """Handle Stripe webhook events."""
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get("Stripe-Signature")
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except ValueError:
        return jsonify({"error": "Invalid payload"}), 400
    except stripe.error.SignatureVerificationError:
        return jsonify({"error": "Invalid signature"}), 400
    
    # Handle the event
    if event["type"] == "payment_intent.succeeded":
        payment_intent = event["data"]["object"]
        # Update order status
        order_id = payment_intent.metadata.get("order_id")
        if order_id and order_id != "pending":
            order = Order.query.get(int(order_id))
            if order and not order.stripe_payment_intent_id:
                order.stripe_payment_intent_id = payment_intent.id
                order.status = "PROCESSING"
                db.session.commit()
    
    elif event["type"] == "payment_intent.payment_failed":
        payment_intent = event["data"]["object"]
        # Handle failed payment
        order_id = payment_intent.metadata.get("order_id")
        if order_id and order_id != "pending":
            order = Order.query.get(int(order_id))
            if order:
                order.status = "CANCELLED"
                db.session.commit()
    
    return jsonify({"status": "success"}), 200


@payment_bp.route("/config", methods=["GET"])
def get_stripe_config():
    """Get Stripe publishable key for frontend."""
    return jsonify({
        "publishableKey": os.getenv("STRIPE_PUBLISHABLE_KEY")
    }), 200
