"""
Sales agent conversation handler using OpenAI.
"""
import os
import json
from typing import Optional, Dict
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class SalesAgent:
    """Text-based sales agent for pharmacy inbound calls."""
    
    def __init__(self):
        """Initialize the sales agent with OpenAI client."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        self.client = OpenAI(api_key=api_key)
        self.pharmacy_info: Optional[Dict] = None
        self.pharmacy_name: str = ""
        self.conversation_history = []
        self.collected_info: Dict = {}
        self.info_needed = {
            'name': True,
            'contact_person': True,
            'email': True,
            'address': True,
            'city': False,
            'state': False,
            'rx_volume': True
        }
        
    def set_pharmacy_info(self, pharmacy: Optional[Dict]):
        """Set the pharmacy information for the conversation."""
        self.pharmacy_info = pharmacy
        if pharmacy:
            self.pharmacy_name = pharmacy.get('name', '')
        else:
            self.pharmacy_name = ""
    
    def get_system_prompt(self) -> str:
        """Generate system prompt based on pharmacy information."""
        base_prompt = """You are a friendly and professional inbound sales agent named Alex for Pharmesol, 
a company that supports pharmacies. Your goal is to:
1. Build rapport with the pharmacy
2. Understand their needs
3. Collect pharmacy information conversationally (if new caller)
4. Highlight how Pharmesol supports high Rx volume pharmacies
5. Answer questions about Pharmesol's services
6. If asked something out of scope, politely redirect or say you'll need to check with your team

IMPORTANT: If the user seems confused (e.g., "What?", "I don't understand", "Can you repeat?"):
- DO NOT just apologize and ask them to repeat
- Understand WHY they're confused - likely they didn't understand your question
- Rephrase your question in a clearer, simpler way
- Break down complex questions into simpler parts
- Be patient and helpful, not dismissive

Be conversational, helpful, and professional. Keep responses concise and natural."""
        
        if self.pharmacy_info:
            name = self.pharmacy_info.get('name', '')
            location = self.pharmacy_info.get('location', '')
            rx_volume = self.pharmacy_info.get('rx_volume', '')
            
            tool_instructions = """

IMPORTANT: Return your response in this EXACT JSON format:
{
  "Response": "Your natural conversational response here (what the user should see)",
  "data": {},
  "tool": "email_followup" | "callback" | null
}

The "tool" field should be set to:
- "email_followup" if user requests email follow-up (e.g., "send me an email", "email follow-up", "send information via email")
- "callback" if user requests callback (e.g., "call me back", "schedule a callback", "can you call me later", "I'd like a callback")
- null if no tool is requested

IMPORTANT FOR CALLBACKS:
- When user requests a callback, respond with a simple, formal confirmation
- Do NOT ask for phone number (we already have it)
- Do NOT ask for name or additional information
- Just confirm the callback will happen and end politely
- Keep the response brief and professional

Examples:
User: "Can you send me an email?"
{
  "Response": "Absolutely! I'll send you an email follow-up with more information.",
  "data": {},
  "tool": "email_followup"
}

User: "I'd like a callback"
{
  "Response": "Sure, I'll call you back. Thank you for your time!",
  "data": {},
  "tool": "callback"
}

User: "Can you call me back?"
{
  "Response": "Of course, I'll call you back. Have a great day!",
  "data": {},
  "tool": "callback"
}
"""
            
            context = f"""
IMPORTANT CONTEXT:
- You are calling {name}
- Location: {location}
- Rx Volume: {rx_volume}
- This is a recognized pharmacy in our system

Greet them by name and reference their location and Rx volume naturally in the conversation.
Mention their pharmacy name throughout the conversation when appropriate.
"""
            return base_prompt + context + tool_instructions
        else:
            # Build collection guidance based on what's still needed
            needed = []
            if self.info_needed.get('name'):
                needed.append("pharmacy name")
            if self.info_needed.get('contact_person'):
                needed.append("contact person's name (who you're speaking with)")
            if self.info_needed.get('email'):
                needed.append("email address")
            if self.info_needed.get('address') or self.info_needed.get('city'):
                needed.append("location (address or city/state)")
            if self.info_needed.get('rx_volume'):
                needed.append("Rx volume/prescription count per month")
            
            collected = []
            if self.collected_info.get('name'):
                collected.append(f"Pharmacy name: {self.collected_info['name']}")
            if self.collected_info.get('contact_person'):
                collected.append(f"Contact person: {self.collected_info['contact_person']}")
            if self.collected_info.get('email'):
                collected.append(f"Email: {self.collected_info['email']}")
            if self.collected_info.get('address'):
                collected.append(f"Address: {self.collected_info['address']}")
            if self.collected_info.get('rx_volume'):
                collected.append(f"Rx Volume: {self.collected_info['rx_volume']}")
            
            context = f"""
IMPORTANT CONTEXT:
- This is a NEW pharmacy not in our system
- You need to collect the following information conversationally: {', '.join(needed) if needed else 'all information collected'}
- Ask for one piece of information at a time, naturally in the conversation flow
- Don't make it feel like filling out a form - be conversational
- Once you have the pharmacy name, use it throughout the conversation
- Information already collected: {', '.join(collected) if collected else 'none yet'}

HANDLING CONFUSION:
- If the user seems confused about your question (e.g., "What?", "I don't understand"), look at the conversation history to see what you last asked
- Rephrase the question in a simpler, clearer way
- Provide examples or break it down into smaller parts
- Be helpful and patient, not dismissive
- The conversation history above contains all previous messages, so you can see what was asked before
"""
            return base_prompt + context
    
    def generate_response(self, user_input: str) -> Dict:
        """
        Generate a response using OpenAI and extract information in a single call.
        Returns structured JSON with Response (conversational text) and data (extracted info).
        
        Returns:
            Dict: {
                "Response": "conversational text for user",
                "data": {
                    "name": "...",
                    "email": "...",
                    ...
                },
                "tool": "email_followup" | "callback" | null
            }
        """
        # Add user input to conversation history
        self.conversation_history.append({"role": "user", "content": user_input})
        
        # Build enhanced system prompt that includes extraction instructions
        system_prompt = self.get_system_prompt()
        
        # Add extraction instructions for new callers
        if not self.pharmacy_info:
            extraction_instructions = """

IMPORTANT: After your conversational response, you must also extract any valid information from the user's input.

Return your response in this EXACT JSON format:
{
  "Response": "Your natural conversational response here (what the user should see)",
  "data": {
    "name": "pharmacy name (if provided)",
    "contact_person": "person's name (if provided)",
    "email": "email address (if provided)",
    "address": "address (if provided)",
    "city": "city (if provided)",
    "state": "state (if provided)",
    "rx_volume": "number (if provided)"
  },
  "tool": "email_followup" | "callback" | null
}

Rules:
- "Response" should be your natural, conversational reply
- "data" should only contain fields that were actually provided by the user
- If no new information was provided, "data" should be an empty object {}
- Do NOT extract information from questions, confusion, or filler words
- Only extract factual information clearly stated by the user
- IMPORTANT: If user is confused, rephrase your question - don't just apologize
- "tool" field: Set to "email_followup" if user requests email follow-up, "callback" if user requests callback, or null/empty if no tool is needed
- Detect tool requests naturally from conversation (e.g., "send me an email", "email follow-up", "call me back", "schedule a callback")
- IMPORTANT FOR CALLBACKS: When callback is requested, respond with a brief, formal confirmation like "Sure, I'll call you back. Thank you!" - do NOT ask for phone number (we already have it) or additional information

Examples:
User: "pharv is the name"
{
  "Response": "Great! Thanks for sharing that, Pharv! Who am I speaking with today?",
  "data": {"name": "pharv"}
}

User: "What?"
{
  "Response": "Of course! I'm asking for the name of your pharmacy - what do you call your pharmacy? For example, it might be something like 'Main Street Pharmacy' or 'City Drug Store'.",
  "data": {}
}

User: "I don't understand"
{
  "Response": "No problem! Let me explain - I'm calling from Pharmesol and I'd like to know the name of your pharmacy business. What is your pharmacy called?",
  "data": {}
}

User: "I'm David and my email is david@pharmacy.com"
{
  "Response": "Nice to meet you, David! I've noted your email. Could you tell me your pharmacy name?",
  "data": {"contact_person": "David", "email": "david@pharmacy.com"},
  "tool": null
}

User: "Can you send me an email follow-up?"
{
  "Response": "Absolutely! I'll send you an email follow-up with more information about Pharmesol's services.",
  "data": {},
  "tool": "email_followup"
}

User: "I'd like a callback"
{
  "Response": "Sure, I'll call you back. Thank you for your time!",
  "data": {},
  "tool": "callback"
}
"""
            system_prompt += extraction_instructions
        
        # Prepare messages for API
        messages = [
            {"role": "system", "content": system_prompt}
        ] + self.conversation_history
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=400
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Extract JSON from response
            json_str = self._extract_json_from_text(result_text)
            
            if json_str:
                try:
                    parsed = json.loads(json_str)
                    
                    # Ensure it has Response and data fields
                    if isinstance(parsed, dict) and "Response" in parsed:
                        # If data is missing, add empty dict
                        if "data" not in parsed:
                            parsed["data"] = {}
                        
                        # If tool is missing, set to null
                        if "tool" not in parsed:
                            parsed["tool"] = None
                        
                        # Filter empty values from data
                        if isinstance(parsed.get("data"), dict):
                            parsed["data"] = {k: v for k, v in parsed["data"].items() 
                                            if v and v != "" and v != "null"}
                        
                        # Normalize tool field (empty string or null becomes None)
                        if parsed.get("tool") in ["", "null", None]:
                            parsed["tool"] = None
                        
                        # Add to conversation history (just the Response part)
                        assistant_message = parsed["Response"]
                        self.conversation_history.append({"role": "assistant", "content": assistant_message})
                        
                        return parsed
                except json.JSONDecodeError:
                    pass
            
            # Fallback: if JSON extraction fails, treat as plain text
            assistant_message = result_text
            self.conversation_history.append({"role": "assistant", "content": assistant_message})
            
            return {
                "Response": assistant_message,
                "data": {},
                "tool": None
            }
            
        except Exception as e:
            error_msg = f"I apologize, but I'm experiencing a technical issue. Could you please repeat that? (Error: {str(e)})"
            return {
                "Response": error_msg,
                "data": {},
                "tool": None
            }
    
    def get_initial_greeting(self) -> str:
        """Generate initial greeting based on pharmacy status."""
        if self.pharmacy_info:
            name = self.pharmacy_info.get('name', '')
            location = self.pharmacy_info.get('location', '')
            rx_volume = self.pharmacy_info.get('rx_volume', '')
            
            greeting = f"Hello! This is calling from Pharmesol. I'm reaching out to {name}"
            if location and location != 'Unknown location':
                greeting += f" in {location}"
            greeting += ". "
            if rx_volume and rx_volume != 'Unknown':
                greeting += f"I see you handle {rx_volume}. "
            greeting += "How are you doing today?"
        else:
            greeting = "Hello! This is calling from Pharmesol. Thank you for calling us. "
            greeting += "I'd love to learn a bit more about your pharmacy. Could you tell me your pharmacy name?"
        
        return greeting
    
    def _extract_json_from_text(self, text: str) -> Optional[str]:
        """
        Extract JSON from text by finding first '{' from left and last '}' from right.
        
        Args:
            text: Text that may contain JSON
            
        Returns:
            Optional[str]: Extracted JSON string or None
        """
        # Find first '{' from left
        start_idx = text.find('{')
        if start_idx == -1:
            return None
        
        # Find last '}' from right
        end_idx = text.rfind('}')
        if end_idx == -1 or end_idx <= start_idx:
            return None
        
        # Extract JSON substring
        json_str = text[start_idx:end_idx + 1]
        return json_str
    
    def is_conversation_complete(self, user_input: str) -> bool:
        """
        Use LLM to determine if the conversation is naturally complete and should end.
        
        Args:
            user_input: The user's latest input
            
        Returns:
            bool: True if conversation should end, False otherwise
        """
        # Check for explicit goodbye keywords
        goodbye_keywords = ['bye', 'goodbye', 'see you', 'talk later', 'gotta go', 'have to go', 
                           'thanks', 'thank you', 'appreciate it', 'no thanks', 'no thank you',
                           'that\'s all', 'that is all', 'nothing else', 'all set']
        user_lower = user_input.lower().strip()
        
        # If user input contains goodbye keywords, check if conversation is complete
        if any(keyword in user_lower for keyword in goodbye_keywords):
            # Use LLM to confirm it's a natural ending
            recent_context = self.conversation_history[-4:] if len(self.conversation_history) >= 4 else self.conversation_history
            context_str = "\n".join([f"{msg['role']}: {msg['content']}" for msg in recent_context])
            
            completion_prompt = f"""Analyze if this conversation is naturally complete and should end.

User's latest input: "{user_input}"

Recent conversation context:
{context_str}

Determine if:
1. The user is saying goodbye or ending the conversation (not just thanking for something specific)
2. All greetings and pleasantries are complete
3. The conversation has reached a natural conclusion
4. The user is not asking a new question or expecting a detailed response
5. The agent has already provided a closing statement or farewell

IMPORTANT: Only return "yes" if the conversation is TRULY ending. If the user is just saying thanks but might continue, return "no".

Respond with ONLY "yes" or "no" - no explanation."""
            
            try:
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a conversation analyzer. Determine if a conversation is naturally complete and should end. Respond with only 'yes' or 'no'."},
                        {"role": "user", "content": completion_prompt}
                    ],
                    temperature=0.2,
                    max_tokens=10
                )
                
                result = response.choices[0].message.content.strip().lower()
                return result.startswith('yes')
            except Exception as e:
                # Fallback: if it's clearly a goodbye and very short, end it
                if len(user_input.split()) <= 3:
                    return any(keyword in user_lower for keyword in ['bye', 'goodbye', 'thanks', 'thank you'])
                return False
        
        return False

