import uuid

from deepagents import create_deep_agent
from langchain.messages import AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
import configs
import prompts
import json

# Reuse your existing LLM instance.
# This should be the same model configuration used by
# your main Deep Agent.
class ManagementResearchService:
    def __init__(self):
        self.llm_model = ChatOpenAI(model=configs.WORKING_MODEL, use_responses_api=True)

    def initialize(self, checkpointer=None, backend=None):
        self.agent = self.create_management_research_agent(
            model=self.llm_model,
            backend=backend,
            checkpointer=checkpointer
        )

    def create_management_research_agent(self, model, backend=None, checkpointer=None):
        """
        Creates a standalone management research agent
        using the existing subagent configuration.
        """
        config = prompts.management_research_subagent

        agent = create_deep_agent(
            model=model,
            tools=config["tools"],
            system_prompt=config["system_prompt"],
            skills=config.get("skills", []),
            backend=backend,
            checkpointer=checkpointer,
        )

        return agent


    def run_management_research_agent(self, ticker: str) -> dict:

        if self.agent is None:
                raise RuntimeError("Agent is not initialized")

        task = f"""
        Conduct management research for ticker: {ticker}

        Research requirement:
        Assess management integrity, capabilities and corporate governance of the company.

        Verify findings using credible sources.
        Check recent credit ratings.
        Read recent announcements of the company.
        Distinguish verified facts from assessments.
        Do not invent missing information.
        """

        config = {"configurable" : {"thread_id": f"management-research-{ticker}-{uuid.uuid4()}"}}
        # Execute the standalone agent.
        result = self.agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": task,
                    }
                ]
            },
            config=config,
        )

        # Extract final response.
        messages = result["messages"]
        final_message = next(
            (
                message for message in reversed(messages)
                if isinstance(message, AIMessage) and not message.tool_calls
            ),
            None
        )
        if final_message is None:
            raise RuntimeError("Management research agent returned no final response")

        # Capture tool activity for additional evaluation.
        tool_calls = [
            call["name"]
            for message in messages
            for call in (getattr(message, "tool_calls", None) or [])
        ]

        # Map tool call IDs to tool names
        tool_call_names = {
            call["id"]: call["name"]
            for message in messages
            if isinstance(message, AIMessage)
            for call in (message.tool_calls or [])
        }

        # Capture evidence returned by RAG
        retrieved_evidence = []
        for message in messages:
            if not isinstance(message, ToolMessage):
                continue
            tool_name = (message.name or tool_call_names.get(message.tool_call_id))

            if tool_name == "search_company_documents":
                evidence = self._parse_tool_content(message.content)
                retrieved_evidence.extend(evidence)

        return {
            "output": final_message.content,
            "evidence": retrieved_evidence,
            "tool_calls": tool_calls,
        }


    def _parse_tool_content(self, content):
        """
        Convert ToolMessage content into a list of evidence dictionaries.
        """

        if isinstance(content, str):
            try:
                parsed = json.loads(content)
                return self._parse_tool_content(parsed)
            except json.JSONDecodeError:
                return [{"text": content}]

        if isinstance(content, dict):
            return [content]

        if isinstance(content, list):
            evidence = []

            for item in content:
                if isinstance(item, dict) and isinstance(item.get("text"), str):
                    evidence.extend(
                        self._parse_tool_content(item["text"])
                    )
                elif isinstance(item, dict):
                    evidence.append(item)
                else:
                    evidence.append({"text": str(item)})

            return evidence

        return [{"text": str(content)}]