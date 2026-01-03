"""
Main script for the pharmacy inbound sales agent simulation.
"""
import json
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
        
        # Generate response (now returns JSON with Response, data, and tool)
        result = agent.generate_response(user_input)
        
        # Extract conversational response, data, and tool
        conversational_response = result.get("Response", "I apologize, I didn't understand that.")
        extracted_data = result.get("data", {})
        tool_request = result.get("tool")
        
        # Display conversational response to user
        print(f"\nAgent: {conversational_response}\n")
        
        # Handle callback tool request immediately (doesn't need additional data)
        if tool_request == "callback":
            pharmacy_name = agent.pharmacy_name or collected_info.get('name', 'Pharmacy')
            schedule_callback(pharmacy_name, caller_phone)
            print("\n[Call Ended] Callback scheduled.")
            break
        
        # Update collected information if new caller
        if not pharmacy and extracted_data:
            print(f"[Response JSON]")
            print(json.dumps(result, indent=2))
            print()
            
            # Update collected_info with validated information from data
            for key, value in extracted_data.items():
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
                        elif key in ['city', 'state']:
                            agent.collected_info[key] = value
                            print(f"[Info Collected] {key.capitalize()}: {value}\n")
                        elif key == 'rx_volume':
                            agent.info_needed['rx_volume'] = False
                            print(f"[Info Collected] Rx Volume: {value}\n")
            
            # Update agent's collected_info for system prompt updates
            agent.collected_info = collected_info
        
        # Handle email follow-up tool request (check after data collection)
        if tool_request == "email_followup":
            pharmacy_name = agent.pharmacy_name or collected_info.get('name', 'Pharmacy')
            email_address = extracted_data.get('email') or collected_info.get('email')
            
            # If email not collected yet, agent should ask for it in the response (don't end call)
            if not email_address:
                # Agent will ask for email in the response, continue conversation
                pass
            else:
                # We have email, send follow-up and end call
                email_content = f"Thank you for speaking with us today about Pharmesol's services for {pharmacy_name}."
                send_email_followup(pharmacy_name, email_content)
                print("\n[Call Ended] Email follow-up sent.")
                break
        
        # Check if conversation is naturally complete (after agent's response)
        # Check both user input and agent's response for completion signals
        response_lower = conversational_response.lower()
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


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[Call Ended]")
        sys.exit(0)

