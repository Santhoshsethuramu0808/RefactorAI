"""
Subscription Routes - Subscription management and billing endpoints
As per flow.md specification
"""
from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity

from services.subscription_service import SubscriptionService, SubscriptionTier
from utils.audit_logger import log_subscription_action, AuditAction
from middleware.rate_limiter import rate_limit
from middleware.security import csrf_protected
import logging
from exceptions.service_exceptions import (
    ValidationError as ServiceValidationError,
    NotFoundError
)
from exceptions.validation_exceptions import (
    ValidationError,
    InvalidInputError,
    InvalidFormatError,
    LengthValidationError
)
from exceptions.base_exception import BaseAIReviewerException

subscription_bp = Blueprint('subscription_bp', __name__)


@subscription_bp.route('/current', methods=['GET'])
@jwt_required()
def get_current_subscription():
    """
    Get current subscription details
    GET /api/subscription/current
    Headers: Authorization: Bearer <access_token>

    Response: { subscription, plan_details, usage }
    """
    try:
        current_user_id = get_jwt_identity()

        result = SubscriptionService.get_current_subscription(current_user_id)

        logging.debug(f"Subscription success: {result}")
        return jsonify(result), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to fetch subscription'}), 500


@subscription_bp.route('/upgrade', methods=['POST'])
@jwt_required()
def upgrade_subscription():
    """
    Upgrade or change subscription plan
    POST /api/subscription/upgrade
    Headers: Authorization: Bearer <access_token>
    Body: { plan_name }

    Response: { subscription, invoice }
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()

        plan_name = data.get('plan_name')

        if not plan_name:
            return jsonify({'error': 'plan_name is required'}), 400

        if plan_name not in [SubscriptionTier.FREE, SubscriptionTier.PRO, SubscriptionTier.PREMIUM]:
            return jsonify({'error': 'Invalid plan name'}), 400

        result = SubscriptionService.upgrade_subscription(current_user_id, plan_name)

        logging.debug(f"Subscription success: {result}")
        return jsonify(result), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to upgrade subscription'}), 500


@subscription_bp.route('/invoices', methods=['GET'])
@jwt_required()
def get_invoices():
    """
    Get user's invoices with pagination
    GET /api/subscription/invoices?page=1&per_page=20
    Headers: Authorization: Bearer <access_token>

    Response: { invoices: [...], total, page, pages }
    """
    try:
        current_user_id = get_jwt_identity()

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        # Validate pagination parameters
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20

        result = SubscriptionService.get_invoices(current_user_id, page, per_page)

        logging.debug(f"Subscription success: {result}")
        return jsonify(result), 200

    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to fetch invoices'}), 500


@subscription_bp.route('/invoices/<invoice_id>/pdf', methods=['GET'])
@jwt_required()
def get_invoice_pdf(invoice_id):
    """
    Download invoice PDF
    GET /api/subscription/invoices/:id/pdf
    Headers: Authorization: Bearer <access_token>

    Response: PDF file
    """
    try:
        current_user_id = get_jwt_identity()

        pdf_content, filename = SubscriptionService.get_invoice_pdf(current_user_id, invoice_id)

        # Fix: Use send_file with BytesIO for in-memory PDF content
        from io import BytesIO

        pdf_buffer = BytesIO(pdf_content)
        pdf_buffer.seek(0)

        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/pdf'
        )

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to fetch invoice PDF'}), 500


@subscription_bp.route('/quota', methods=['GET'])
@jwt_required()
def check_quota():
    """
    Check user's remaining quota
    GET /api/subscription/quota?type=reviews
    Headers: Authorization: Bearer <access_token>

    Response: { has_quota, remaining, limit }
    """
    try:
        current_user_id = get_jwt_identity()
        quota_type = request.args.get('type', 'reviews')

        if quota_type not in ['reviews', 'code_gen']:
            quota_type = 'reviews'

        result = SubscriptionService.check_quota(current_user_id, quota_type)

        logging.debug(f"Subscription success: {result}")
        return jsonify(result), 200

    except Exception as e:
        return jsonify({'error': 'Failed to check quota'}), 500


@subscription_bp.route('/plans', methods=['GET'])
@rate_limit(max_per_hour=20)
def get_plans():
    """
    Get all available subscription plans
    GET /api/subscription/plans

    Response: { plans: {...} }
    """
    try:
        from services.subscription_service import SubscriptionPlan

        plans = {}
        for tier, details in SubscriptionPlan.PLANS.items():
            plans[tier] = {
                'name': details['name'],
                'price': details['price'],
                'currency': details['currency'],
                'reviews_per_month': details['reviews_per_month'],
                'code_gen_per_month': details['code_gen_per_month'],
                'features': details['features']
            }

        return jsonify({'plans': plans}), 200

    except Exception as e:
        return jsonify({'error': 'Failed to fetch plans'}), 500


# ============================================
# Stripe Webhook Endpoint (flow.md v1.3.0)
# ============================================

@subscription_bp.route('/mock-checkout', methods=['POST'])
@jwt_required()
def mock_checkout():
    """
    Dummy payment endpoint — simulates a successful subscription upgrade
    without requiring real Stripe credentials.

    POST /api/subscription/mock-checkout
    Body: { tier: "pro" | "premium" }

    Use this in development/demo environments.
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json() or {}
        tier = data.get('tier', '').lower()

        if tier not in ('pro', 'premium'):
            return jsonify({'error': 'tier must be "pro" or "premium"'}), 400

        # Upgrade the subscription directly (no payment processing)
        result = SubscriptionService.upgrade_subscription(current_user_id, tier)

        # In-app upgrade confirmation (best-effort)
        try:
            from utils.notifications import store_user_notification
            old_tier = result.get('previous_tier', 'free')
            store_user_notification(
                user_id=str(current_user_id),
                title="Subscription Upgraded",
                message=f"Your plan has been upgraded from {old_tier.title()} to {tier.title()}. Enjoy your new features!",
                notification_type="subscription_upgraded",
            )
        except Exception:
            pass

        log_subscription_action(current_user_id, AuditAction.SUBSCRIPTION_UPGRADE, True, {
            'tier': tier, 'method': 'mock_payment'
        })

        return jsonify({
            'success': True,
            'tier': tier,
            'message': f'Successfully upgraded to {tier.title()} (mock payment)',
            'subscription': result.get('subscription'),
            'mock_payment': True,
        }), 200

    except Exception as e:
        logging.exception(f"mock_checkout error: {e}")
        return jsonify({'error': str(e)}), 500


@subscription_bp.route('/webhook/stripe', methods=['POST'])
def stripe_webhook():
    """
    Handle Stripe webhook events (flow.md v1.3.0 specification)

    POST /api/subscription/webhook/stripe
    Headers: Stripe-Signature

    Features:
    - Signature verification (prevents webhook spoofing)
    - Idempotency checks (prevents duplicate invoices)
    - Payment reference tracking
    - Transaction safety

    Events handled:
    - checkout.session.completed
    - invoice.paid
    - invoice.payment_failed
    - customer.subscription.updated
    - customer.subscription.deleted
    """
    from services.stripe_webhook_service import stripe_webhook_service

    try:
        # Get raw payload for signature verification
        payload = request.data
        signature = request.headers.get('Stripe-Signature')

        # Verify signature
        stripe_webhook_service.verify_webhook_signature(payload, signature)

        # Parse event
        import json
        event_data = json.loads(payload)

        # Handle event
        result = stripe_webhook_service.handle_webhook_event(event_data)

        logging.debug(f"Subscription success: {result}")
        return jsonify(result), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Webhook processing failed: {str(e)}'}), 500


@subscription_bp.route('/checkout/create', methods=['POST'])
@jwt_required()
@csrf_protected
def create_checkout_session():
    """
    Create Stripe checkout session for subscription upgrade.

    POST /api/subscription/checkout/create
    Body: { tier: "pro" | "premium" }

    When STRIPE_SECRET_KEY is not set (demo / dev mode) the upgrade is
    applied directly and { success, demo_mode } is returned — no Stripe
    redirect needed and no second API call required from the frontend.
    """
    from services.stripe_webhook_service import stripe_webhook_service

    try:
        current_user_id = get_jwt_identity()
        data = request.get_json() or {}

        tier = (data.get('tier') or '').lower()
        if not tier:
            return jsonify({'error': 'tier is required'}), 400
        if tier not in ('pro', 'premium'):
            return jsonify({'error': 'Invalid tier. Must be "pro" or "premium"'}), 400

        result = stripe_webhook_service.create_checkout_session(current_user_id, tier)

        # ── Demo / development mode ──────────────────────────────────────
        # Stripe is not configured — upgrade the user directly so the demo
        # works end-to-end without any Stripe credentials or second call.
        if result.get('development_mode'):
            upgrade_result = SubscriptionService.upgrade_subscription(current_user_id, tier)

            # Best-effort in-app notification
            try:
                from utils.notifications import store_user_notification
                old_tier = upgrade_result.get('previous_tier', 'free')
                store_user_notification(
                    user_id=str(current_user_id),
                    title='Subscription Upgraded (Demo)',
                    message=f'Your plan was upgraded from {old_tier.title()} to {tier.title()}. (Demo mode — no payment processed)',
                    notification_type='subscription_upgraded',
                )
            except Exception:
                pass

            log_subscription_action(current_user_id, AuditAction.SUBSCRIPTION_UPGRADE, True,
                                    {'tier': tier, 'method': 'demo'})

            return jsonify({
                'success': True,
                'demo_mode': True,
                'tier': tier,
                'message': f'Upgraded to {tier.title()} (demo — no payment processed)',
                'subscription': upgrade_result.get('subscription'),
            }), 200

        # ── Real Stripe checkout ─────────────────────────────────────────
        return jsonify(result), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        logging.exception('Unhandled error in create_checkout_session')
        return jsonify({'error': f'Failed to create checkout session: {str(e)}'}), 500
