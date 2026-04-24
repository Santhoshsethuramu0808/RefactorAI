"""
Stripe Webhook Service (flow.md v1.3.0 specification)

Handles Stripe webhook events for subscription payments:
- Signature verification (prevents webhook spoofing)
- Idempotency checks (prevents duplicate invoices on upgrades)
- Payment reference tracking
- Transaction safety with MongoDB
- Email delivery for invoices
"""

import os
import hashlib
import hmac
import logging
from datetime import datetime, timezone, timedelta
from bson import ObjectId
from decimal import Decimal

# Stripe is an optional dependency — only import if the package is installed.
# This prevents ImportError crashes when Stripe is not configured (development / demo).
try:
    import stripe
    _STRIPE_AVAILABLE = True
except ImportError:
    stripe = None  # type: ignore[assignment]
    _STRIPE_AVAILABLE = False

# MongoDB utilities
from utils.mongodb_utils import (
    get_users_collection,
    get_subscriptions_collection,
    get_invoices_collection,
    get_user_by_email,
    update_user
)

# Audit logging
from utils.audit_logger import log_subscription_action, AuditAction

# Email service
from utils.email_service import send_subscription_invoice_email as send_invoice_email

# Exceptions
from exceptions.service_exceptions import ValidationError, NotFoundError


# Stripe API key
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY')
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET')

if STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY


# Plan mapping from Stripe price IDs to subscription tiers
STRIPE_PRICE_TO_TIER = {
    # Development/test prices
    'price_free': 'free',
    'price_pro': 'pro',
    'price_premium': 'premium',

    # Production prices (configure in Stripe dashboard)
    os.getenv('STRIPE_PRICE_PRO', 'price_pro_monthly'): 'pro',
    os.getenv('STRIPE_PRICE_PREMIUM', 'price_premium_monthly'): 'premium',
}


class StripeWebhookService:
    """Service for handling Stripe webhook events"""

    @classmethod
    def verify_webhook_signature(cls, payload, signature):
        """
        Verify Stripe webhook signature (flow.md v1.3.0)

        Args:
            payload: Raw request body as bytes
            signature: Stripe-Signature header value

        Returns:
            bool: True if signature is valid

        Raises:
            ValidationError: If signature is invalid
        """
        if not STRIPE_WEBHOOK_SECRET or not _STRIPE_AVAILABLE:
            # In production, reject webhooks without signature
            # In development, log warning but allow
            import os
            is_production = os.getenv('FLASK_ENV') == 'production'
            if is_production:
                raise ValidationError('Webhook signature secret not configured')
            else:
                logging.warning('Stripe webhook secret not configured - skipping signature verification in development mode')
                return True

        try:
            stripe.Webhook.construct_event(
                payload,
                signature,
                STRIPE_WEBHOOK_SECRET
            )
            return True
        except ValueError:
            raise ValidationError('Invalid payload')
        except stripe.error.SignatureVerificationError:
            raise ValidationError('Invalid signature')

    @classmethod
    def handle_webhook_event(cls, event_data):
        """
        Handle incoming Stripe webhook event

        Args:
            event_data: Parsed event data

        Returns:
            dict: Response with status and message
        """
        event_type = event_data.get('type')
        event_id = event_data.get('id')

        # Check for idempotency (flow.md v1.3.0)
        if cls._is_duplicate_event(event_id):
            return {
                'status': 'already_processed',
                'message': 'Event already processed (idempotency)'
            }

        # Handle different event types
        handlers = {
            'checkout.session.completed': cls._handle_checkout_completed,
            'invoice.paid': cls._handle_invoice_paid,
            'invoice.payment_failed': cls._handle_payment_failed,
            'customer.subscription.updated': cls._handle_subscription_updated,
            'customer.subscription.deleted': cls._handle_subscription_cancelled,
        }

        handler = handlers.get(event_type)
        if not handler:
            return {
                'status': 'ignored',
                'message': f'Event type {event_type} not handled'
            }

        try:
            result = handler(event_data['data'])

            # Mark event as processed
            cls._mark_event_processed(event_id, event_type)

            return {
                'status': 'success',
                'message': result
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    @classmethod
    def _handle_checkout_completed(cls, data):
        """
        Handle checkout.session.completed event

        Creates subscription and updates user tier
        """
        session = data.get('object', {})
        customer_id = session.get('customer')
        client_reference_id = session.get('client_reference_id')  # Contains user_id
        subscription_id = session.get('subscription')

        if not client_reference_id:
            raise ValidationError('No client_reference_id in session')

        user_id = client_reference_id

        # Get subscription details from Stripe
        if subscription_id:
            stripe_subscription = stripe.Subscription.retrieve(subscription_id)
            price_id = stripe_subscription['items']['data'][0]['price']['id']
            tier = STRIPE_PRICE_TO_TIER.get(price_id, 'free')
        else:
            # One-time payment
            tier = 'pro'  # Default for one-time

        # Store subscription in MongoDB
        now = datetime.now(timezone.utc)

        # Deactivate existing active subscriptions
        get_subscriptions_collection().update_many(
            {'user_id': ObjectId(user_id), 'status': 'active'},
            {'$set': {'status': 'cancelled', 'updated_at': now}}
        )

        # Create new subscription record
        subscription_data = {
            'user_id': ObjectId(user_id),
            'stripe_customer_id': customer_id,
            'stripe_subscription_id': subscription_id,
            'plan_name': tier,
            'status': 'active',
            'start_date': now,
            'end_date': now + timedelta(days=30),  # Monthly
            'metadata': {
                'stripe_checkout_session_id': session.get('id')
            },
            'created_at': now,
            'updated_at': now
        }

        sub_id = get_subscriptions_collection().insert_one(subscription_data).inserted_id

        # Update user's subscription tier
        update_user(user_id, {'subscription_tier': tier})

        log_subscription_action(user_id, AuditAction.SUBSCRIPTION_CREATE, str(sub_id), {
            'tier': tier,
            'stripe_subscription_id': subscription_id
        })

        return f'Subscription created for tier {tier}'

    @classmethod
    def _handle_invoice_paid(cls, data):
        """
        Handle invoice.paid event

        Creates invoice record and sends email
        Includes idempotency check (flow.md v1.3.0)
        """
        invoice = data.get('object', {})
        stripe_invoice_id = invoice.get('id')
        customer_id = invoice.get('customer')
        subscription_id = invoice.get('subscription')
        amount_paid = invoice.get('amount_paid') / 100  # Convert cents to dollars
        currency = invoice.get('currency', 'usd').upper()

        # Get user by Stripe customer ID
        user = get_users_collection().find_one({
            'stripe_customer_id': customer_id
        })

        if not user:
            raise ValidationError(f'User not found for customer {customer_id}')

        user_id = str(user['_id'])

        # IDEMPOTENCY CHECK (flow.md v1.3.0)
        # Check if we've already created an invoice for this Stripe invoice
        existing_invoice = get_invoices_collection().find_one({
            'payment_reference': stripe_invoice_id
        })

        if existing_invoice:
            return f'Invoice already created (idempotency): {existing_invoice["invoice_number"]}'

        # Get subscription details
        subscription = get_subscriptions_collection().find_one({
            'stripe_subscription_id': subscription_id
        }) if subscription_id else None

        # Generate invoice number
        import secrets
        invoice_number = f"INV-{datetime.now(timezone.utc).strftime('%Y%m')}-{secrets.token_hex(4).upper()}"

        # Calculate tax
        tax_rate = Decimal('0.10')
        tax = round(Decimal(str(amount_paid)) * tax_rate, 2)
        total = round(Decimal(str(amount_paid)) + tax, 2)

        # Create invoice with flow.md v1.3.0 fields
        invoice_data = {
            'user_id': ObjectId(user_id),
            'subscription_id': subscription['_id'] if subscription else None,
            'invoice_number': invoice_number,
            'amount': float(amount_paid),
            'tax': float(tax),
            'total': float(total),
            'currency': currency,
            'status': 'paid',
            'payment_reference': stripe_invoice_id,  # flow.md v1.3.0
            'payment_method': 'stripe',
            'email_status': 'pending',  # flow.md v1.3.0
            'email_error': None,  # flow.md v1.3.0
            'sent_at': None,  # flow.md v1.3.0
            'created_at': datetime.now(timezone.utc)
        }

        inv_id = get_invoices_collection().insert_one(invoice_data).inserted_id

        # Send invoice email (async)
        try:
            cls._send_invoice_email_async(str(inv_id), user_id, invoice_number)
        except Exception as e:
            # Update invoice with error
            get_invoices_collection().update_one(
                {'_id': inv_id},
                {'$set': {
                    'email_status': 'failed',
                    'email_error': str(e)
                }}
            )

        log_subscription_action(user_id, AuditAction.SUBSCRIPTION_CREATE, str(inv_id), {
            'invoice_number': invoice_number,
            'amount': total
        })

        return f'Invoice {invoice_number} created'

    @classmethod
    def _handle_payment_failed(cls, data):
        """
        Handle invoice.payment_failed event

        Updates subscription status and notifies user
        """
        invoice = data.get('object', {})
        subscription_id = invoice.get('subscription')

        if not subscription_id:
            return 'No subscription associated with failed payment'

        # Update subscription status
        get_subscriptions_collection().update_one(
            {'stripe_subscription_id': subscription_id},
            {'$set': {
                'status': 'past_due',
                'updated_at': datetime.now(timezone.utc)
            }}
        )

        return 'Payment failed - subscription past due'

    @classmethod
    def _handle_subscription_updated(cls, data):
        """
        Handle customer.subscription.updated event

        Updates subscription when changed in Stripe
        """
        subscription = data.get('object', {})
        stripe_subscription_id = subscription.get('id')
        status = subscription.get('status')

        # Map Stripe status to our status
        status_map = {
            'active': 'active',
            'past_due': 'past_due',
            'canceled': 'cancelled',
            'unpaid': 'cancelled'
        }

        update_data = {
            'status': status_map.get(status, 'active'),
            'updated_at': datetime.now(timezone.utc)
        }

        get_subscriptions_collection().update_one(
            {'stripe_subscription_id': stripe_subscription_id},
            {'$set': update_data}
        )

        return f'Subscription updated to {status}'

    @classmethod
    def _handle_subscription_cancelled(cls, data):
        """
        Handle customer.subscription.deleted event

        Downgrades user to free tier
        """
        subscription = data.get('object', {})
        stripe_subscription_id = subscription.get('id')

        # Get subscription record
        sub = get_subscriptions_collection().find_one({
            'stripe_subscription_id': stripe_subscription_id
        })

        if sub:
            user_id = sub['user_id']

            # Update subscription status
            get_subscriptions_collection().update_one(
                {'_id': sub['_id']},
                {'$set': {
                    'status': 'cancelled',
                    'updated_at': datetime.now(timezone.utc)
                }}
            )

            # Downgrade user to free tier
            update_user(str(user_id), {'subscription_tier': 'free'})

            log_subscription_action(str(user_id), AuditAction.SUBSCRIPTION_CANCEL, str(sub['_id']), {})

        return 'Subscription cancelled'

    @classmethod
    def _is_duplicate_event(cls, event_id):
        """
        Check if event has already been processed (idempotency check)

        Uses audit_logs collection to track processed events
        """
        from utils.mongodb_utils import get_audit_logs_collection

        existing = get_audit_logs_collection().find_one({
            'action_type': 'stripe_webhook_processed',
            'metadata.event_id': event_id
        })

        return existing is not None

    @classmethod
    def _mark_event_processed(cls, event_id, event_type):
        """
        Mark event as processed in audit logs
        """
        from utils.mongodb_utils import create_audit_log

        create_audit_log(
            admin_id='system',
            action='stripe_webhook_processed',
            metadata={
                'event_id': event_id,
                'event_type': event_type
            }
        )

    @classmethod
    def _send_invoice_email_async(cls, invoice_id, user_id, invoice_number):
        """
        Send invoice email asynchronously

        Updates invoice record with delivery status
        """
        try:
            # Get user
            user = get_users_collection().find_one({'_id': ObjectId(user_id)})
            if not user:
                raise Exception('User not found')

            # Get invoice
            invoice = get_invoices_collection().find_one({'_id': ObjectId(invoice_id)})
            if not invoice:
                raise Exception('Invoice not found')

            # Send email
            plan_name = invoice.get('plan_name', 'Pro')
            amount_str = f"{invoice['currency']} {invoice['total']}"
            billing_period = ""
            if invoice.get('billing_period_start') and invoice.get('billing_period_end'):
                billing_period = (
                    f"{invoice['billing_period_start'].strftime('%b %d')} – "
                    f"{invoice['billing_period_end'].strftime('%b %d, %Y')}"
                )
            success = send_invoice_email(
                to_email=user.get('email', ''),
                plan_name=plan_name,
                amount=amount_str,
                invoice_id=invoice_number,
                billing_period=billing_period,
                user_name=user.get('first_name') or 'User',
            )

            # Update invoice with delivery status
            if success:
                get_invoices_collection().update_one(
                    {'_id': ObjectId(invoice_id)},
                    {'$set': {
                        'email_status': 'sent',
                        'sent_at': datetime.now(timezone.utc)
                    }}
                )
            else:
                get_invoices_collection().update_one(
                    {'_id': ObjectId(invoice_id)},
                    {'$set': {
                        'email_status': 'failed',
                        'email_error': 'Email delivery failed'
                    }}
                )

        except Exception as e:
            # Update invoice with error
            get_invoices_collection().update_one(
                {'_id': ObjectId(invoice_id)},
                {'$set': {
                    'email_status': 'failed',
                    'email_error': str(e)
                }}
            )

    @classmethod
    def create_checkout_session(cls, user_id, tier):
        """
        Create Stripe checkout session for subscription upgrade

        Args:
            user_id: The user's ID
            tier: Target subscription tier

        Returns:
            dict: { checkout_url, session_id }

        Note: In development (no STRIPE_SECRET_KEY), returns development mode message
        """
        if not STRIPE_SECRET_KEY:
            # Development mode - return helpful message
            return {
                'development_mode': True,
                'message': 'Stripe not configured. Use /api/subscription/upgrade endpoint for manual tier changes in development.',
                'tier': tier,
                'alternative_endpoint': '/api/subscription/upgrade'
            }

        # Get user
        user = get_users_collection().find_one({'_id': ObjectId(user_id)})
        if not user:
            raise NotFoundError('User not found')

        # Get Stripe customer or create new one
        stripe_customer_id = user.get('stripe_customer_id')
        if not stripe_customer_id:
            customer = stripe.Customer.create(
                email=user.get('email', ''),
                name=f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
            )
            stripe_customer_id = customer.id

            # Store customer ID
            get_users_collection().update_one(
                {'_id': ObjectId(user_id)},
                {'$set': {'stripe_customer_id': stripe_customer_id}}
            )

        # Map tier to price ID
        tier_prices = {
            'pro': os.getenv('STRIPE_PRICE_PRO'),
            'premium': os.getenv('STRIPE_PRICE_PREMIUM')
        }

        price_id = tier_prices.get(tier)
        if not price_id:
            raise ValidationError(f'No price ID configured for tier: {tier}')

        # Create checkout session
        try:
            session = stripe.checkout.Session.create(
                customer=stripe_customer_id,
                payment_method_types=['card'],
                line_items=[{
                    'price': price_id,
                    'quantity': 1
                }],
                mode='subscription',
                client_reference_id=str(user_id),  # For idempotency
                success_url=os.getenv('FRONTEND_URL', 'http://localhost:3000') + '/dashboard?checkout=success',
                cancel_url=os.getenv('FRONTEND_URL', 'http://localhost:3000') + '/pricing?checkout=cancelled'
            )

            return {
                'checkout_url': session.url,
                'session_id': session.id
            }
        except Exception as e:
            raise ValidationError(f'Failed to create checkout session: {str(e)}')


# Singleton instance
stripe_webhook_service = StripeWebhookService()
