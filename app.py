"""
Streamlit frontend for Pharmesol Inbound Sales Agent Simulation.
"""
import streamlit as st
import json
from src.pharmacy_api import identify_pharmacy_by_phone
from src.sales_agent import SalesAgent
from src.followup_tools import send_email_followup, schedule_callback
from src.crm_storage import save_contact, create_contact_from_collected_info, load_contacts
from datetime import datetime


# Page configuration
st.set_page_config(
    page_title="Pharmesol Sales Agent",
    page_icon="📞",
    layout="wide"
)

# Initialize session state
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
if 'agent' not in st.session_state:
    st.session_state.agent = None
if 'pharmacy' not in st.session_state:
    st.session_state.pharmacy = None
if 'collected_info' not in st.session_state:
    st.session_state.collected_info = {}
if 'caller_phone' not in st.session_state:
    st.session_state.caller_phone = ""
if 'call_started' not in st.session_state:
    st.session_state.call_started = False
if 'email_log' not in st.session_state:
    st.session_state.email_log = []
if 'callback_log' not in st.session_state:
    st.session_state.callback_log = []


def start_new_call(phone_number: str):
    """Initialize a new call."""
    st.session_state.conversation_history = []
    st.session_state.collected_info = {}
    st.session_state.caller_phone = phone_number
    st.session_state.call_started = True
    
    # Identify pharmacy
    pharmacy = identify_pharmacy_by_phone(phone_number)
    st.session_state.pharmacy = pharmacy
    
    # Initialize agent
    try:
        agent = SalesAgent()
        agent.set_pharmacy_info(pharmacy)
        st.session_state.agent = agent
        
        # Get initial greeting
        greeting = agent.get_initial_greeting()
        st.session_state.conversation_history.append({
            'role': 'agent',
            'content': greeting,
            'timestamp': datetime.now()
        })
        
        return True
    except ValueError as e:
        st.error(f"Error: {e}\nPlease make sure you have set OPENAI_API_KEY in your .env file")
        return False


def process_user_message(user_input: str):
    """Process user message and generate response."""
    if not st.session_state.agent:
        return
    
    agent = st.session_state.agent
    pharmacy = st.session_state.pharmacy
    caller_phone = st.session_state.caller_phone
    
    # Add user message to history
    st.session_state.conversation_history.append({
        'role': 'user',
        'content': user_input,
        'timestamp': datetime.now()
    })
    
    # Generate response (now returns JSON with Response, data, and tool)
    result = agent.generate_response(user_input)
    
    # Extract conversational response, data, tool, and is_over
    conversational_response = result.get("Response", "I apologize, I didn't understand that.")
    extracted_data = result.get("data", {})
    tool_request = result.get("tool")
    is_over = result.get("is_over", False)
    
    # Display conversational response to user
    st.session_state.conversation_history.append({
        'role': 'agent',
        'content': conversational_response,
        'timestamp': datetime.now()
    })
    
    # Handle callback tool request immediately (doesn't need additional data)
    if tool_request == "callback":
        pharmacy_name = agent.pharmacy_name or st.session_state.collected_info.get('name', 'Pharmacy')
        schedule_callback(pharmacy_name, caller_phone)
        
        # Log callback
        st.session_state.callback_log.append({
            'pharmacy': pharmacy_name,
            'phone': caller_phone,
            'timestamp': datetime.now()
        })
        
        # End the call after callback scheduling
        st.session_state.call_started = False
        st.success("✅ Callback scheduled. Call ended.")
        return
    
    # Update collected information if new caller
    if not pharmacy and extracted_data:
        for key, value in extracted_data.items():
            if value and value != "":
                # Only update if we don't already have this info
                if not st.session_state.collected_info.get(key):
                    st.session_state.collected_info[key] = value
                    agent.collected_info[key] = value
                    
                    if key == 'name':
                        agent.pharmacy_name = value
                        agent.info_needed['name'] = False
                        st.info(f"✅ Collected: Pharmacy Name = {value}")
                    elif key == 'contact_person':
                        agent.info_needed['contact_person'] = False
                        st.info(f"✅ Collected: Contact Person = {value}")
                    elif key == 'email':
                        agent.info_needed['email'] = False
                        st.info(f"✅ Collected: Email = {value}")
                    elif key == 'address':
                        agent.info_needed['address'] = False
                        st.info(f"✅ Collected: Address = {value}")
                    elif key == 'city' or key == 'state':
                        st.info(f"✅ Collected: {key.capitalize()} = {value}")
                    elif key == 'rx_volume':
                        agent.info_needed['rx_volume'] = False
                        st.info(f"✅ Collected: Rx Volume = {value}")
        
        # Sync agent's collected_info with session state
        agent.collected_info = st.session_state.collected_info.copy()
        
        # Show JSON in expander (non-intrusive)
        with st.expander("📊 View Response JSON", expanded=False):
            st.json(result)
    
    # Handle email follow-up tool request (check after data collection)
    if tool_request == "email_followup":
        pharmacy_name = agent.pharmacy_name or st.session_state.collected_info.get('name', 'Pharmacy')
        email_address = st.session_state.collected_info.get('email') or extracted_data.get('email')
        
        # If email not collected yet, agent should ask for it in the response (don't end call)
        if not email_address:
            # Agent will ask for email in the response, continue conversation
            pass
        else:
            # We have email, send follow-up and end call
            email_content = f"Thank you for speaking with us today about Pharmesol's services for {pharmacy_name}."
            send_email_followup(pharmacy_name, email_content)
            
            # Log email
            st.session_state.email_log.append({
                'pharmacy': pharmacy_name,
                'content': email_content,
                'timestamp': datetime.now()
            })
            
            # End the call after email follow-up
            st.session_state.call_started = False
            st.success(f"✅ Email follow-up sent to {email_address}. Call ended.")
            return
    
    # Check if conversation is complete (from LLM's is_over field)
    if is_over:
        # Save collected information - use session state directly
        if not pharmacy and st.session_state.collected_info:
            contact_data = create_contact_from_collected_info(
                caller_phone, 
                st.session_state.collected_info
            )
            if contact_data.get('name'):
                save_contact(contact_data)
                st.success(f"✅ Contact saved: {contact_data.get('name')}")
            else:
                st.warning("⚠️ Could not save: No pharmacy name collected")
        st.session_state.call_started = False
        return


# Main UI
st.title("📞 Pharmesol Inbound Sales Agent")
st.markdown("---")

# Sidebar for call management and info
with st.sidebar:
    st.header("Call Management")
    
    # Phone number input
    phone_input = st.text_input(
        "Enter Phone Number",
        value=st.session_state.caller_phone,
        placeholder="+1-555-123-4567",
        disabled=st.session_state.call_started
    )
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Start Call", disabled=st.session_state.call_started or not phone_input):
            if phone_input:
                if start_new_call(phone_input):
                    st.success("Call started!")
                    st.rerun()
    
    with col2:
        if st.button("End Call", disabled=not st.session_state.call_started):
            # Save collected information
            if not st.session_state.pharmacy and st.session_state.collected_info:
                contact_data = create_contact_from_collected_info(
                    st.session_state.caller_phone, 
                    st.session_state.collected_info
                )
                if contact_data.get('name'):
                    save_contact(contact_data)
                    st.success(f"✅ Contact saved: {contact_data.get('name')}")
                else:
                    st.warning("⚠️ Could not save: No pharmacy name collected")
                    # Show what was collected for debugging
                    if st.session_state.collected_info:
                        st.write("**Collected info:**", st.session_state.collected_info)
            elif not st.session_state.pharmacy:
                st.warning("⚠️ No information collected to save")
            
            st.session_state.call_started = False
            st.session_state.conversation_history = []
            st.session_state.collected_info = {}
            st.rerun()
    
    st.markdown("---")
    
    # Pharmacy Information
    st.header("Pharmacy Info")
    if st.session_state.pharmacy:
        st.success("✅ Pharmacy Identified")
        st.write(f"**Name:** {st.session_state.pharmacy.get('name', 'Unknown')}")
        st.write(f"**Location:** {st.session_state.pharmacy.get('location', 'Unknown')}")
        st.write(f"**Rx Volume:** {st.session_state.pharmacy.get('rx_volume', 'Unknown')}")
    elif st.session_state.call_started:
        st.info("🆕 New Pharmacy - Collecting Information")
        
        # Display collected information in a more visible way
        if st.session_state.collected_info:
            st.markdown("### Collected Information")
            collected_display = {
                'Pharmacy Name': st.session_state.collected_info.get('name', ''),
                'Contact Person': st.session_state.collected_info.get('contact_person', ''),
                'Email': st.session_state.collected_info.get('email', ''),
                'Address': st.session_state.collected_info.get('address', ''),
                'City': st.session_state.collected_info.get('city', ''),
                'State': st.session_state.collected_info.get('state', ''),
                'Rx Volume': st.session_state.collected_info.get('rx_volume', '')
            }
            
            # Only show fields that have values
            for label, value in collected_display.items():
                if value:
                    st.write(f"**{label}:** {value}")
            
            # Manual save button
            if st.button("💾 Save Contact Now", key="save_contact"):
                if st.session_state.collected_info.get('name'):
                    contact_data = create_contact_from_collected_info(
                        st.session_state.caller_phone,
                        st.session_state.collected_info
                    )
                    save_contact(contact_data)
                    st.success(f"✅ Contact saved: {contact_data.get('name')}")
                    st.rerun()
                else:
                    st.error("❌ Cannot save: Pharmacy name is required")
        else:
            st.write("_No information collected yet_")
    
    st.markdown("---")
    
    # Email & Callback Logs
    if st.session_state.email_log:
        st.header("📧 Email Follow-ups")
        for email in st.session_state.email_log[-5:]:  # Show last 5
            st.caption(f"{email['timestamp'].strftime('%H:%M:%S')}")
            st.write(f"To: {email['pharmacy']}")
    
    if st.session_state.callback_log:
        st.header("📞 Callbacks")
        for callback in st.session_state.callback_log[-5:]:  # Show last 5
            st.caption(f"{callback['timestamp'].strftime('%H:%M:%S')}")
            st.write(f"Pharmacy: {callback['pharmacy']}")


# Main conversation area
col1, col2 = st.columns([2, 1])

with col1:
    st.header("Conversation")
    
    # Display conversation history
    with st.container():
        for msg in st.session_state.conversation_history:
            timestamp = msg['timestamp'].strftime('%H:%M:%S')
            if msg['role'] == 'user':
                with st.chat_message("user"):
                    st.write(msg['content'])
                    st.caption(timestamp)
            else:
                with st.chat_message("assistant"):
                    st.write(msg['content'])
                    st.caption(timestamp)
    
    # User input
    if st.session_state.call_started:
        user_input = st.chat_input("Type your message...")
        if user_input:
            process_user_message(user_input)
            st.rerun()
    else:
        st.info("Enter a phone number and click 'Start Call' to begin")

with col2:
    st.header("Quick Actions")
    
    if st.session_state.call_started:
        if st.button("📧 Request Email Follow-up"):
            process_user_message("I'd like to receive an email follow-up")
            st.rerun()
        
        if st.button("📞 Schedule Callback"):
            process_user_message("Can you schedule a callback?")
            st.rerun()
        
        st.markdown("---")
        st.header("CRM Contacts")
        
        # Show saved contacts
        contacts = load_contacts()
        if contacts:
            st.write(f"**Total Contacts:** {len(contacts)}")
            with st.expander("View Recent Contacts"):
                for contact in contacts[-5:]:  # Show last 5
                    st.write(f"**{contact.get('name', 'Unknown')}**")
                    if contact.get('phone'):
                        st.caption(f"Phone: {contact.get('phone')}")
                    if contact.get('email'):
                        st.caption(f"Email: {contact.get('email')}")
        else:
            st.info("No contacts saved yet")

