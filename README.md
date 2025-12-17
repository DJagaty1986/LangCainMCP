# Sales Enablement AI Application

A comprehensive AI-powered sales enablement platform that leverages LangChain, FastAPI/MCP server, and LLaMA-3 to provide intelligent sales insights, document search, and financial data analysis.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           STREAMLIT FRONTEND                                │
│                        (Hosted on Streamlit Cloud)                          │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │ HTTP/REST API
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         FASTAPI/MCP SERVER                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      INPUT GUARDRAILS                                │   │
│  │    • Query validation  • Content filtering  • Context checking      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                  │                                          │
│                                  ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                       ROUTER AGENT                                   │   │
│  │    • Query classification  • Agent selection  • Response compose     │   │
│  │    • Uses ReAct framework for reasoning and action                   │   │
│  └───────────────┬─────────────────────────────────┬───────────────────┘   │
│                  │                                 │                        │
│      ┌───────────▼───────────┐       ┌────────────▼────────────┐           │
│      │   SQL SEARCH AGENT    │       │  DOCUMENT SEARCH AGENT  │           │
│      │   • Query generation  │       │  • RAG retrieval        │           │
│      │   • Snowflake SQL     │       │  • PDF/doc search       │           │
│      └───────────┬───────────┘       └─────────────────────────┘           │
│                  │                                                          │
│      ┌───────────▼───────────┐                                             │
│      │  SQL EXECUTION AGENT  │                                             │
│      │  • Execute on Snowflake│                                            │
│      │  • Return results      │                                            │
│      └───────────────────────┘                                             │
│                                  │                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      OUTPUT GUARDRAILS                               │   │
│  │    • Response validation  • PII filtering  • Quality checks         │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
          ┌───────────────────────┼───────────────────────┐
          ▼                       ▼                       ▼
    ┌──────────┐          ┌──────────────┐        ┌─────────────┐
    │ SNOWFLAKE│          │  VECTOR DB   │        │  LLAMA-3    │
    │ Database │          │  (ChromaDB)  │        │ (HuggingFace)│
    └──────────┘          └──────────────┘        └─────────────┘
```

## 📁 Repository Structure

```
sales-enablement-ai/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── docker-compose.yml           # Docker compose for local testing
├── .env.example                 # Environment variables template
├── .github/
│   └── workflows/
│       └── ci.yml              # GitHub Actions CI/CD
├── docs/
│   ├── architecture.md         # Detailed architecture documentation
│   ├── setup.md               # Setup instructions
│   ├── api.md                 # API documentation
│   └── security.md            # Security considerations
├── frontend/
│   ├── app.py                 # Main Streamlit application
│   ├── components/            # UI components
│   ├── utils/                 # Frontend utilities
│   └── requirements.txt       # Frontend dependencies
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application entry
│   │   ├── config.py         # Configuration management
│   │   ├── agents/           # Agent implementations
│   │   ├── tools/            # MCP tools
│   │   ├── models/           # Pydantic models
│   │   ├── middleware/       # Guardrails middleware
│   │   └── core/             # Core utilities
│   └── requirements.txt      # Backend dependencies
├── llm/
│   ├── llm_config.py         # LLM configuration
│   ├── prompts/              # Prompt templates
│   └── model_loader.py       # Model loading utilities
├── data/
│   ├── pdfs/                 # Sample PDF documents
│   └── synthetic/            # Synthetic data files
├── infra/
│   ├── snowflake_config.py   # Snowflake configuration
│   └── secrets.md            # Secrets management guide
├── scripts/
│   ├── setup_db.py           # Database setup script
│   ├── seed_data.py          # Data seeding script
│   └── deploy.sh             # Deployment script
└── tests/
    ├── unit/                 # Unit tests
    └── integration/          # Integration tests
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Docker & Docker Compose (optional, for local testing)
- Snowflake account (for SQL execution)
- Hugging Face API token (for LLaMA-3)

### Environment Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-org/sales-enablement-ai.git
   cd sales-enablement-ai
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

5. **Set up the database:**
   ```bash
   python scripts/setup_db.py
   python scripts/seed_data.py
   ```

### Running Locally

1. **Start the backend server:**
   ```bash
   cd backend
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Start the frontend (in a new terminal):**
   ```bash
   cd frontend
   streamlit run app.py
   ```

3. **Access the application:**
   - Frontend: http://localhost:8501
   - API Docs: http://localhost:8000/docs

### Using Docker Compose

```bash
docker-compose up --build
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `HUGGINGFACE_API_TOKEN` | Hugging Face API token for LLaMA-3 | Yes |
| `SNOWFLAKE_ACCOUNT` | Snowflake account identifier | Yes |
| `SNOWFLAKE_USER` | Snowflake username | Yes |
| `SNOWFLAKE_PASSWORD` | Snowflake password | Yes |
| `SNOWFLAKE_WAREHOUSE` | Snowflake warehouse name | Yes |
| `SNOWFLAKE_DATABASE` | Snowflake database name | Yes |
| `SNOWFLAKE_SCHEMA` | Snowflake schema name | Yes |
| `CHROMA_PERSIST_DIR` | ChromaDB persistence directory | No |
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | No |

## 📊 Features

### 1. SQL Search Agent
- Generates optimized Snowflake SQL queries
- Supports financial data queries (revenue, bookings, expenses, margins)
- Returns structured tabular data

### 2. Document Search Agent
- RAG-based document retrieval
- Searches SOWs, Proposals, Service Offerings, Solution Accelerators
- Returns relevant excerpts with citations

### 3. Router Agent
- Intelligent query classification
- Multi-agent orchestration
- Response composition and formatting

### 4. Guardrails
- Input validation and content filtering
- Output quality checks and PII filtering
- Context-aware response generation

## 📈 Sample Queries

```
"What was the total revenue for Q3 2024?"
"Show me the top 5 clients by booking value"
"Find proposals related to cloud migration"
"What are our service offerings for data analytics?"
"Compare margins across product lines for the last quarter"
```

## 🔒 Security Considerations

- All API endpoints require authentication
- Secrets are managed via environment variables
- PII is automatically redacted from responses
- Snowflake connections use encrypted channels
- See `docs/security.md` for detailed security guidelines

## 🧪 Testing

```bash
# Run unit tests
pytest tests/unit -v

# Run integration tests
pytest tests/integration -v

# Run all tests with coverage
pytest --cov=backend --cov-report=html
```

## 🚢 Deployment

### Streamlit Cloud

1. Push your code to GitHub
2. Go to [Streamlit Cloud](https://streamlit.io/cloud)
3. Connect your repository
4. Set environment variables in the dashboard
5. Deploy!

See `docs/setup.md` for detailed deployment instructions.

## 📝 License

MIT License - see LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📧 Support

For questions or issues, please open a GitHub issue or contact the development team.
