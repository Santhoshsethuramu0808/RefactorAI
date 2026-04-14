"""
Email Service - Transactional email sending
As per flow.md Phase 8 (deferred) and Phase 10 completion

Supports:
- Password reset emails
- Welcome emails
- Subscription invoices
- Password change confirmations
- HTML and plain text emails
- Template system
"""
import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from typing import Optional, List, Dict, Any
from datetime import datetime
import ssl


# ============================================
# Email Configuration
# ============================================

class EmailConfig:
    """Email configuration from environment variables"""

    SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USER = os.getenv('SMTP_USER', '')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
    SMTP_USE_TLS = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'

    FROM_EMAIL = os.getenv('FROM_EMAIL', 'noreply@refactorai.com')
    FROM_NAME = os.getenv('FROM_NAME', 'ReFactorAI')

    BASE_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')


# ============================================
# Email Templates
# ============================================

class EmailTemplates:
    """HTML email templates"""

    @staticmethod
    def _base_template(content: str, subject: str) -> str:
        """Base email template with styling"""
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{subject}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f4f4f4;
            margin: 0;
            padding: 20px;
        }}
        .container {{
            max-width: 600px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            color: white;
            margin: 0;
            font-size: 24px;
            font-weight: 600;
        }}
        .content {{
            padding: 30px;
        }}
        .button {{
            display: inline-block;
            padding: 12px 24px;
            background: #6366f1;
            color: white;
            text-decoration: none;
            border-radius: 6px;
            font-weight: 600;
            margin: 20px 0;
        }}
        .button:hover {{
            background: #4f46e5;
        }}
        .footer {{
            background: #f7fafc;
            padding: 20px;
            text-align: center;
            font-size: 12px;
            color: #718096;
        }}
        .footer a {{
            color: #6366f1;
            text-decoration: none;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>ReFactorAI</h1>
        </div>
        <div class="content">
            {content}
        </div>
        <div class="footer">
            <p>&copy; {datetime.now().year} ReFactorAI. All rights reserved.</p>
            <p>
                <a href="{EmailConfig.BASE_URL}">Visit ReFactorAI</a> •
                <a href="{EmailConfig.BASE_URL}/unsubscribe">Unsubscribe</a>
            </p>
        </div>
    </div>
</body>
</html>
        """

    @staticmethod
    def password_reset(reset_link: str, user_name: str = None) -> str:
        """Password reset email template"""
        greeting = f"Hi {user_name}," if user_name else "Hello,"
        content = f"""
            <p>{greeting}</p>
            <p>We received a request to reset your password for your ReFactorAI account.</p>
            <p>Click the button below to reset your password:</p>
            <p><a href="{reset_link}" class="button">Reset Password</a></p>
            <p>Or copy and paste this link into your browser:</p>
            <p style="word-break: break-all; color: #6366f1;">{reset_link}</p>
            <p><strong>This link will expire in 1 hour.</strong></p>
            <p>If you didn't request a password reset, you can safely ignore this email.</p>
        """
        return EmailTemplates._base_template(content, "Reset Your Password")

    @staticmethod
    def welcome(user_name: str = None) -> str:
        """Welcome email template"""
        greeting = f"{user_name}," if user_name else "there,"
        content = f"""
            <p>Welcome to ReFactorAI, {greeting}!</p>
            <p>We're excited to have you on board. ReFactorAI helps you write better code by catching bugs, security vulnerabilities, and performance issues before they reach production.</p>
            <p>Here's what you can do:</p>
            <ul>
                <li>🔍 Submit code for AI-powered review</li>
                <li>📊 Track your code quality over time</li>
                <li>🐛 Report and track bugs</li>
                <li>👥 Collaborate with your team</li>
            </ul>
            <p><a href="{EmailConfig.BASE_URL}" class="button">Get Started</a></p>
            <p>If you have any questions, feel free to reach out to our support team.</p>
        """
        return EmailTemplates._base_template(content, "Welcome to ReFactorAI!")

    @staticmethod
    def password_change_confirmation(user_name: str = None) -> str:
        """Password change confirmation template"""
        greeting = f"Hi {user_name}," if user_name else "Hello,"
        content = f"""
            <p>{greeting}</p>
            <p>This email confirms that your password was successfully changed for your ReFactorAI account.</p>
            <p>If you didn't make this change, please contact our support team immediately.</p>
            <p><a href="{EmailConfig.BASE_URL}" class="button">Go to ReFactorAI</a></p>
        """
        return EmailTemplates._base_template(content, "Password Changed Successfully")

    @staticmethod
    def subscription_invoice(
        plan_name: str,
        amount: str,
        invoice_url: str,
        billing_period: str,
        user_name: str = None
    ) -> str:
        """Subscription invoice template"""
        greeting = f"Hi {user_name}," if user_name else "Hello,"
        content = f"""
            <p>{greeting}</p>
            <p>Your invoice for the <strong>{plan_name.title()} plan</strong> is now available.</p>
            <div style="background: #f7fafc; padding: 20px; border-radius: 6px; margin: 20px 0;">
                <p style="margin: 0;"><strong>Amount:</strong> {amount}</p>
                <p style="margin: 10px 0 0 0;"><strong>Period:</strong> {billing_period}</p>
            </div>
            <p><a href="{invoice_url}" class="button">View Invoice</a></p>
            <p>Thank you for being a valued ReFactorAI customer!</p>
        """
        return EmailTemplates._base_template(content, f"Invoice for {plan_name.title()} Plan")

    @staticmethod
    def subscription_upgraded(
        old_plan: str,
        new_plan: str,
        user_name: str = None
    ) -> str:
        """Subscription upgrade confirmation template"""
        greeting = f"Hi {user_name}," if user_name else "Hello,"
        content = f"""
            <p>{greeting}</p>
            <p>Great news! Your subscription has been successfully upgraded.</p>
            <div style="background: #f0fdf4; padding: 20px; border-radius: 6px; margin: 20px 0; border-left: 4px solid #22c55e;">
                <p style="margin: 0;"><strong>From:</strong> {old_plan.title()}</p>
                <p style="margin: 10px 0 0 0;"><strong>To:</strong> {new_plan.title()}</p>
            </div>
            <p>You now have access to all the benefits of your new plan. Enjoy!</p>
            <p><a href="{EmailConfig.BASE_URL}/dashboard" class="button">Go to Dashboard</a></p>
        """
        return EmailTemplates._base_template(content, "Subscription Upgraded!")

    @staticmethod
    def review_ready(review_id: str, language: str, score: int, user_name: str = None) -> str:
        """Review completion notification template"""
        greeting = f"Hi {user_name}," if user_name else "Hello,"
        score_color = '#22c55e' if score >= 80 else '#f59e0b' if score >= 60 else '#ef4444'
        review_url = f"{EmailConfig.BASE_URL}/review/{review_id}"
        content = f"""
            <p>{greeting}</p>
            <p>Your code review is complete! Here's a quick summary:</p>
            <div style="background: #f7fafc; padding: 20px; border-radius: 6px; margin: 20px 0; text-align: center;">
                <div style="font-size: 48px; font-weight: 700; color: {score_color};">{score}</div>
                <div style="color: #718096;">Overall Quality Score</div>
                <div style="font-size: 0.85rem; color: #a0aec0; margin-top: 4px;">Language: {language.upper()}</div>
            </div>
            <p><a href="{review_url}" class="button">View Full Review</a></p>
            <p>Keep improving your code quality with ReFactorAI!</p>
        """
        return EmailTemplates._base_template(content, "Your Code Review is Ready!")

    @staticmethod
    def account_locked(lockout_until, user_name: str = None) -> str:
        """Account locked notification template"""
        greeting = f"Hi {user_name}," if user_name else "Hello,"
        from datetime import timezone
        if lockout_until.tzinfo is None:
            lockout_until = lockout_until.replace(tzinfo=timezone.utc)
        until_str = lockout_until.strftime("%H:%M UTC")
        content = f"""
            <p>{greeting}</p>
            <p>Your ReFactorAI account has been <strong>temporarily locked</strong> due to multiple failed login attempts.</p>
            <div style="background: #fff5f5; padding: 20px; border-radius: 6px; margin: 20px 0; border-left: 4px solid #ef4444;">
                <p style="margin: 0; color: #c53030;">Your account will automatically unlock at <strong>{until_str}</strong> (15 minutes).</p>
            </div>
            <p>If this wasn't you, please reset your password immediately.</p>
            <p><a href="{EmailConfig.BASE_URL}/forgot-password" class="button">Reset My Password</a></p>
        """
        return EmailTemplates._base_template(content, "Account Temporarily Locked")

    @staticmethod
    def quota_warning(quota_used: int, quota_limit: int, reset_date: str, user_name: str = None) -> str:
        """Quota warning email template"""
        greeting = f"Hi {user_name}," if user_name else "Hello,"
        percentage = int((quota_used / quota_limit) * 100)
        content = f"""
            <p>{greeting}</p>
            <p>You've used <strong>{quota_used} out of {quota_limit}</strong> code reviews for this billing period ({percentage}%).</p>
            <div style="background: #fef3c7; padding: 20px; border-radius: 6px; margin: 20px 0; border-left: 4px solid #f59e0b;">
                <p style="margin: 0;">Your quota will reset on <strong>{reset_date}</strong></p>
            </div>
            <p>Need more reviews? Consider upgrading to Pro or Premium for unlimited access.</p>
            <p><a href="{EmailConfig.BASE_URL}/subscription" class="button">View Plans</a></p>
        """
        return EmailTemplates._base_template(content, f"{percentage}% of Your Quota Used")


# ============================================
# Email Service
# ============================================

class EmailService:
    """Email sending service with template support"""

    def __init__(self):
        self.smtp_host = EmailConfig.SMTP_HOST
        self.smtp_port = EmailConfig.SMTP_PORT
        self.smtp_user = EmailConfig.SMTP_USER
        self.smtp_password = EmailConfig.SMTP_PASSWORD
        self.use_tls = EmailConfig.SMTP_USE_TLS
        self.from_email = EmailConfig.FROM_EMAIL
        self.from_name = EmailConfig.FROM_NAME

        # Gmail often rejects spoofed "From" addresses that don't match the authenticated account.
        if (
            self.smtp_host.lower().endswith('gmail.com')
            and self.smtp_user
            and self.from_email
            and self.from_email.lower() != self.smtp_user.lower()
        ):
            logging.warning(
                f"FROM_EMAIL ({self.from_email}) differs from SMTP_USER for Gmail; "
                f"using SMTP_USER as sender for reliable delivery."
            )
            self.from_email = self.smtp_user

    def _create_smtp_connection(self):
        """Create and return SMTP connection"""
        if self.use_tls:
            context = ssl.create_default_context()
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls(context=context)
        else:
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)

        if self.smtp_user and self.smtp_password:
            server.login(self.smtp_user, self.smtp_password)

        return server

    def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str = None,
        reply_to: str = None
    ) -> bool:
        """
        Send an email

        Args:
            to_email: Recipient email address
            subject: Email subject
            html_content: HTML email content
            text_content: Plain text fallback (optional)
            reply_to: Reply-to address (optional)

        Returns:
            True if email was sent successfully
        """
        if not self.smtp_user or not self.smtp_password:
            logging.warning(f"SMTP credentials not configured. Email not sent. to={to_email}, subject={subject}")
            return False

        try:
            # Create message
            message = MIMEMultipart('alternative')
            message['Subject'] = subject
            message['From'] = f"{self.from_name} <{self.from_email}>"
            message['To'] = to_email

            if reply_to:
                message['Reply-To'] = reply_to

            # Add plain text version
            if text_content:
                part = MIMEText(text_content, 'plain', 'utf-8')
                message.attach(part)

            # Add HTML version
            part = MIMEText(html_content, 'html', 'utf-8')
            message.attach(part)

            # Send email
            with self._create_smtp_connection() as server:
                server.send_message(message)

            logging.info(f"Email sent successfully to={to_email}, subject={subject}")
            return True

        except smtplib.SMTPAuthenticationError:
            logging.warning(
                "Email not sent: Gmail SMTP authentication failed. "
                "Use an App Password (not your Google account password). "
                "Go to myaccount.google.com > Security > App Passwords to create one, "
                "then set SMTP_PASSWORD in .env."
            )
            return False
        except Exception as e:
            logging.warning(f"Email not sent to={to_email}: {str(e)}")
            return False

    def send_password_reset(
        self,
        to_email: str,
        reset_token: str,
        user_name: str = None
    ) -> bool:
        """
        Send password reset email

        Args:
            to_email: Recipient email address
            reset_token: Password reset token
            user_name: Optional user name for personalization

        Returns:
            True if email was sent successfully
        """
        reset_link = f"{EmailConfig.BASE_URL}/reset-password?token={reset_token}"
        subject = "Reset Your ReFactorAI Password"
        html_content = EmailTemplates.password_reset(reset_link, user_name)
        text_content = f"""
Hello {user_name or 'there'},

We received a request to reset your password. Click the link below to reset it:

{reset_link}

This link will expire in 1 hour.

If you didn't request a password reset, you can safely ignore this email.
        """.strip()

        return self.send_email(to_email, subject, html_content, text_content)

    def send_welcome_email(self, to_email: str, user_name: str = None) -> bool:
        """
        Send welcome email to new users

        Args:
            to_email: Recipient email address
            user_name: Optional user name for personalization

        Returns:
            True if email was sent successfully
        """
        subject = "Welcome to ReFactorAI!"
        html_content = EmailTemplates.welcome(user_name)
        text_content = f"""
Welcome to ReFactorAI, {user_name or 'there'}!

We're excited to have you on board. ReFactorAI helps you write better code.

Get started here: {EmailConfig.BASE_URL}

If you have any questions, feel free to reach out.
        """.strip()

        return self.send_email(to_email, subject, html_content, text_content)

    def send_password_change_confirmation(
        self,
        to_email: str,
        user_name: str = None
    ) -> bool:
        """
        Send password change confirmation

        Args:
            to_email: Recipient email address
            user_name: Optional user name for personalization

        Returns:
            True if email was sent successfully
        """
        subject = "Your Password Was Changed"
        html_content = EmailTemplates.password_change_confirmation(user_name)
        text_content = f"""
Hello {user_name or 'there'},

This email confirms that your password was successfully changed.

If you didn't make this change, please contact support immediately.
        """.strip()

        return self.send_email(to_email, subject, html_content, text_content)

    def send_subscription_invoice(
        self,
        to_email: str,
        plan_name: str,
        amount: str,
        invoice_id: str,
        billing_period: str,
        user_name: str = None
    ) -> bool:
        """
        Send subscription invoice email

        Args:
            to_email: Recipient email address
            plan_name: Name of the subscription plan
            amount: Invoice amount (e.g., "$29.00")
            invoice_id: Invoice ID
            billing_period: Billing period (e.g., "March 2026")
            user_name: Optional user name for personalization

        Returns:
            True if email was sent successfully
        """
        invoice_url = f"{EmailConfig.BASE_URL}/subscription/invoices/{invoice_id}"
        subject = f"Invoice for {plan_name.title()} Plan"
        html_content = EmailTemplates.subscription_invoice(
            plan_name, amount, invoice_url, billing_period, user_name
        )
        text_content = f"""
Hello {user_name or 'there'},

Your invoice for the {plan_name} plan is now available.

Amount: {amount}
Period: {billing_period}

View your invoice here: {invoice_url}

Thank you for being a valued ReFactorAI customer!
        """.strip()

        return self.send_email(to_email, subject, html_content, text_content)

    def send_review_ready(
        self,
        to_email: str,
        review_id: str,
        language: str,
        score: int,
        user_name: str = None,
    ) -> bool:
        subject = "Your Code Review is Ready!"
        html_content = EmailTemplates.review_ready(review_id, language, score, user_name)
        text_content = (
            f"Hello {user_name or 'there'},\n\n"
            f"Your {language.upper()} code review is complete. Overall score: {score}/100.\n\n"
            f"View it here: {EmailConfig.BASE_URL}/review/{review_id}"
        )
        return self.send_email(to_email, subject, html_content, text_content)

    def send_account_locked(
        self,
        to_email: str,
        user_name: str = None,
        lockout_until=None,
    ) -> bool:
        subject = "Account Temporarily Locked — ReFactorAI"
        html_content = EmailTemplates.account_locked(lockout_until, user_name)
        text_content = (
            f"Hello {user_name or 'there'},\n\n"
            "Your account has been temporarily locked due to multiple failed login attempts.\n"
            "It will unlock automatically in 15 minutes.\n\n"
            f"If this wasn't you, reset your password: {EmailConfig.BASE_URL}/forgot-password"
        )
        return self.send_email(to_email, subject, html_content, text_content)

    def send_subscription_upgraded(
        self,
        to_email: str,
        old_plan: str,
        new_plan: str,
        user_name: str = None
    ) -> bool:
        """
        Send subscription upgrade confirmation

        Args:
            to_email: Recipient email address
            old_plan: Previous plan name
            new_plan: New plan name
            user_name: Optional user name for personalization

        Returns:
            True if email was sent successfully
        """
        subject = "Subscription Upgraded!"
        html_content = EmailTemplates.subscription_upgraded(old_plan, new_plan, user_name)
        text_content = f"""
Hello {user_name or 'there'},

Great news! Your subscription has been upgraded.

From: {old_plan}
To: {new_plan}

You now have access to all benefits of your new plan.

Enjoy!
        """.strip()

        return self.send_email(to_email, subject, html_content, text_content)

    def send_quota_warning(
        self,
        to_email: str,
        quota_used: int,
        quota_limit: int,
        reset_date: str,
        user_name: str = None
    ) -> bool:
        """
        Send quota warning email

        Args:
            to_email: Recipient email address
            quota_used: Number of reviews used
            quota_limit: Total reviews allowed
            reset_date: Date when quota resets
            user_name: Optional user name for personalization

        Returns:
            True if email was sent successfully
        """
        percentage = int((quota_used / quota_limit) * 100)
        subject = f"{percentage}% of Your Quota Used"
        html_content = EmailTemplates.quota_warning(
            quota_used, quota_limit, reset_date, user_name
        )
        text_content = f"""
Hello {user_name or 'there'},

You've used {quota_used} out of {quota_limit} code reviews for this billing period ({percentage}%).

Your quota will reset on {reset_date}.

Need more reviews? Consider upgrading to Pro or Premium.

View plans: {EmailConfig.BASE_URL}/subscription
        """.strip()

        return self.send_email(to_email, subject, html_content, text_content)


# ============================================
# Global Instance
# ============================================

_email_service = None


def get_email_service() -> EmailService:
    """Get or create the global email service instance"""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service


# ============================================
# Convenience Functions
# ============================================

def send_password_reset_email(to_email: str, reset_token: str, user_name: str = None) -> bool:
    """Convenience function to send password reset email"""
    return get_email_service().send_password_reset(to_email, reset_token, user_name)


def send_welcome_email(to_email: str, user_name: str = None) -> bool:
    """Convenience function to send welcome email"""
    return get_email_service().send_welcome_email(to_email, user_name)


def send_password_change_confirmation_email(to_email: str, user_name: str = None) -> bool:
    """Convenience function to send password change confirmation"""
    return get_email_service().send_password_change_confirmation(to_email, user_name)


def send_subscription_invoice_email(
    to_email: str,
    plan_name: str,
    amount: str,
    invoice_id: str,
    billing_period: str,
    user_name: str = None
) -> bool:
    """Convenience function to send subscription invoice email"""
    return get_email_service().send_subscription_invoice(
        to_email, plan_name, amount, invoice_id, billing_period, user_name
    )


def send_subscription_upgraded_email(
    to_email: str,
    old_plan: str,
    new_plan: str,
    user_name: str = None
) -> bool:
    """Convenience function to send subscription upgrade email"""
    return get_email_service().send_subscription_upgraded(
        to_email, old_plan, new_plan, user_name
    )


def send_quota_warning_email(
    to_email: str,
    quota_used: int,
    quota_limit: int,
    reset_date: str,
    user_name: str = None
) -> bool:
    """Convenience function to send quota warning email"""
    return get_email_service().send_quota_warning(
        to_email, quota_used, quota_limit, reset_date, user_name
    )
