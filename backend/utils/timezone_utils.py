"""
Timezone utilities for the AI Code Reviewer application
Handles timezone conversions, particularly for IST (Indian Standard Time)
"""
from datetime import datetime
import pytz


def get_current_ist_time():
    """
    Get the current time in Indian Standard Time (IST)
    
    Returns:
        datetime: Current time in IST timezone
    """
    ist_timezone = pytz.timezone('Asia/Kolkata')
    utc_time = datetime.utcnow()
    ist_time = utc_time.replace(tzinfo=pytz.utc).astimezone(ist_timezone)
    return ist_time


def convert_utc_to_ist(utc_datetime):
    """
    Convert a UTC datetime to IST
    
    Args:
        utc_datetime (datetime): UTC datetime object
        
    Returns:
        datetime: Equivalent time in IST
    """
    ist_timezone = pytz.timezone('Asia/Kolkata')
    if utc_datetime.tzinfo is None:
        # Assume UTC if no timezone info
        utc_datetime = utc_datetime.replace(tzinfo=pytz.utc)
    return utc_datetime.astimezone(ist_timezone)


def format_ist_timestamp(ist_datetime=None):
    """
    Format a datetime in IST format for display
    
    Args:
        ist_datetime (datetime, optional): IST datetime object. If None, uses current time.
        
    Returns:
        str: Formatted timestamp string in IST
    """
    if ist_datetime is None:
        ist_datetime = get_current_ist_time()
    
    # Format as "DD MMM YYYY, HH:MM AM/PM IST"
    return ist_datetime.strftime("%d %b %Y, %I:%M %p IST")


def get_formatted_current_ist():
    """
    Get the current IST time formatted as a string
    
    Returns:
        str: Current time formatted as "DD MMM YYYY, HH:MM AM/PM IST"
    """
    return format_ist_timestamp(get_current_ist_time())