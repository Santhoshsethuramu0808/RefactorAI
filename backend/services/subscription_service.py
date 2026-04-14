"""
Subscription Service - Handles subscription management, billing, and invoicing
As per flow.md specification
"""
import os
import secrets
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from decimal import Decimal

from utils.mongodb_utils import (
    get_users_collection,
    get_subscriptions_collection,
    get_invoices_collection,
    get_user_by_email,
    get_user_by_id,
    update_user,
    UserDocument
)
from utils.audit_logger import log_subscription_action, AuditAction
from utils.pdf_generator import generate_invoice_pdf
from exceptions.service_exceptions import ValidationError, NotFoundError


class SubscriptionTier:
    FREE = 'free'
    PRO = 'pro'
    PREMIUM = 'premium'


class SubscriptionPlan:
    """Subscription plan definitions with pricing and quotas"""

    PLANS = {
        SubscriptionTier.FREE: {
            'name': 'Free',
            'price': 0,
            'currency': 'INR',
            'reviews_per_month': 10,
            'code_gen_per_month': 5,
            'features': [
                'Basic code review',
                'Quick analysis',
                'Community support',
                '7-day history'
            ]
        },
        SubscriptionTier.PRO: {
            'name': 'Pro',
            'price': 2499,
            'currency': 'INR',
            'reviews_per_month': 100,
            'code_gen_per_month': 50,
            'features': [
                'Advanced code review',
                'Security analysis',
                'Performance optimization',
                'Priority support',
                '90-day history',
                'Export to PDF',
                'Custom rules'
            ]
        },
        SubscriptionTier.PREMIUM: {
            'name': 'Premium',
            'price': 8499,
            'currency': 'INR',
            'reviews_per_month': 1000,
            'code_gen_per_month': 500,
            'features': [
                'Everything in Pro',
                'Unlimited history',
                'Team collaboration',
                'SSO integration',
                'Dedicated support',
                'Custom AI models',
                'API access',
                'White-label options'
            ]
        }
    }

    @classmethod
    def get_plan(cls, tier):
        """Get plan details for a tier"""
        return cls.PLANS.get(tier, cls.PLANS[SubscriptionTier.FREE])

    @classmethod
    def get_quota(cls, tier, quota_type='reviews'):
        """Get quota limit for a tier and quota type"""
        plan = cls.get_plan(tier)
        if quota_type == 'reviews':
            return plan['reviews_per_month']
        elif quota_type == 'code_gen':
            return plan['code_gen_per_month']
        return 0


class SubscriptionService:
    """Service for managing subscriptions and billing"""

    @classmethod
    def get_current_subscription(cls, user_id):
        """
        Get current subscription for a user

        Args:
            user_id: The user's ID

        Returns:
            dict: Subscription details with plan and usage
        """
        user = get_user_by_id(user_id)
        if not user:
            raise NotFoundError('User not found')

        # Find active subscription
        subscription = get_subscriptions_collection().find_one({
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'status': 'active'
        }, sort=[('created_at', -1)])

        plan_details = SubscriptionPlan.get_plan(user.subscription_tier)
        usage_stats = user.usage_stats

        now = datetime.now(timezone.utc)
        plan_locked_until = None
        
        if subscription and user.subscription_tier != SubscriptionTier.FREE:
            start_date = subscription.get('start_date')
            if start_date:
                if start_date.tzinfo is None:
                    start_date = start_date.replace(tzinfo=timezone.utc)
                if start_date.year == now.year and start_date.month == now.month:
                    next_month = (start_date.replace(day=1) + timedelta(days=32)).replace(day=1)
                    plan_locked_until = next_month.isoformat()

        def _dt(val):
            """Convert datetime to ISO string; return None if falsy."""
            if val is None:
                return None
            if hasattr(val, 'isoformat'):
                return val.isoformat()
            return str(val)

        start_date_val = subscription.get('start_date') if subscription else user.created_at

        return {
            'subscription': {
                'id': str(subscription['_id']) if subscription else None,
                'plan_name': user.subscription_tier,
                'status': subscription.get('status', 'active') if subscription else 'active',
                'start_date': _dt(start_date_val),
                'end_date': _dt(subscription.get('end_date')) if subscription else None,
                'features': plan_details['features'],
                'plan_locked_until': plan_locked_until
            },
            'plan_details': plan_details,
            'usage': {
                'reviews_count': usage_stats.get('reviews_count', 0),
                'reviews_this_month': usage_stats.get('reviews_this_month', 0),
                'reviews_limit': plan_details['reviews_per_month'],
                'code_gen_count': usage_stats.get('code_gen_count', 0),
                'code_gen_limit': plan_details['code_gen_per_month'],
                'remaining_reviews': max(0, plan_details['reviews_per_month'] - usage_stats.get('reviews_this_month', 0)),
                'last_reset': _dt(usage_stats.get('last_reset'))
            }
        }

    @classmethod
    def upgrade_subscription(cls, user_id, plan_name):
        """
        Upgrade or change subscription plan

        Args:
            user_id: The user's ID
            plan_name: New plan name (free, pro, premium)

        Returns:
            dict: Updated subscription and invoice
        """
        user = get_user_by_id(user_id)
        if not user:
            raise NotFoundError('User not found')

        if plan_name not in SubscriptionPlan.PLANS:
            raise ValidationError(f'Invalid plan: {plan_name}')

        current_plan = getattr(user, 'subscription_tier', SubscriptionTier.FREE)
        
        # Check month-lock rule
        if current_plan != SubscriptionTier.FREE and plan_name != SubscriptionTier.FREE and current_plan != plan_name:
            active_sub = get_subscriptions_collection().find_one({
                'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
                'status': 'active'
            }, sort=[('created_at', -1)])
            
            if active_sub and 'start_date' in active_sub:
                now = datetime.now(timezone.utc)
                start_date = active_sub['start_date']
                if start_date.tzinfo is None:
                    start_date = start_date.replace(tzinfo=timezone.utc)
                    
                if start_date.year == now.year and start_date.month == now.month:
                    next_month = (start_date.replace(day=1) + timedelta(days=32)).replace(day=1)
                    raise ValidationError(f'Plan changes are locked until {next_month.strftime("%b 1, %Y")} for your current billing cycle.')

        plan = SubscriptionPlan.get_plan(plan_name)

        # For free tier, just update user
        if plan_name == SubscriptionTier.FREE:
            update_user(user_id, {'subscription_tier': SubscriptionTier.FREE})
            log_subscription_action(user_id, AuditAction.SUBSCRIPTION_DOWNGRADE, None, {'to': 'free'})
            return cls.get_current_subscription(user_id)

        # Calculate billing period
        now = datetime.now(timezone.utc)
        start_date = now.replace(day=1)  # First day of current month
        end_date = (start_date + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)  # Last day of month

        # Create subscription record
        subscription_data = {
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'plan_name': plan_name,
            'price': plan['price'],
            'currency': plan['currency'],
            'status': 'active',
            'start_date': start_date,
            'end_date': end_date,
            'features': plan['features'],
            'created_at': now,
            'updated_at': now
        }

        # Deactivate existing subscriptions
        get_subscriptions_collection().update_many(
            {'user_id': subscription_data['user_id'], 'status': 'active'},
            {'$set': {'status': 'cancelled', 'updated_at': now}}
        )

        # Insert new subscription
        sub_id = get_subscriptions_collection().insert_one(subscription_data).inserted_id

        # Update user's subscription tier
        update_user(user_id, {'subscription_tier': plan_name})

        # Generate invoice
        invoice = cls._create_invoice(
            user_id,
            sub_id,
            plan_name,
            plan['price'],
            plan['currency']
        )

        log_subscription_action(user_id, AuditAction.SUBSCRIPTION_UPGRADE, str(sub_id), {
            'plan': plan_name,
            'price': plan['price']
        })

        return {
            'subscription': cls.get_current_subscription(user_id)['subscription'],
            'invoice': invoice
        }

    @classmethod
    def _create_invoice(cls, user_id, subscription_id, plan_name, amount, currency):
        """
        Create an invoice for a subscription with complete data stored in MongoDB

        Args:
            user_id: The user's ID
            subscription_id: The subscription ID
            plan_name: The plan name
            amount: The base amount
            currency: The currency code

        Returns:
            dict: Created invoice with complete data
        """
        # Get subscription to get billing period
        subscription = get_subscriptions_collection().find_one({
            '_id': subscription_id
        })

        # Generate invoice number
        invoice_number = f"INV-{datetime.now(timezone.utc).strftime('%Y%m')}-{secrets.token_hex(4).upper()}"

        # Calculate tax (10% for example)
        tax_rate = Decimal('0.10')
        tax = round(Decimal(str(amount)) * tax_rate, 2)
        total = round(Decimal(str(amount)) + tax, 2)

        # Get user data
        user = get_user_by_id(user_id)

        # Calculate due date (15 days from invoice date)
        invoice_date = datetime.now(timezone.utc)
        due_date = invoice_date + timedelta(days=15)

        # Billing period
        billing_start = subscription.get('start_date')
        billing_end = subscription.get('end_date')

        # Complete invoice data stored in MongoDB
        invoice_data = {
            'invoice_number': invoice_number,
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'subscription_id': subscription_id,

            # Invoice details
            'amount': float(amount),
            'tax': float(tax),
            'total': float(total),
            'currency': currency,
            'status': 'paid',
            'payment_method': 'Credit Card',  # Can be updated based on actual payment
            'payment_date': invoice_date,
            'due_date': due_date,

            # Billing period
            'billing_period_start': billing_start,
            'billing_period_end': billing_end,

            # User details (snapshot at time of invoice)
            'user_details': {
                'name': f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip(),
                'email': getattr(user, 'email', ''),
                'first_name': getattr(user, 'first_name', ''),
                'last_name': getattr(user, 'last_name', ''),
                'address': getattr(user, 'address', {}),
                'phone': getattr(user, 'phone', '')
            },

            # Plan details
            'plan_details': {
                'name': plan_name.title(),
                'features': SubscriptionPlan.get_plan(plan_name)['features']
            },

            # Company details (stored with each invoice for historical accuracy)
            'company_details': {
                'name': 'RefactorAI',
                'legal_name': 'RefactorAI Private Limited',
                'address': {
                    'street': '123 Tech Park, Avinashi Road',
                    'city': 'Coimbatore',
                    'state': 'Tamil Nadu',
                    'zip': '641062',
                    'country': 'India'
                },
                'contact': {
                    'email': 'support@refactorai.com',
                    'phone': '+91 8489735823',
                    'website': 'https://refactorai.com'
                }
            },

            # Metadata
            'created_at': invoice_date,
            'updated_at': invoice_date,
            'pdf_generated': False
        }

        # Insert invoice
        inv_id = get_invoices_collection().insert_one(invoice_data).inserted_id

        # Generate and store PDF
        try:
            pdf_path = generate_invoice_pdf(invoice_data)
            # Update invoice with PDF path
            get_invoices_collection().update_one(
                {'_id': inv_id},
                {'$set': {'pdf_path': pdf_path, 'pdf_generated': True}}
            )
        except Exception as e:
            print(f"Failed to generate PDF: {str(e)}")

        return cls._invoice_to_dict(get_invoices_collection().find_one({'_id': inv_id}))

    @classmethod
    def get_invoices(cls, user_id, page=1, per_page=20):
        """
        Get invoices for a user with pagination

        Args:
            user_id: The user's ID
            page: Page number
            per_page: Items per page

        Returns:
            dict: { invoices: [...], total, page, pages }
        """
        collection = get_invoices_collection()
        query = {'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id}

        total = collection.count_documents(query)
        skip = (page - 1) * per_page

        cursor = collection.find(query).sort('created_at', -1).skip(skip).limit(per_page)
        invoices = [cls._invoice_to_dict(inv) for inv in cursor]

        return {
            'invoices': invoices,
            'total': total,
            'page': page,
            'pages': (total + per_page - 1) // per_page
        }

    @classmethod
    def get_invoice_pdf(cls, user_id, invoice_id):
        """
        Get invoice PDF by ID

        Args:
            user_id: The user's ID
            invoice_id: The invoice ID

        Returns:
            tuple: (pdf_content, filename) or raises error
        """
        invoice = get_invoices_collection().find_one({
            '_id': ObjectId(invoice_id) if isinstance(invoice_id, str) else invoice_id,
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id
        })

        if not invoice:
            raise NotFoundError('Invoice not found')

        if not invoice.get('pdf_path'):
            raise ValidationError('Invoice PDF not available')

        # Validate PDF path to prevent path injection attacks
        pdf_path = invoice['pdf_path']
        import os

        # Ensure path is within invoices directory
        invoices_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'invoices')
        abs_pdf_path = os.path.abspath(pdf_path)
        abs_invoices_dir = os.path.abspath(invoices_dir)

        if not abs_pdf_path.startswith(abs_invoices_dir):
            raise ValidationError('Invalid PDF path')

        # Ensure filename matches invoice number
        expected_filename = f"{invoice['invoice_number']}.pdf"
        actual_filename = os.path.basename(abs_pdf_path)
        if actual_filename != expected_filename:
            raise ValidationError('PDF filename does not match invoice')

        # Read PDF file
        try:
            with open(abs_pdf_path, 'rb') as f:
                pdf_content = f.read()
            return pdf_content, expected_filename
        except FileNotFoundError:
            raise ValidationError('Invoice PDF file not found')

    @classmethod
    def _invoice_to_dict(cls, invoice_doc):
        """Convert invoice document to dictionary"""
        return {
            'id': str(invoice_doc['_id']),
            'invoice_number': invoice_doc['invoice_number'],
            'amount': invoice_doc['amount'],
            'tax': invoice_doc['tax'],
            'total': invoice_doc['total'],
            'currency': invoice_doc['currency'],
            'status': invoice_doc['status'],
            'created_at': invoice_doc['created_at'].strftime("%d %b %Y, %I:%M %p UTC") if hasattr(invoice_doc['created_at'], 'strftime') else str(invoice_doc['created_at'])
        }

    @classmethod
    def check_quota(cls, user_id, quota_type='reviews'):
        """
        Check if user has remaining quota

        Args:
            user_id: The user's ID
            quota_type: 'reviews' or 'code_gen'

        Returns:
            dict: { has_quota: bool, remaining: int, limit: int }
        """
        user = get_user_by_id(user_id)
        if not user:
            return {'has_quota': False, 'remaining': 0, 'limit': 0}

        plan = SubscriptionPlan.get_plan(user.subscription_tier)
        limit = plan.get(f'{quota_type}_per_month', 0)
        used = user.usage_stats.get(f'{quota_type}_count' if quota_type == 'code_gen' else 'reviews_this_month', 0)

        remaining = max(0, limit - used)

        return {
            'has_quota': remaining > 0,
            'remaining': remaining,
            'limit': limit
        }

    @classmethod
    def increment_usage(cls, user_id, usage_type='review'):
        """
        Increment user's usage counter

        Args:
            user_id: The user's ID
            usage_type: 'review' or 'code_gen'
        """
        user = get_user_by_id(user_id)
        if not user:
            return

        usage_stats = user.usage_stats

        # Check for monthly reset using UTC
        now = datetime.now(timezone.utc)
        last_reset = usage_stats['last_reset']

        # If last_reset is not in current UTC month, reset counters
        if last_reset.month != now.month or last_reset.year != now.year:
            usage_stats['reviews_this_month'] = 0
            usage_stats['last_reset'] = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Increment counter
        if usage_type == 'review':
            usage_stats['reviews_this_month'] += 1
            usage_stats['reviews_count'] += 1
        elif usage_type == 'code_gen':
            usage_stats['code_gen_count'] += 1

        # Update user
        update_user(user_id, {'usage_stats': usage_stats})
