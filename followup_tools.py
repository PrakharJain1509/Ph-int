"""
Mock follow-up tools for email and callback scheduling.
"""
from datetime import datetime, timedelta
from typing import Optional


def send_email_followup(pharmacy_name: str, email_content: str) -> bool:
    """
    Mock function to send email follow-up.
    
    Args:
        pharmacy_name: Name of the pharmacy
        email_content: Content of the email
        
    Returns:
        bool: True if successful (always True for mock)
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[EMAIL FOLLOW-UP - {timestamp}]")
    print(f"To: {pharmacy_name}")
    print(f"Subject: Follow-up from Pharmesol")
    print(f"Content: {email_content}")
    print("[Email sent successfully (MOCK)]\n")
    return True


def schedule_callback(pharmacy_name: str, phone_number: str, 
                      callback_date: Optional[datetime] = None) -> bool:
    """
    Mock function to schedule a callback.
    
    Args:
        pharmacy_name: Name of the pharmacy
        phone_number: Phone number to call back
        callback_date: Optional datetime for callback (defaults to next business day)
        
    Returns:
        bool: True if successful (always True for mock)
    """
    if callback_date is None:
        # Default to next business day at 10 AM
        callback_date = datetime.now() + timedelta(days=1)
        callback_date = callback_date.replace(hour=10, minute=0, second=0, microsecond=0)
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    callback_str = callback_date.strftime("%Y-%m-%d at %I:%M %p")
    
    print(f"\n[CALLBACK SCHEDULED - {timestamp}]")
    print(f"Pharmacy: {pharmacy_name}")
    print(f"Phone: {phone_number}")
    print(f"Scheduled for: {callback_str}")
    print("[Callback scheduled successfully (MOCK)]\n")
    return True

