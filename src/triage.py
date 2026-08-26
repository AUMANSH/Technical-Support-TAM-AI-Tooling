import json
from pydantic import BaseModel, Field
from google.genai import types
from src.llm import client
from src.rag import kb_retriever

class TriageOutput(BaseModel):
    product_area: str = Field(description="The product area the ticket belongs to")
    category: str = Field(description="The issue category (e.g., Bug, Feature Request, How-To, etc.)")
    urgency: str = Field(description="Urgency tier from P1 to P4")
    reasoning: str = Field(description="Explanation for the classification and urgency")
    known_issue_match: bool = Field(description="Whether the ticket matches a known issue in the knowledge base")
    relevant_doc: str = Field(description="The filename (leave empty string if none) or snippet of the relevant knowledge base doc, if any")
    suggested_responder_team: str = Field(description="The team that should handle this ticket (e.g., L1 Support, L2 Support, Engineering)")
    draft_response: str = Field(description="A draft first-response message to the customer")

def triage_ticket(ticket_input) -> TriageOutput:
    if isinstance(ticket_input, str):
        try:
            ticket_data = json.loads(ticket_input)
            ticket_text = f"Subject: {ticket_data.get('subject', '')}\n\nBody: {ticket_data.get('body', '')}"
        except json.JSONDecodeError:
            ticket_text = ticket_input
    elif isinstance(ticket_input, dict):
        ticket_text = f"Subject: {ticket_input.get('subject', '')}\n\nBody: {ticket_input.get('body', '')}"
    else:
        raise ValueError("Invalid ticket input format")

    # Retrieve relevant KB docs
    retrieved_docs = kb_retriever.retrieve(ticket_text, top_k=2)
    kb_context = ""
    if retrieved_docs:
        kb_context = "\n\nKnowledge Base Context:\n" + "\n---\n".join([f"Doc: {d['file']} ({d['category']})\n{d['content']}" for d in retrieved_docs])

    prompt = """
    You are an intelligent support ticket triage assistant.
    Analyze the incoming support ticket and output a structured triage assessment.
    
    Ticket:
    {ticket_text}
    {kb_context}
    
    Determine the category (Bug, Feature Request, How-To, Performance, Billing, Integration, Onboarding, Data Loss), 
    and urgency (P1 to P4).
    If the ticket matches the Knowledge Base Context, mark known_issue_match as true and provide the relevant doc filename.
    Draft a polite, professional first response message to the customer.
    """

    response = client.models.generate_content(
        model='gemini-3.6-flash',
        contents=prompt.replace('{ticket_text}', ticket_text).replace('{kb_context}', kb_context),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TriageOutput,
            temperature=0.2
        )
    )
    
    return TriageOutput.model_validate_json(response.text)

if __name__ == '__main__':
    # Sample usage
    sample_ticket = {
        "subject": "Unable to connect DataBridge Pro to Connectors",
        "body": "Hi team, We're experiencing a critical issue with DataBridge Pro. Our Connectors pipeline has been failing since approximately yesterday morning. Error message: 'ERR_CONNECTION_TIMEOUT after 30s'. This is impacting 47 users in our Engineering team. We've tried restarting the service and clearing the cache but the issue persists. Environment: Production Version: 3.1.2 Please advise urgently."
    }
    result = triage_ticket(sample_ticket)
    print(result.model_dump_json(indent=2))
