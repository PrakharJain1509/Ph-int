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

Be conversational, helpful, and professional. Keep responses concise and natural."""
        
        if self.pharmacy_info:
            name = self.pharmacy_info.get('name', '')
            location = self.pharmacy_info.get('location', '')
            rx_volume = self.pharmacy_info.get('rx_volume', '')
            
            context = f"""
IMPORTANT CONTEXT:
- You are calling {name}
- Location: {location}
- Rx Volume: {rx_volume}
- This is a recognized pharmacy in our system

Greet them by name and reference their location and Rx volume naturally in the conversation.
Mention their pharmacy name throughout the conversation when appropriate.
"""
            return base_prompt + context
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
"""
            return base_prompt + context
    
    def generate_response(self, user_input: str) -> str:
        """Generate a response using OpenAI."""
        # Add user input to conversation history
        self.conversation_history.append({"role": "user", "content": user_input})
        
        # Prepare messages for API
        messages = [
            {"role": "system", "content": self.get_system_prompt()}
        ] + self.conversation_history
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=300
            )
            
            assistant_message = response.choices[0].message.content
            self.conversation_history.append({"role": "assistant", "content": assistant_message})
            
            return assistant_message
        except Exception as e:
            return f"I apologize, but I'm experiencing a technical issue. Could you please repeat that? (Error: {str(e)})"
    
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
    
    def extract_information(self, user_input: str) -> Optional[Dict]:
        """
        Use LLM to intelligently extract and validate information from user input.
        Only returns information if it's actually valid (not questions, not confusion, etc.)
        
        Args:
            user_input: The user's input to analyze
            
        Returns:
            Optional[Dict]: Dictionary with extracted information, or None if nothing valid found
        """
        # Build prompt for information extraction
        extraction_prompt = f"""Analyze the following user input from a pharmacy caller and extract ONLY valid, factual information.

CRITICAL RULES:
- Do NOT extract information if the user is asking a question (e.g., "What?", "How?", "Why?", "Can you explain?")
- Do NOT extract information if the user is expressing confusion or uncertainty
- Do NOT extract information from general statements without specific details
- Do NOT extract information from filler words or non-informative responses
- ONLY extract information when the user is clearly providing factual data

Valid information to extract (in JSON format):
- name: pharmacy name (extract if user says: "X is the name", "The name is X", "It's called X", "X is my pharmacy", or just provides a pharmacy name)
- contact_person: person's name (ONLY if they introduce themselves with "I'm", "This is", "My name is")
- email: email address (ONLY if a valid email format is provided)
- address: street address (ONLY if a complete address is provided)
- city: city name (ONLY if explicitly stated)
- state: state abbreviation (ONLY if explicitly stated)
- rx_volume: number of prescriptions per month (ONLY if a specific number is mentioned in context of prescriptions)

Examples of what NOT to extract:
- "What?" → return {{}}
- "I don't understand" → return {{}}
- "Can you repeat that?" → return {{}}
- "How does that work?" → return {{}}

Examples of what TO extract:
- "This is Main Street Pharmacy" → {{"name": "Main Street Pharmacy"}}
- "pharv is the name" → {{"name": "pharv"}}
- "The pharmacy name is Pharv" → {{"name": "Pharv"}}
- "I'm David" → {{"contact_person": "David"}}
- "We handle about 5000 prescriptions per month" → {{"rx_volume": 5000}}

User input: "{user_input}"

Current collected information: {self.collected_info}

Return ONLY valid JSON. If no valid information is present, return {{}}. No explanation, just JSON:"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an information extraction system. Extract only valid, factual information. Return JSON only."},
                    {"role": "user", "content": extraction_prompt}
                ],
                temperature=0.3,
                max_tokens=200
            )
            
            import json
            result_text = response.choices[0].message.content.strip()
            
            # Try to parse JSON from response
            # Remove markdown code blocks if present
            if result_text.startswith("```"):
                parts = result_text.split("```")
                if len(parts) > 1:
                    result_text = parts[1]
                    if result_text.startswith("json"):
                        result_text = result_text[4:]
            
            result_text = result_text.strip()
            
            try:
                extracted = json.loads(result_text)
                # Filter out empty values
                extracted = {k: v for k, v in extracted.items() if v and v != "" and v != "null"}
                return extracted if extracted else None
            except json.JSONDecodeError:
                # If JSON parsing fails, return None
                return None
                
        except Exception as e:
            print(f"[Extraction Error] {e}")
            return None
    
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

