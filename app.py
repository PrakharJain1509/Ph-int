"""
Streamlit frontend for Pharmesol Inbound Sales Agent Simulation.
"""
import streamlit as st
import sys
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
    collected_info = st.session_state.collected_info
    pharmacy = st.session_state.pharmacy
    caller_phone = st.session_state.caller_phone
    
    # Add user message to history
    st.session_state.conversation_history.append({
        'role': 'user',
        'content': user_input,
        'timestamp': datetime.now()
    })
    
    # Check for follow-up requests
    if 'email' in user_input.lower() or 'follow-up' in user_input.lower():
        pharmacy_name = agent.pharmacy_name or collected_info.get('name', 'Pharmacy')
        email_content = f"Thank you for speaking with us today about Pharmesol's services for {pharmacy_name}."
        send_email_followup(pharmacy_name, email_content)
        
        # Log email
        st.session_state.email_log.append({
            'pharmacy': pharmacy_name,
            'content': email_content,
            'timestamp': datetime.now()
        })
        
        st.session_state.conversation_history.append({
            'role': 'agent',
            'content': "I've scheduled an email follow-up for you!",
            'timestamp': datetime.now()
        })
        return
    
    if 'callback' in user_input.lower() or 'call back' in user_input.lower():
        pharmacy_name = agent.pharmacy_name or collected_info.get('name', 'Pharmacy')
        schedule_callback(pharmacy_name, caller_phone)
        
        # Log callback
        st.session_state.callback_log.append({
            'pharmacy': pharmacy_name,
            'phone': caller_phone,
            'timestamp': datetime.now()
        })
        
        st.session_state.conversation_history.append({
            'role': 'agent',
            'content': "I've scheduled a callback for you!",
            'timestamp': datetime.now()
        })
        return
    
    # Generate response
    response = agent.generate_response(user_input)
    st.session_state.conversation_history.append({
        'role': 'agent',
        'content': response,
        'timestamp': datetime.now()
    })
    
    # Check if conversation is complete
    response_lower = response.lower()
    closing_phrases = ['goodbye', 'talk to you soon', 'have a great day', 'take care', 
                      'have a wonderful day', 'see you', 'until next time']
    
    user_said_goodbye = agent.is_conversation_complete(user_input)
    agent_said_goodbye = any(phrase in response_lower for phrase in closing_phrases)
    
    if user_said_goodbye or (agent_said_goodbye and len(user_input.split()) <= 5):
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
    
    # Extract information if new caller
    if not pharmacy:
        extracted = agent.extract_information(user_input)
        
        if extracted:
            # Update collected_info dictionary
            for key, value in extracted.items():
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
        if st.session_state.collected_info:
            st.write("**Collected:**")
            for key, value in st.session_state.collected_info.items():
                st.write(f"- {key.replace('_', ' ').title()}: {value}")
            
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
    chat_container = st.container()
    with chat_container:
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

