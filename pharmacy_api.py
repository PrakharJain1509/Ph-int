"""
Pharmacy API integration module for identifying pharmacies by phone number.
"""
import requests
from typing import Optional, Dict


PHARMACY_API_URL = "https://67e14fb758cc6bf785254550.mockapi.io/pharmacies"


def normalize_pharmacy_data(pharmacy: Dict) -> Dict:
    """
    Normalize pharmacy data from different API response formats.
    
    Handles two formats:
    1. Old format: name, phone, email, city, state, prescriptions (array)
    2. New format: name, phone, address, rxVolume, avg_monthly_prescriptions
    
    Args:
        pharmacy: Raw pharmacy dictionary from API
        
    Returns:
        Dict: Normalized pharmacy data with location and rx_volume
    """
    normalized = pharmacy.copy()
    
    # Extract location - handle both formats
    if 'city' in pharmacy and 'state' in pharmacy:
        # Old format: city, state
        normalized['location'] = f"{pharmacy.get('city', '')}, {pharmacy.get('state', '')}"
    elif 'address' in pharmacy:
        # New format: address
        normalized['location'] = pharmacy.get('address', 'Unknown location')
    else:
        normalized['location'] = 'Unknown location'
    
    # Extract Rx volume - handle both formats
    if 'rxVolume' in pharmacy:
        # New format: direct rxVolume field
        rx_volume = pharmacy.get('rxVolume', 0)
        normalized['rx_volume'] = f"{rx_volume:,} prescriptions per month" if isinstance(rx_volume, (int, float)) else str(rx_volume)
    elif 'prescriptions' in pharmacy and isinstance(pharmacy.get('prescriptions'), list):
        # Old format: calculate from prescriptions array
        total = sum(p.get('count', 0) for p in pharmacy['prescriptions'])
        normalized['rx_volume'] = f"{total} prescriptions (sample data)"
    else:
        normalized['rx_volume'] = 'Unknown'
    
    return normalized


def fetch_all_pharmacies() -> list:
    """
    Fetch all pharmacies from the API.
    
    Returns:
        list: List of pharmacy dictionaries
    """
    try:
        response = requests.get(PHARMACY_API_URL, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching pharmacies: {e}")
        return []


def identify_pharmacy_by_phone(phone_number: str) -> Optional[Dict]:
    """
    Identify a pharmacy by phone number.
    
    Args:
        phone_number: The phone number to search for
        
    Returns:
        Optional[Dict]: Normalized pharmacy information if found, None otherwise
    """
    pharmacies = fetch_all_pharmacies()
    
    # Normalize phone number for comparison (remove spaces, dashes, parentheses, letters)
    # Extract only digits for comparison
    normalized_phone = ''.join(filter(str.isdigit, phone_number.replace('-', '').replace(' ', '').replace('(', '').replace(')', '').replace('+', '')))
    
    # Need at least 10 digits for a valid phone number match
    if len(normalized_phone) < 10:
        return None
    
    for pharmacy in pharmacies:
        # Normalize pharmacy phone number
        pharmacy_phone_raw = pharmacy.get('phone', '')
        pharmacy_phone = ''.join(filter(str.isdigit, pharmacy_phone_raw.replace('-', '').replace(' ', '').replace('(', '').replace(')', '').replace('+', '')))
        
        # Compare normalized phone numbers (need at least 10 digits for valid match)
        if len(pharmacy_phone) >= 10 and normalized_phone == pharmacy_phone:
            return normalize_pharmacy_data(pharmacy)
        # Also try matching last 10 digits (in case of country code differences)
        elif len(normalized_phone) >= 10 and len(pharmacy_phone) >= 10:
            if normalized_phone[-10:] == pharmacy_phone[-10:]:
                return normalize_pharmacy_data(pharmacy)
    
    return None


def get_pharmacy_info(pharmacy: Dict) -> str:
    """
    Format pharmacy information for display.
    
    Args:
        pharmacy: Pharmacy dictionary (should be normalized)
        
    Returns:
        str: Formatted pharmacy information
    """
    name = pharmacy.get('name', 'Unknown')
    location = pharmacy.get('location', 'Unknown location')
    rx_volume = pharmacy.get('rx_volume', 'Unknown')
    
    return f"Pharmacy: {name}, Location: {location}, Rx Volume: {rx_volume}"

