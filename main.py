"""
Main script for the pharmacy inbound sales agent simulation.
"""
import sys
from src.pharmacy_api import identify_pharmacy_by_phone
from src.sales_agent import SalesAgent
from src.followup_tools import send_email_followup, schedule_callback
from src.crm_storage import save_contact, create_contact_from_collected_info


def main():
    """Main simulation loop."""
    print("=" * 60)
    print("Pharmesol Inbound Sales Agent Simulation")
    print("=" * 60)
    print()
    
    # Mock phone number - in production, this would come from the call system
    caller_phone = input("Enter caller's phone number (or press Enter for default): ").strip()
    if not caller_phone:
        caller_phone = "+1-555-123-4567"  # Default mock phone number
        print(f"Using default phone number: {caller_phone}")
    
    print(f"\n[Call Start] Identifying pharmacy for phone number: {caller_phone}")
    print("-" * 60)
    
    # Identify pharmacy
    pharmacy = identify_pharmacy_by_phone(caller_phone)
    
    if pharmacy:
        print(f"[Pharmacy Identified] {pharmacy.get('name', 'Unknown')}")
        print(f"Location: {pharmacy.get('location', 'Unknown')}")
        print(f"Rx Volume: {pharmacy.get('rx_volume', 'Unknown')}")
    else:
        print("[Pharmacy Not Found] Will collect information during conversation")
    
    print("-" * 60)
    print()
    
    # Initialize sales agent
    try:
        agent = SalesAgent()
        agent.set_pharmacy_info(pharmacy)
    except ValueError as e:
        print(f"Error: {e}")
        print("Please make sure you have set OPENAI_API_KEY in your .env file")
        sys.exit(1)
    
    # Start conversation
    greeting = agent.get_initial_greeting()
    print(f"Agent: {greeting}")
    print()
    
    # Conversation loop
    collected_info = {}
    if not pharmacy:
        collected_info['needs_name'] = True
        collected_info['needs_rx_volume'] = True
    
    while True:
        user_input = input("Pharmacy: ").strip()
        
        if not user_input:
            continue
        
        # Check for exit commands
        if user_input.lower() in ['exit', 'quit', 'end call', 'goodbye']:
            # Save collected information before ending
            if not pharmacy and collected_info:
                contact_data = create_contact_from_collected_info(caller_phone, collected_info)
                if contact_data.get('name'):  # Only save if we have at least a name
                    save_contact(contact_data)
            print("\nAgent: Thank you for your time! Have a great day!")
            break
        
        # Check for follow-up requests
        if 'email' in user_input.lower() or 'follow-up' in user_input.lower():
            pharmacy_name = agent.pharmacy_name or collected_info.get('name', 'Pharmacy')
            email_content = f"Thank you for speaking with us today about Pharmesol's services for {pharmacy_name}."
            send_email_followup(pharmacy_name, email_content)
            print("Agent: I've scheduled an email follow-up for you!")
            continue
        
        if 'callback' in user_input.lower() or 'call back' in user_input.lower():
            pharmacy_name = agent.pharmacy_name or collected_info.get('name', 'Pharmacy')
            schedule_callback(pharmacy_name, caller_phone)
            print("Agent: I've scheduled a callback for you!")
            continue
        
        # Generate response
        response = agent.generate_response(user_input)
        print(f"\nAgent: {response}\n")
        
        # Check if conversation is naturally complete (after agent's response)
        # Check both user input and agent's response for completion signals
        response_lower = response.lower()
        closing_phrases = ['goodbye', 'talk to you soon', 'have a great day', 'take care', 
                          'have a wonderful day', 'see you', 'until next time']
        
        user_said_goodbye = agent.is_conversation_complete(user_input)
        agent_said_goodbye = any(phrase in response_lower for phrase in closing_phrases)
        
        # If both user and agent have said goodbye, end the call
        if user_said_goodbye or (agent_said_goodbye and len(user_input.split()) <= 5):
            # Save collected information before ending
            if not pharmacy and collected_info:
                contact_data = create_contact_from_collected_info(caller_phone, collected_info)
                if contact_data.get('name'):  # Only save if we have at least a name
                    save_contact(contact_data)
            print("\n[Call Ended]")
            break
        
        # Extract information from conversation if new caller using LLM
        if not pharmacy:
            # Use LLM to intelligently extract and validate information
            extracted = agent.extract_information(user_input)
            
            if extracted:
                # Update collected_info with validated information
                for key, value in extracted.items():
                    if value and value != "":
                        # Only update if we don't already have this info
                        if not collected_info.get(key):
                            collected_info[key] = value
                            agent.collected_info[key] = value
                            
                            # Update info_needed flags
                            if key == 'name':
                                agent.pharmacy_name = value
                                agent.info_needed['name'] = False
                                print(f"[Info Collected] Pharmacy Name: {value}\n")
                            elif key == 'contact_person':
                                agent.info_needed['contact_person'] = False
                                print(f"[Info Collected] Contact Person: {value}\n")
                            elif key == 'email':
                                agent.info_needed['email'] = False
                                print(f"[Info Collected] Email: {value}\n")
                            elif key == 'address':
                                agent.info_needed['address'] = False
                                print(f"[Info Collected] Address: {value}\n")
                            elif key == 'city' or key == 'state':
                                if key == 'city':
                                    agent.collected_info['city'] = value
                                if key == 'state':
                                    agent.collected_info['state'] = value
                                print(f"[Info Collected] {key.capitalize()}: {value}\n")
                            elif key == 'rx_volume':
                                agent.info_needed['rx_volume'] = False
                                print(f"[Info Collected] Rx Volume: {value}\n")
                
                # Update agent's collected_info for system prompt updates
                agent.collected_info = collected_info


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[Call Ended]")
        sys.exit(0)

