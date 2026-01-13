# Quick Start Guide

## 🚀 Get Started in 3 Steps

### Step 1: Add Your Gemini API Key

1. Get a Gemini API key from [Google AI Studio](https://makersuite.google.com/app/apikey)

2. Copy `.env.example` to create `.env`:
   ```bash
   cp .env.example .env
   ```

3. Edit `.env` and add your key:
   ```
   GEMINI_API_KEY=your-actual-api-key-here
   ```

### Step 2: Install Dependencies

```bash
py -m pip install fastapi uvicorn pydantic pydantic-settings langgraph langchain langchain-google-genai google-generativeai httpx python-dotenv
```

### Step 3: Run the Test

```bash
py test_negotiation.py
```

You should see:
- ✅ Negotiation workflow executing
- 🏆 Top 3 resort offers with scores
- 💡 LLM-generated explanation

---

## 🌐 Run the API Server

```bash
py run_server.py
```

Then visit:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

## 📝 Try the API

### Example: Natural Language Request

```bash
curl -X POST http://localhost:8000/api/v1/negotiations/natural \
  -H "Content-Type: application/json" \
  -d '{
    "traveler_id": "user-123",
    "request": "I want a beach resort in Bali for 7 nights"
  }'
```

---

## 🐳 Optional: Start Docker Services

For full functionality with OpenSearch, Redis, etc.:

```bash
docker-compose up -d
```

Services:
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
- OpenSearch: `localhost:9200`
- OpenSearch Dashboards: `localhost:5601`
- MinIO: `localhost:9000`
- Jaeger: `localhost:16686`

---

## 🧪 Test Without LLM

To test the fallback behavior:

1. Edit `.env`:
   ```
   LLM_ENABLED=false
   ```

2. Run test again:
   ```bash
   py test_negotiation.py
   ```

System will use rule-based logic instead of Gemini.

---

## 📚 Next Steps

1. **Review the code** - Start with `src/agents/` to see how agents work
2. **Try the API** - Use the interactive docs at `/docs`
3. **Customize** - Modify substitution strategies in `resort_agent.py`
4. **Extend** - Add OpenSearch integration for semantic search

---

## 🆘 Troubleshooting

### "Module not found" errors
```bash
# Make sure you're in the project directory
cd "c:\ALOK_LEARNING\RCI Agent Negotiation"

# Reinstall dependencies
py -m pip install --upgrade -r requirements.txt
```

### "LLM generation failed"
- Check your Gemini API key in `.env`
- Verify you have internet connection
- Check API quota at Google AI Studio

### Port 8000 already in use
```bash
# Use a different port
py -m uvicorn src.api.main:app --port 8001
```

---

## 📖 Documentation

- [README.md](file:///c:/ALOK_LEARNING/RCI%20Agent%20Negotiation/README.md) - Full documentation
- [walkthrough.md](file:///C:/Users/aloks/.gemini/antigravity/brain/3046b734-60cc-4cfa-b3b3-5cdbf51a8983/walkthrough.md) - Implementation details
- [architecture.md](file:///C:/Users/aloks/.gemini/antigravity/brain/3046b734-60cc-4cfa-b3b3-5cdbf51a8983/architecture.md) - System architecture
