# Pharmesol Inbound Sales Agent Simulation

A text-based simulation of an inbound sales agent for pharmacies calling via a phone number listed on the website.

## Features

- **Pharmacy Identification**: Automatically identifies pharmacies using phone numbers via API integration
- **Intelligent Conversation**: Uses OpenAI to handle natural conversations with pharmacies
- **Context-Aware**: References known pharmacy information (name, location, Rx volume) when available
- **Information Collection**: Conversationally collects complete pharmacy information (name, contact person, email, address, Rx volume) for unrecognized pharmacies
- **CRM Storage**: Automatically saves new pharmacy contacts to a local JSON database
- **Follow-Up Tools**: Mock implementations for email follow-up and callback scheduling
- **Safe Responses**: Handles out-of-scope questions appropriately

## Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Create `.env` file**:
   Create a `.env` file in the project root with the following format (no quotes, no spaces around the `=`):
   ```
   OPENAI_API_KEY=sk-your-actual-openai-api-key-here
   ```
   
   **Important**: 
   - No spaces before or after the `=` sign
   - No quotes around the value
   - Replace `sk-your-actual-openai-api-key-here` with your actual OpenAI API key
   - The `.env` file is already in `.gitignore` to keep your API key secure
   
   Example of what it should look like:
   ```
   OPENAI_API_KEY=sk-proj-abc123xyz789...
   ```

## Usage

### Streamlit Web App (Recommended)
```bash
streamlit run app.py
```

### Command Line Interface
```bash
python main.py
```

When prompted, enter a phone number (or press Enter to use the default mock number `+1-555-123-4567`).

### Running Tests
```bash
python tests/test_api.py
```

## How It Works

1. **Call Start**: The system attempts to identify the pharmacy using the provided phone number via the API
2. **If Recognized**: 
   - Greets pharmacy by name
   - References location and Rx volume
   - Maintains context throughout conversation
3. **If Not Recognized**:
   - Conversationally collects complete pharmacy information:
     - Pharmacy name
     - Contact person name
     - Email address
     - Address/location (city, state)
     - Rx volume/prescription count
   - Uses collected information in subsequent responses
   - Automatically saves contact to CRM database when call ends
4. **Conversation**: Uses OpenAI GPT to handle natural conversation flow
5. **Follow-Ups**: Supports mock email follow-up and callback scheduling commands

## Commands

During conversation:
- Type `exit`, `quit`, `end call`, or `goodbye` to end the call
- Mention "email" or "follow-up" to trigger email follow-up
- Mention "callback" or "call back" to schedule a callback

## API

The system integrates with:
- **Pharmacy API**: `https://67e14fb758cc6bf785254550.mockapi.io/pharmacies`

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
- The call ends (user types exit/quit/goodbye)

The stored information includes:
- Phone number
- Pharmacy name
- Contact person name
- Email address
- Address/location
- Rx volume
- Timestamp of creation

## Running the Application

### Streamlit Web App (Recommended)
```bash
streamlit run app.py
```

### Command Line Interface
```bash
python main.py
```

### Running Tests
```bash
python tests/test_api.py
```

