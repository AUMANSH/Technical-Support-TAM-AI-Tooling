from pydantic import BaseModel, Field
from typing import List
from google.genai import types
from src.llm import client
from src.config import get_accounts, get_tickets
from datetime import datetime, timedelta, timezone

class AccountBrief(BaseModel):
    executive_summary: str = Field(description="A concise 3-5 sentence executive summary of the account health and status.")
    open_risks_and_flags: List[str] = Field(description="List of open risks, flagged issues, churn risks, or escalation signals. MUST include direct quotes from tickets justifying each flag.")
    recommended_talking_points: List[str] = Field(description="Actionable talking points for the TAM for the upcoming QBR.")

def get_account_tickets(account_id, tickets, days=90):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    recent_tickets = []
    for t in tickets:
        if t.get("account_id") == account_id:
            try:
                # Handle 'Z' suffix for Python fromisoformat
                created_at = datetime.fromisoformat(t["created_at"].replace("Z", "+00:00"))
                if created_at > cutoff:
                    recent_tickets.append(t)
            except Exception:
                pass
    return recent_tickets

def generate_tam_brief(account_id: str) -> AccountBrief:
    accounts = get_accounts()
    tickets = get_tickets()
    
    account_data = next((a for a in accounts if a["account_id"] == account_id), None)
    if not account_data:
        raise ValueError(f"Account {account_id} not found.")
        
    recent_tickets = get_account_tickets(account_id, tickets, days=90)
    
    # Format context for LLM
    context = f"Account Summary:\n{account_data}\n\nRecent Tickets (Last 90 days):\n"
    for t in recent_tickets:
        context += f"--- Ticket {t.get('ticket_id')} [{t.get('category')}] ---\n"
        context += f"Subject: {t.get('subject')}\nBody: {t.get('body')}\nStatus: {t.get('status')}\n\n"

    prompt = f"""
    You are an AI assistant helping a Technical Account Manager (TAM) prepare for a Quarterly Business Review (QBR).
    Based on the following structured account data and ticket history, generate a concise, actionable account brief.
    
    {context}
    
    Guidelines:
    1. Executive Summary: Provide 3-5 sentences summarizing the account's overall health, usage trends, and general sentiment.
    2. Risks and Flags: Flag ANY tickets that suggest churn risk, frustration, or escalation signals. You MUST justify each flag with a direct quote from the ticket body.
    3. Talking Points: Provide actionable recommendations and talking points for the TAM to discuss with the customer.
    """

    response = client.models.generate_content(
        model='gemini-3.6-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=AccountBrief,
            temperature=0.0  # Ensures deterministic output
        )
    )
    
    return AccountBrief.model_validate_json(response.text)

if __name__ == '__main__':
    # Sample usage
    print(generate_tam_brief("ACC-3847").model_dump_json(indent=2))
