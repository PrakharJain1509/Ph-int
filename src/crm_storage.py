"""
CRM storage module for saving new pharmacy contacts.
"""
import json
import os
from datetime import datetime
from typing import Dict, List


# Store data files in data/ directory
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)
CRM_STORAGE_FILE = os.path.join(DATA_DIR, "new_pharmacy_contacts.json")


def load_contacts() -> List[Dict]:
    """Load existing contacts from storage."""
    if os.path.exists(CRM_STORAGE_FILE):
        try:
            with open(CRM_STORAGE_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading contacts: {e}")
            return []
    return []


def save_contact(contact_data: Dict):
    """Save a new pharmacy contact to storage."""
    contacts = load_contacts()
    
    # Add timestamp
    contact_data['created_at'] = datetime.now().isoformat()
    
    contacts.append(contact_data)
    
    try:
        with open(CRM_STORAGE_FILE, 'w') as f:
            json.dump(contacts, f, indent=2)
        
        print(f"\n[CRM] Contact saved: {contact_data.get('name', 'Unknown')}")
        print(f"[CRM] Total contacts in database: {len(contacts)}")
    except Exception as e:
        print(f"\n[CRM Error] Failed to save contact: {e}")


def create_contact_from_collected_info(phone: str, collected_info: Dict) -> Dict:
    """Create a contact dictionary from collected information."""
    contact = {
        'phone': phone,
        'name': collected_info.get('name', ''),
        'contactPerson': collected_info.get('contact_person', ''),
        'email': collected_info.get('email', ''),
        'address': collected_info.get('address', ''),
        'city': collected_info.get('city', ''),
        'state': collected_info.get('state', ''),
        'rxVolume': collected_info.get('rx_volume', 0),
    }
    
    # Clean up empty fields
    return {k: v for k, v in contact.items() if v}


def get_contact_summary(contact: Dict) -> str:
    """Get a summary string of a contact."""
    parts = []
    if contact.get('name'):
        parts.append(f"Name: {contact['name']}")
    if contact.get('contactPerson'):
        parts.append(f"Contact: {contact['contactPerson']}")
    if contact.get('phone'):
        parts.append(f"Phone: {contact['phone']}")
    if contact.get('email'):
        parts.append(f"Email: {contact['email']}")
    if contact.get('address'):
        parts.append(f"Address: {contact['address']}")
    if contact.get('city') and contact.get('state'):
        parts.append(f"Location: {contact['city']}, {contact['state']}")
    if contact.get('rxVolume'):
        parts.append(f"Rx Volume: {contact['rxVolume']}")
    
    return " | ".join(parts)

