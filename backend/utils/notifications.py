"""
Notification utilities for sending email and other notifications
"""
import os
from datetime import datetime
from utils.mongodb_utils import get_user_by_id
from utils.mongodb_utils import logs_collection
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_ticket_resolved_notification(ticket_id, ticket_title, user_id):
    """
    Send a notification to the user when their ticket is resolved
    """
    # Get user information
    user = get_user_by_id(user_id)
    if not user:
        print(f"Could not find user with ID {user_id} for ticket {ticket_id} notification")
        return False

    user_email = user.email
    if not user_email:
        print(f"No email found for user ID {user_id}")
        return False

    # Log the notification attempt
    log_notification_attempt(ticket_id, user_id, 'ticket_resolved', user_email)

    # Create the notification message
    subject = f"Your ticket '{ticket_title}' has been resolved"
    email_message = f"""
    Hello,

    Your ticket '{ticket_title}' has been marked as resolved by an administrator.

    If you have any further questions or concerns, please feel free to contact us.

    Best regards,
    AI Code Reviewer Team
    """

    # Store the notification in the database for frontend display
    notification_sent = store_user_notification(
        user_id=user_id,
        title="Ticket Resolved",
        message=f"Your ticket '{ticket_title}' has been marked as resolved by an administrator.",
        notification_type="ticket_resolved",
        related_id=ticket_id
    )

    print(f"NOTIFICATION: Ticket '{ticket_title}' has been resolved.")
    print(f"Notification stored for user: {user_email}")

    # In a real implementation, we would send the actual email here
    # For now, we'll just return True to indicate the notification was prepared
    try:
        # Check if email settings are configured
        smtp_server = os.getenv('SMTP_SERVER')
        smtp_port = os.getenv('SMTP_PORT', 587)
        smtp_username = os.getenv('SMTP_USERNAME')
        smtp_password = os.getenv('SMTP_PASSWORD')
        from_email = os.getenv('FROM_EMAIL', smtp_username)

        if smtp_server and smtp_username and smtp_password and from_email:
            # Send actual email
            send_email(user_email, subject, email_message, from_email, smtp_server, smtp_port, smtp_username, smtp_password)
            log_notification_success(ticket_id, user_id, 'ticket_resolved', user_email)
            return True
        else:
            # Email settings not configured, just log the attempt
            print("Email settings not configured, notification only stored in database")
            return notification_sent
    except Exception as e:
        print(f"Error sending notification email: {str(e)}")
        log_notification_failure(ticket_id, user_id, 'ticket_resolved', user_email, str(e))
        return notification_sent


def store_user_notification(user_id, title, message, notification_type, related_id=None):
    """
    Store a notification in the database for the user to see on the frontend
    """
    from utils.mongodb_utils import notifications_collection
    from datetime import datetime

    notification = {
        'user_id': user_id,
        'title': title,
        'message': message,
        'type': notification_type,
        'related_id': related_id,
        'read': False,
        'created_at': datetime.utcnow(),
        'expires_at': datetime.utcnow().replace(hour=23, minute=59, second=59, microsecond=999999)  # Expires at end of day
    }

    try:
        result = notifications_collection.insert_one(notification)
        return True
    except Exception as e:
        print(f"Error storing notification in database: {str(e)}")
        return False


def get_user_notifications(user_id):
    """
    Get all notifications for a specific user
    """
    from utils.mongodb_utils import notifications_collection
    from datetime import datetime

    try:
        # Get all notifications for the user that haven't expired and are not too old
        cutoff_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)  # Beginning of today
        notifications = list(notifications_collection.find({
            'user_id': user_id,
            'created_at': {'$gte': cutoff_date},
            '$or': [
                {'expires_at': {'$exists': False}},
                {'expires_at': {'$gte': datetime.utcnow()}}
            ]
        }).sort('created_at', -1))

        return notifications
    except Exception as e:
        print(f"Error retrieving notifications from database: {str(e)}")
        return []


def mark_notification_as_read(notification_id):
    """
    Mark a specific notification as read
    """
    from utils.mongodb_utils import notifications_collection
    from datetime import datetime

    try:
        result = notifications_collection.update_one(
            {'_id': notification_id},
            {'$set': {'read': True, 'read_at': datetime.utcnow()}}
        )
        return result.modified_count > 0
    except Exception as e:
        print(f"Error marking notification as read: {str(e)}")
        return False


def mark_all_notifications_as_read(user_id):
    """
    Mark all notifications for a user as read
    """
    from utils.mongodb_utils import notifications_collection
    from datetime import datetime

    try:
        result = notifications_collection.update_many(
            {'user_id': user_id, 'read': False},
            {'$set': {'read': True, 'read_at': datetime.utcnow()}}
        )
        return result.modified_count
    except Exception as e:
        print(f"Error marking all notifications as read: {str(e)}")
        return 0


def send_email(to_email, subject, body, from_email=None, smtp_server=None, smtp_port=None, smtp_username=None, smtp_password=None):
    """
    Send an email using SMTP settings
    """
    if not from_email:
        from_email = os.getenv('FROM_EMAIL')
    if not smtp_server:
        smtp_server = os.getenv('SMTP_SERVER')
    if not smtp_port:
        smtp_port = int(os.getenv('SMTP_PORT', 587))
    if not smtp_username:
        smtp_username = os.getenv('SMTP_USERNAME')
    if not smtp_password:
        smtp_password = os.getenv('SMTP_PASSWORD')
    
    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = to_email
    msg['Subject'] = subject
    
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_username, smtp_password)
        text = msg.as_string()
        server.sendmail(from_email, to_email, text)
        server.quit()
        return True
    except Exception as e:
        print(f"Failed to send email: {str(e)}")
        return False


def log_notification_attempt(ticket_id, user_id, notification_type, recipient):
    """
    Log notification attempt to the database
    """
    log_entry = {
        'type': 'notification',
        'notification_type': notification_type,
        'ticket_id': ticket_id,
        'user_id': user_id,
        'recipient': recipient,
        'status': 'attempted',
        'timestamp': datetime.utcnow()
    }
    logs_collection.insert_one(log_entry)


def log_notification_success(ticket_id, user_id, notification_type, recipient):
    """
    Log successful notification to the database
    """
    log_entry = {
        'type': 'notification',
        'notification_type': notification_type,
        'ticket_id': ticket_id,
        'user_id': user_id,
        'recipient': recipient,
        'status': 'sent',
        'timestamp': datetime.utcnow()
    }
    logs_collection.insert_one(log_entry)


def log_notification_failure(ticket_id, user_id, notification_type, recipient, error_message):
    """
    Log failed notification to the database
    """
    log_entry = {
        'type': 'notification',
        'notification_type': notification_type,
        'ticket_id': ticket_id,
        'user_id': user_id,
        'recipient': recipient,
        'status': 'failed',
        'error': error_message,
        'timestamp': datetime.utcnow()
    }
    logs_collection.insert_one(log_entry)