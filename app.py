import streamlit as st
import json
from src.triage import triage_ticket
from src.tam_summariser import generate_tam_brief
from src.config import get_accounts, get_tickets

st.set_page_config(page_title="Support & TAM AI", layout="wide")

st.title("AI Tooling for Technical Support & TAM Teams")

tab1, tab2 = st.tabs(["?? Ticket Triage Agent", "?? TAM Account Summariser"])

with tab1:
    st.header("Intelligent Ticket Triage")
    st.write("Automatically classify, route, and draft responses for incoming support tickets.")
    
    sample_ticket = {
        "subject": "Unable to connect DataBridge Pro to Connectors",
        "body": "Hi team,\nWe're experiencing a critical issue with DataBridge Pro. Our Connectors pipeline has been failing since approximately yesterday morning. Error message: 'ERR_CONNECTION_TIMEOUT after 30s'\nThis is impacting 47 users in our Engineering team. We've tried restarting the service and clearing the cache but the issue persists.\nEnvironment: Production\nVersion: 3.1.2\nPlease advise urgently."
    }
    
    ticket_input = st.text_area("Raw Ticket JSON", value=json.dumps(sample_ticket, indent=2), height=250)
    
    if st.button("Triage Ticket", type="primary"):
        with st.spinner("Analyzing ticket and retrieving KB articles..."):
            try:
                result = triage_ticket(ticket_input)
                col1, col2, col3 = st.columns(3)
                col1.metric("Product Area", result.product_area)
                col2.metric("Category", result.category)
                col3.metric("Urgency", result.urgency)
                
                st.info(f"**Reasoning:** {result.reasoning}")
                
                if result.known_issue_match:
                    st.success(f"?? **Known Issue Match:** {result.relevant_doc}")
                
                st.write(f"**Suggested Routing:** {result.suggested_responder_team}")
                
                st.subheader("Draft First Response")
                st.text_area("Response", value=result.draft_response, height=150)
            except Exception as e:
                st.error(f"Error: {str(e)}")

with tab2:
    st.header("TAM Account Health Summariser")
    st.write("Generate a QBR prep brief based on account data and recent tickets.")
    
    accounts = get_accounts()
    acc_options = {f"{a['company']} ({a['account_id']})": a['account_id'] for a in accounts[:20]}
    
    selected_acc_label = st.selectbox("Select Account", options=list(acc_options.keys()))
    
    if st.button("Generate Brief", type="primary"):
        acc_id = acc_options[selected_acc_label]
        with st.spinner("Synthesizing account history and ticket sentiment..."):
            try:
                brief = generate_tam_brief(acc_id)
                st.subheader("Executive Summary")
                st.write(brief.executive_summary)
                
                st.subheader("Open Risks & Flags")
                if brief.open_risks_and_flags:
                    for risk in brief.open_risks_and_flags:
                        st.warning(risk)
                else:
                    st.success("No major risks flagged.")
                    
                st.subheader("Recommended Talking Points")
                for pt in brief.recommended_talking_points:
                    st.markdown(f"- {pt}")
            except Exception as e:
                st.error(f"Error: {str(e)}")
