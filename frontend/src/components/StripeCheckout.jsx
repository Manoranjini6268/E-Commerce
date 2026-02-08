import { useState, useEffect } from 'react';
import { loadStripe } from '@stripe/stripe-js';
import { Elements, PaymentElement, useStripe, useElements } from '@stripe/react-stripe-js';
import API from '../api/axios';
import './StripeCheckout.css';

// Initialize Stripe with publishable key
let stripePromise = null;

const getStripePromise = async () => {
  if (!stripePromise) {
    try {
      const res = await API.get('/payments/config');
      stripePromise = loadStripe(res.data.publishableKey);
    } catch (error) {
      console.error('Failed to load Stripe config:', error);
    }
  }
  return stripePromise;
};

function CheckoutForm({ orderId, amount, onSuccess, onError }) {
  const stripe = useStripe();
  const elements = useElements();
  const [isProcessing, setIsProcessing] = useState(false);
  const [message, setMessage] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!stripe || !elements) {
      return;
    }

    setIsProcessing(true);
    setMessage('');

    try {
      // Confirm the payment
      const { error, paymentIntent } = await stripe.confirmPayment({
        elements,
        confirmParams: {
          return_url: `${window.location.origin}/orders`,
        },
        redirect: 'if_required',
      });

      if (error) {
        setMessage(error.message);
        onError(error.message);
      } else if (paymentIntent && paymentIntent.status === 'succeeded') {
        // Confirm payment on backend
        await API.post('/payments/confirm-payment', {
          payment_intent_id: paymentIntent.id,
          order_id: orderId,
        });
        onSuccess(paymentIntent.id);
      }
    } catch (err) {
      setMessage('Payment failed. Please try again.');
      onError(err.message || 'Payment failed');
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="stripe-checkout-form">
      <PaymentElement />
      {message && <div className="payment-message">{message}</div>}
      <button 
        type="submit" 
        disabled={isProcessing || !stripe || !elements}
        className="stripe-pay-button"
      >
        {isProcessing ? 'Processing...' : `Pay $${amount.toFixed(2)}`}
      </button>
    </form>
  );
}

export default function StripeCheckout({ orderId, amount, onSuccess, onError }) {
  const [clientSecret, setClientSecret] = useState('');
  const [loading, setLoading] = useState(true);
  const [stripePromiseState, setStripePromiseState] = useState(null);

  useEffect(() => {
    const initStripe = async () => {
      const promise = await getStripePromise();
      setStripePromiseState(promise);
    };
    initStripe();
  }, []);

  useEffect(() => {
    const createPaymentIntent = async () => {
      try {
        const res = await API.post('/payments/create-payment-intent', {
          amount,
          order_id: orderId,
        });
        setClientSecret(res.data.clientSecret);
      } catch (error) {
        console.error('Failed to create payment intent:', error);
        onError('Failed to initialize payment');
      } finally {
        setLoading(false);
      }
    };

    if (amount > 0) {
      createPaymentIntent();
    }
  }, [amount, orderId, onError]);

  if (loading || !clientSecret || !stripePromiseState) {
    return <div className="stripe-loading">Loading payment form...</div>;
  }

  const options = {
    clientSecret,
    appearance: {
      theme: 'stripe',
      variables: {
        colorPrimary: '#0f172a',
      },
    },
  };

  return (
    <div className="stripe-checkout-container">
      <Elements stripe={stripePromiseState} options={options}>
        <CheckoutForm 
          orderId={orderId} 
          amount={amount} 
          onSuccess={onSuccess} 
          onError={onError} 
        />
      </Elements>
    </div>
  );
}
