# Stripe Integration Setup Guide

## Backend Setup

### 1. Get Stripe API Keys
1. Go to [Stripe Dashboard](https://dashboard.stripe.com/)
2. Create an account or log in
3. Navigate to **Developers** → **API Keys**
4. Copy your **Publishable Key** (starts with `pk_test_`)
5. Copy your **Secret Key** (starts with `sk_test_`)

### 2. Configure Environment Variables
Create or update `backend/.env` with your Stripe keys:

```env
SECRET_KEY=your-super-secret-key-change-this
JWT_SECRET_KEY=your-jwt-secret-key-change-this
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/ecommerce_db

# Stripe Configuration
STRIPE_SECRET_KEY=sk_test_your_actual_stripe_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_test_your_actual_stripe_publishable_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here
```

### 3. Run Database Migration
The Order model now includes `stripe_payment_intent_id` field. Run migration:

```bash
cd backend
flask db migrate -m "Add Stripe payment fields to Order"
flask db upgrade
```

Or if you're not using migrations, just restart the app to auto-create the new column.

## Frontend Setup

### 1. Environment Variables (Optional)
If you want to configure Stripe from frontend environment variables:

Create `frontend/.env`:
```env
VITE_STRIPE_PUBLISHABLE_KEY=pk_test_your_key_here
```

Note: The app currently fetches the publishable key from the backend `/api/payments/config` endpoint, which is more secure.

## Testing Stripe Integration

### Test Card Numbers
Stripe provides test card numbers for development:

- **Success**: `4242 4242 4242 4242`
- **Decline**: `4000 0000 0000 0002`
- **Requires Authentication**: `4000 0025 0000 3155`

**Additional Details for Testing:**
- **Expiry**: Any future date (e.g., 12/34)
- **CVC**: Any 3 digits (e.g., 123)
- **ZIP**: Any 5 digits (e.g., 12345)

### Test the Payment Flow

1. **Start both servers:**
   ```bash
   # Terminal 1 - Backend
   cd backend
   python run.py

   # Terminal 2 - Frontend
   cd frontend
   npm run dev
   ```

2. **Add items to cart and proceed to checkout**

3. **Select "Credit/Debit Card" (Stripe) as payment method**

4. **Click "Place Order"** - This creates the order and opens Stripe payment modal

5. **Enter test card details** and complete payment

6. **Check order status** in Orders page - should show "PROCESSING" status

## Webhook Setup (Optional - for Production)

Webhooks allow Stripe to notify your backend about payment events.

### Local Testing with Stripe CLI

1. **Install Stripe CLI:**
   - Windows: Download from [Stripe CLI releases](https://github.com/stripe/stripe-cli/releases)
   - Mac: `brew install stripe/stripe-cli/stripe`
   - Linux: Download from releases page

2. **Login to Stripe:**
   ```bash
   stripe login
   ```

3. **Forward webhook events to local server:**
   ```bash
   stripe listen --forward-to localhost:5000/api/payments/webhook
   ```

4. **Copy the webhook signing secret** (starts with `whsec_`) and add to `.env`:
   ```env
   STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here
   ```

### Production Webhook Setup

1. Go to **Stripe Dashboard** → **Developers** → **Webhooks**
2. Click **Add endpoint**
3. Enter your production URL: `https://yourdomain.com/api/payments/webhook`
4. Select events to listen to:
   - `payment_intent.succeeded`
   - `payment_intent.payment_failed`
5. Copy the **Signing secret** and add to production environment variables

## Payment Flow Overview

```
1. User adds items to cart
2. User selects Stripe payment method
3. User clicks "Place Order"
   ↓
4. Backend creates order with status "PLACED"
   ↓
5. Frontend creates Payment Intent via /api/payments/create-payment-intent
   ↓
6. Stripe payment form appears in modal
   ↓
7. User enters card details
   ↓
8. Stripe processes payment
   ↓
9. Frontend confirms payment via /api/payments/confirm-payment
   ↓
10. Backend updates order status to "PROCESSING"
    ↓
11. User redirected to Orders page
```

## Features Implemented

✅ **Secure Payment Processing** - PCI-compliant through Stripe
✅ **Payment Intent API** - Modern Stripe integration
✅ **Automatic Payment Methods** - Supports cards, wallets, etc.
✅ **Order Tracking** - Links Stripe payment ID to order
✅ **Webhook Support** - Real-time payment status updates
✅ **Test Mode** - Safe testing with test cards
✅ **Error Handling** - Clear error messages for failed payments
✅ **Responsive UI** - Beautiful payment modal
✅ **3D Secure Support** - Enhanced security for card payments

## Troubleshooting

### "Failed to load Stripe config"
- Check that backend is running
- Verify `STRIPE_PUBLISHABLE_KEY` is set in backend `.env`
- Check browser console for network errors

### "Payment failed"
- Verify `STRIPE_SECRET_KEY` is correct in backend `.env`
- Check that you're using test card numbers in test mode
- Look at backend logs for detailed error messages

### "Order not found"
- Ensure order is created before showing Stripe modal
- Check that order ID is passed correctly to StripeCheckout component

### Database errors
- Run migrations to add `stripe_payment_intent_id` column
- Restart backend server after migration

## Security Notes

🔒 **Never commit API keys to version control**
🔒 **Use test keys in development**
🔒 **Rotate keys periodically**
🔒 **Keep Stripe library updated**
🔒 **Validate webhook signatures**

## Next Steps

- [ ] Test with different card types
- [ ] Set up webhook endpoints
- [ ] Add refund functionality
- [ ] Implement saved payment methods
- [ ] Add payment history view
- [ ] Configure production Stripe keys when deploying

---

For more information, visit [Stripe Documentation](https://stripe.com/docs)
