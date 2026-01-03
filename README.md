# Pharmesol Inbound Sales Agent

A text-based simulation of an inbound sales agent for pharmacies calling via phone number. The system uses OpenAI's GPT models to handle natural conversations, identify pharmacies, collect information, and manage follow-up actions.

## Features

- **Pharmacy Identification**: Automatically identifies pharmacies using phone numbers via API integration
- **Intelligent Conversation**: Uses OpenAI GPT-4o-mini for natural, context-aware conversations
- **Information Collection**: Conversationally collects complete pharmacy information for unrecognized pharmacies
- **CRM Storage**: Automatically saves new pharmacy contacts to a local JSON database
- **Follow-Up Tools**: Mock implementations for email follow-up and callback scheduling
- **Conversation Management**: Single LLM call handles response generation, data extraction, tool detection, and completion analysis

## Architecture

The system uses a single LLM call per user message that returns structured JSON with:
- **Response**: Natural conversational text to display to the user
- **data**: Extracted information (pharmacy name, contact person, email, address, Rx volume)
- **tool**: Detected action requests (email_followup, callback, or null)
- **is_over**: Boolean indicating if the conversation should end

## Setup

### Prerequisites

- Python 3.8 or higher
- OpenAI API key

### Installation

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment variables**:
   Create a `.env` file in the project root:
   ```
   OPENAI_API_KEY=sk-your-actual-openai-api-key-here
   ```
   
   **Important**: 
   - No spaces before or after the `=` sign
   - No quotes around the value
   - The `.env` file is already in `.gitignore` for security

## Usage

### Streamlit Web Application (Recommended)

Launch the interactive web interface:
```bash
streamlit run app.py
```

Features:
- Interactive chat interface
- Real-time conversation display
- Visual feedback for collected information
- CRM contact management
- Email and callback logs

### Command Line Interface

Run the text-based simulation:
```bash
python main.py
```

When prompted, enter a phone number (or press Enter to use the default mock number `+1-555-123-4567`).

### Testing

Run API integration tests:
```bash
python tests/test_api.py
```

## How It Works

### Call Flow

1. **Call Initialization**
   - System attempts to identify pharmacy using provided phone number via API
   - If found: Greets pharmacy by name, references known information (location, Rx volume)
   - If not found: Begins conversational information collection

2. **Conversation Loop**
   - Each user message triggers a single LLM call
   - LLM returns structured JSON with response, extracted data, tool detection, and completion status
   - System updates conversation history and collected information
   - If `is_over` is true, conversation ends and contact is saved (if applicable)

3. **Information Collection** (for new pharmacies)
   - Conversationally collects:
     - Pharmacy name
     - Contact person name
     - Email address
     - Address/location (city, state)
     - Rx volume/prescription count
   - Uses collected information in subsequent responses
   - Automatically saves to CRM when call ends

4. **Tool Detection**
   - **Email Follow-up**: Detects email requests, collects email if missing, sends follow-up, ends call
   - **Callback**: Detects callback requests, schedules callback, ends call immediately

5. **Conversation Completion**
   - LLM analyzes if conversation should end based on context
   - Sets `is_over: true` when conversation reaches natural conclusion
   - Automatically saves collected information before ending

## API Integration

The system integrates with:
- **Pharmacy API**: `https://67e14fb758cc6bf785254550.mockapi.io/pharmacies`
  - Used to identify pharmacies by phone number
  - Returns pharmacy information (name, location, Rx volume)

## Project Structure

```
Ph-int/
├── app.py                  # Streamlit web application
├── main.py                 # Command-line simulation script
├── requirements.txt        # Python dependencies
├── .env                   # Environment variables (create this)
├── .gitignore            # Git ignore file
├── README.md             # This file
├── src/                   # Core application modules
│   ├── __init__.py
│   ├── sales_agent.py     # Sales agent conversation handler
│   ├── pharmacy_api.py    # Pharmacy API integration
│   ├── crm_storage.py     # CRM storage for contacts
│   └── followup_tools.py  # Mock follow-up tools
├── tests/                 # Test files
│   ├── __init__.py
│   └── test_api.py        # API integration tests
└── data/                  # Data files (auto-created)
    └── new_pharmacy_contacts.json  # Saved contacts
```

## CRM Storage

New pharmacy contacts are automatically saved to `data/new_pharmacy_contacts.json` when:
- A new caller (not in the API) completes a conversation
- At least the pharmacy name has been collected
- The call ends (either via `is_over: true` or explicit exit commands)

### Stored Information

- Phone number
- Pharmacy name
- Contact person name
- Email address
- Address/location
- Rx volume
- Timestamp of creation

## Commands

### During Conversation

- Type `exit`, `quit`, `end call`, or `goodbye` to manually end the call
- Mention "email" or "follow-up" to trigger email follow-up
- Mention "callback" or "call back" to schedule a callback

### Streamlit Interface

- **Start Call**: Enter phone number and click "Start Call"
- **End Call**: Click "End Call" button
- **Save Contact**: Manual save button available in sidebar
- **Quick Actions**: Buttons for email follow-up and callback requests

## Technical Details

### LLM Configuration

- **Model**: GPT-4o-mini
- **Temperature**: 0.7 (for conversational responses)
- **Max Tokens**: 400 (per response)
- **Response Format**: Structured JSON with Response, data, tool, and is_over fields

### Conversation Management

- Full conversation history maintained for context
- Dynamic system prompts based on collected information
- Robust JSON extraction from LLM responses
- Automatic conversation completion detection

## Dependencies

- `openai>=1.0.0` - OpenAI API client
- `python-dotenv>=1.0.0` - Environment variable management
- `requests>=2.31.0` - HTTP requests for API integration
- `streamlit>=1.28.0` - Web application framework

## License

This is a take-home implementation project.

## Notes

- Follow-up tools (email and callback) are mocked implementations for demonstration
- The system is designed for simulation purposes, not production use
- API integration uses a mock API endpoint for pharmacy identification
