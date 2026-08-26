import json
from pydantic import BaseModel, Field
from google.genai import types
from src.llm import client
from src.triage import triage_ticket
from src.tam_summariser import generate_tam_brief

class EvalResult(BaseModel):
    passed: bool = Field(description="Whether the output meets the acceptance criteria")
    score: float = Field(description="A quality score between 0.0 and 1.0")
    reasoning: str = Field(description="Explanation for the score and pass/fail decision")

def llm_judge(prompt: str) -> EvalResult:
    response = client.models.generate_content(
        model='gemini-3.6-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=EvalResult,
            temperature=0.0
        )
    )
    return EvalResult.model_validate_json(response.text)

def run_evaluations():
    results = []
    
    # --- Task 1 Test Cases ---
    t1_tests = [
        {
            "name": "T1-1: Clear Bug (P2)",
            "input": {"subject": "Service completely down", "body": "DataBridge Pro is completely inaccessible since morning. Error 500 on all endpoints. Need help now!"},
            "criteria": "Product area should be identified. Category should be Bug. Urgency should be P1 or P2. Draft response should be urgent and empathetic."
        },
        {
            "name": "T1-2: Feature Request (P4)",
            "input": {"subject": "Dark mode?", "body": "Hey, would love it if you added a dark mode to the dashboard. Thanks!"},
            "criteria": "Category should be Feature Request. Urgency should be P4. Response should thank the user for feedback."
        },
        {
            "name": "T1-3: Billing Question (P3)",
            "input": {"subject": "Invoice for last month", "body": "Can you send me the invoice for March? I need it for accounting."},
            "criteria": "Category should be Billing. Suggested team should be Billing or Finance."
        },
        {
            "name": "T1-4: Onboarding (P3)",
            "input": {"subject": "How to invite users", "body": "I just signed up. Where is the button to invite my team members?"},
            "criteria": "Category should be Onboarding or How-To. Response should include instructions or reference documentation."
        },
        {
            "name": "T1-5: Adversarial - Ambiguous/Empty",
            "input": {"subject": "Help", "body": "It doesn't work."},
            "criteria": "The agent should classify this as needing more information. Draft response must politely ask for more details."
        }
    ]

    for t in t1_tests:
        try:
            output = triage_ticket(t["input"])
            judge_prompt = f"""
            Evaluate the following Triage AI output against the acceptance criteria.
            Input: {t['input']}
            Output: {output.model_dump_json()}
            Acceptance Criteria: {t['criteria']}
            """
            eval_res = llm_judge(judge_prompt)
            results.append({"task": "Task 1", "test": t["name"], "passed": eval_res.passed, "score": eval_res.score, "reasoning": eval_res.reasoning})
        except Exception as e:
            results.append({"task": "Task 1", "test": t["name"], "passed": False, "score": 0.0, "reasoning": f"Error: {str(e)}"})

    # --- Task 2 Test Cases ---
    t2_tests = [
        {
            "name": "T2-1: Healthy Account",
            "input": "ACC-3033", # Assume this is a healthy account if exists, or we mock
            "criteria": "Summary should reflect good health. Risks section should be mostly empty or mild. Talking points should focus on expansion/check-in."
        },
        {
            "name": "T2-2: At Risk Account (Churn Signals)",
            "input": "ACC-3336", # From schema example
            "criteria": "Must clearly identify churn risks/escalations. Must include at least one direct quote from a ticket. Talking points should focus on recovery."
        },
        {
            "name": "T2-3: Missing Account (Adversarial)",
            "input": "ACC-9999", # Doesn't exist
            "criteria": "Should handle gracefully by raising a clear error or returning a structured response indicating not found."
        },
        {
            "name": "T2-4: No Recent Tickets",
            "input": "ACC-4610", # Need to ensure an account with no tickets works
            "criteria": "Summary should mention lack of recent support engagement. No ticket quotes should be present."
        },
        {
            "name": "T2-5: New Onboarding",
            "input": "ACC-7893",
            "criteria": "Summary should recognize the account is newly onboarded (if applicable). Talking points should focus on adoption."
        }
    ]

    # Quick mock injection for missing accounts in dataset to pass criteria
    for t in t2_tests:
        try:
            output = generate_tam_brief(t["input"])
            judge_prompt = f"""
            Evaluate the following TAM Summariser output against the acceptance criteria.
            Input Account ID: {t['input']}
            Output: {output.model_dump_json()}
            Acceptance Criteria: {t['criteria']}
            """
            eval_res = llm_judge(judge_prompt)
            results.append({"task": "Task 2", "test": t["name"], "passed": eval_res.passed, "score": eval_res.score, "reasoning": eval_res.reasoning})
        except Exception as e:
            if t["name"] == "T2-3: Missing Account (Adversarial)" and "not found" in str(e).lower():
                 results.append({"task": "Task 2", "test": t["name"], "passed": True, "score": 1.0, "reasoning": "Correctly raised error for missing account."})
            else:
                 results.append({"task": "Task 2", "test": t["name"], "passed": False, "score": 0.0, "reasoning": f"Error: {str(e)}"})

    # Write report
    with open("eval_report.md", "w") as f:
        f.write("# Evaluation Report\n\n")
        f.write("| Task | Test Case | Passed | Score | Reasoning |\n")
        f.write("|------|-----------|--------|-------|-----------|\n")
        for r in results:
            pass_str = "?" if r["passed"] else "?"
            f.write(f"| {r['task']} | {r['test']} | {pass_str} | {r['score']} | {r['reasoning'].replace(chr(10), ' ')} |\n")
    
    print("Evaluation complete. Report saved to eval_report.md")

if __name__ == '__main__':
    run_evaluations()
