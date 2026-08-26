# Technical Support & TAM AI Tooling

This repository contains the AI tooling for the Technical Support and Technical Account Management (TAM) teams.
It provides an Intelligent Ticket Triage Agent (Task 1) and a TAM Account Health Summarizer (Task 2).

## Setup Instructions

1. Ensure you have Python 3.10+ installed.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up your environment variables:
   Copy `.env.example` to `.env` and add your `GEMINI_API_KEY`:
   ```bash
   cp .env.example .env
   # Edit .env to add your API key
   ```

## Running the Tasks

### Task 1: Ticket Triage (CLI Demo)
```bash
python src/triage.py
```

### Task 2: TAM Account Summariser (CLI Demo)
```bash
python src/tam_summariser.py
```

### Task 3: Evaluation Harness
Run the automated LLM-as-a-judge evaluation suite:
```bash
python eval_harness.py
```
This will output a report to `eval_report.md`.

### Bonus: UI Demo (Streamlit)
Run the interactive UI for a non-technical TAM or Support Agent to use:
```bash
streamlit run app.py
```

---

## Task 4: Design Note

### Failure modes
**1. Knowledge Base Retrieval Failure:** If the TF-IDF search fails to retrieve the correct document or surfaces an irrelevant one, the LLM might hallucinate a solution or provide the wrong link. *Mitigation:* Ensure a minimum similarity threshold. If no document exceeds it, explicitly instruct the LLM to skip attaching a KB doc and fallback to general support routing.

**2. LLM Hallucination / Over-promising:** In the draft response, the LLM might promise a feature delivery date or a specific SLA that violates company policy. *Mitigation:* System prompt constraints explicitly forbidding promises. Implement a secondary cheap rule-based or LLM-based output guardrail before displaying it to the user.

**3. API Rate Limits & Downtime:** The Gemini API could hit rate limits during a burst of support tickets. *Mitigation:* Implement exponential backoff, retry logic, and fallback to a deterministic, simple routing queue (e.g., keyword-based routing) when the AI service is completely unavailable.

### Latency vs quality
For Task 2 (TAM Summariser), the prompt chaining and multi-document synthesis over 90 days of tickets requires a highly capable reasoning model (like `gemini-3.1-pro-preview`). The trade-off is higher latency (5-10 seconds) for a QBR brief, which is acceptable since QBR preparation is an asynchronous, premeditated task. If latency were the hard constraint (e.g., < 1 second for live chat context), I would switch to a faster, smaller model (like `gemini-3.6-flash`), restrict the context window to only the last 3 tickets rather than 90 days, and pre-compute summaries nightly via a cron job instead of generating them on-the-fly.

### Data sensitivity
Support tickets and account configurations often contain PII (Personally Identifiable Information) and sensitive financial data (e.g., ARR). To prevent leaking this to external APIs, our design should implement a PII redaction layer *before* sending payloads to the LLM. Using a local Named Entity Recognition (NER) model like Microsoft Presidio, we can mask emails, names, and sensitive IDs. Additionally, ensuring enterprise agreements with the LLM provider (e.g., Google Cloud Vertex AI) guarantees zero data retention for model training. 

### Scaling
With 10x the ticket volume, the immediate bottleneck will be the LLM API rate limits (Tokens Per Minute and Requests Per Minute) and cost. The in-memory TF-IDF retriever for the knowledge base will also begin to consume too much memory if the knowledge base scales 10x alongside the tickets. What breaks first is the synchronous blocking calls to the LLM API. To solve this, we would move to an asynchronous event-driven architecture (using Kafka or Celery), decouple the LLM processing into background workers, and replace the in-memory RAG with a dedicated vector database like Pinecone or Milvus.
