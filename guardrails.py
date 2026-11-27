from typing import Any

from langchain.agents.middleware import before_agent, AgentState, hook_config
from langgraph.runtime import Runtime

banned_keywords = ["hack", "exploit", "malware", "porn"]

@before_agent(can_jump_to=["end"])
def content_filter(state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
    """Deterministic guardrail: Block requests containing banned keywords."""

    # Get the first user message
    if not state["messages"]:
        return None
    for message in reversed(state["messages"]):
        if message.type == "human":
            first_human_message = message
            break
    if not first_human_message:
        return None
    
    content = first_human_message.content.lower()
    # Check for banned keywords
    for keyword in banned_keywords:
        if keyword in content:
            # Block execution before any processing
            print(f"Banned keyword '{keyword}' found in user message.")
            return {
                "messages": [{
                    "role": "assistant",
                    "content": "I cannot process requests containing inappropriate content. Please rephrase your request."
                }],
                "jump_to": "end"
            }

    return None