"""
Simple test script to verify pharmacy API integration.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.pharmacy_api import identify_pharmacy_by_phone, fetch_all_pharmacies

def test_api():
    """Test the pharmacy API functions."""
    print("Testing Pharmacy API Integration")
    print("=" * 60)
    
    # Test fetching all pharmacies
    print("\n1. Fetching all pharmacies...")
    pharmacies = fetch_all_pharmacies()
    print(f"   Found {len(pharmacies)} pharmacies")
    
    if pharmacies:
        print(f"\n   Sample pharmacy: {pharmacies[0].get('name', 'Unknown')}")
        print(f"   Phone: {pharmacies[0].get('phone', 'Unknown')}")
    
    # Test identifying a known pharmacy
    print("\n2. Testing pharmacy identification...")
    test_phones = [
        "+1-555-123-4567",  # HealthFirst Pharmacy
        "+1-555-987-6543",  # QuickMeds Rx
        "+15551234567",     # Same as first, different format
        "+1-555-999-9999",  # Non-existent
    ]
    
    for phone in test_phones:
        pharmacy = identify_pharmacy_by_phone(phone)
        if pharmacy:
            print(f"\n   Phone: {phone}")
            print(f"   ✓ Found: {pharmacy.get('name')}")
            print(f"   Location: {pharmacy.get('location')}")
            print(f"   Rx Volume: {pharmacy.get('rx_volume')}")
        else:
            print(f"\n   Phone: {phone}")
            print(f"   ✗ Not found")

if __name__ == "__main__":
    test_api()

