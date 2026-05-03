# SchemeSarthi — AI Government Scheme Advisor

SchemeSarthi is a comprehensive, full-stack platform designed to help Indian citizens discover and apply for government schemes. By utilizing an intelligent profiling engine and real-time scheme data, it provides personalized recommendations matched to a user's unique socio-economic profile.

## Features

- **Conversational Profiling:** An interactive, chat-based UI that gracefully collects user details (age, gender, occupation, income, state, etc.).
- **AI-Powered Matching Engine:** Leverages ChromaDB for vector-based semantic search and Groq LLaMA for intelligent parsing of government criteria against user profiles.
- **Real-Time Data Integration:** Integrates seamlessly with official government APIs (`datagovindia` and NeGD/UMANG) to ensure up-to-date eligibility criteria and scheme details.
- **Premium "Dark Glassmorphism" UI:** A stunning, modern interface built with React and Vite, featuring smooth micro-animations and a sleek dark aesthetic.

## Technology Stack

- **Backend:** FastAPI, Python, ChromaDB, Groq LLaMA, Sentence-Transformers
- **Frontend:** React, Vite, Vanilla CSS
- **Data Integrations:** datagovindia, Official MyScheme Data

## Setup & Installation

### Prerequisites

- Node.js (v18+)
- Python (3.11+)

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up environment variables:
   Copy `.env.example` to `.env` and add your Groq API key:
   ```env
   GROQ_API_KEY=your_api_key_here
   DATAGOV_API_KEY=your_api_key_here
   ```
5. Run the FastAPI server:
   ```bash
   python -m uvicorn main:app --reload --port 8000
   ```

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Open your browser and navigate to `http://localhost:5173`.

## Architecture

1. **User Profile Component:** Collects profile parameters and constructs a JSON profile string.
2. **Matcher Engine:** Embeds the user profile string and queries ChromaDB (populated with official scheme data) to find the most relevant schemes.
3. **Validation Agent:** Passes the top matched schemes and the user profile to Groq LLaMA to precisely validate eligibility constraints.
4. **Presentation:** Eligible schemes are returned to the frontend along with a personalized justification ("Why You Qualify").

## License

MIT License
