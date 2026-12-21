import os
import sys
import sqlite3
from dotenv import load_dotenv
from openai import OpenAI
from IPython.display import Image, display
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain.agents import create_agent
from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend, StoreBackend
from langchain.agents.middleware import wrap_tool_call
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver, MemorySaver
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_community.utilities import GoogleSerperAPIWrapper
from langchain_core.tools import Tool
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages.utils import count_tokens_approximately
from memory_manager import MemoryManager
from langchain_core.runnables import RunnableConfig

from pydantic import BaseModel, Field
from agents.management_research import ManagementResearchService
from tools import get_company_information, get_share_price, getdatetime_now, google_search_tool, validate_company_details, get_price_history, load_portfolio
from models import Company, ResearchReport
from datetime import datetime
from pathlib import Path
import prompts
import configs
import guardrails


load_dotenv(override=True)

""" openai_client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)
messages = [{"role": "user", "content": "Say hello"}]
response = openai_client.chat.completions.create(model="gpt-5.4-nano", messages=messages) 
print(response.choices[0].message.content) """


SANDBOX_DIR = Path("sandbox").resolve()
PORTFOLIO_PATH = SANDBOX_DIR / configs.portfolio_file

sandbox = os.path.abspath("sandbox")
os.makedirs("sandbox", exist_ok=True)

summarization_middleware = SummarizationMiddleware(
    model=configs.WORKING_MODEL,
    trigger=("tokens", 2000),
    keep=("messages", 10)
)


def create_management_research_tool(checkpointer, backend):

    @tool
    def run_management_research_tool(
        ticker: str,
        config: RunnableConfig
        ) -> dict:
        """Research a company's management integrity, capabilities and corporate governance for the given stock ticker.
        
            Input: ticker of the company
        """

        management_research_service = ManagementResearchService()
        management_research_service.initialize(checkpointer=checkpointer, backend=backend)
        result = management_research_service.run_management_research_agent(ticker)

        return {
            "output": result["output"]
        }

    return run_management_research_tool

def initialize_agent() -> tuple[sqlite3.Connection, object]:
    try:
        conn = sqlite3.connect("stock_research_checkpoints.db", check_same_thread=False)
        sqllite_checkpointer = SqliteSaver(conn)
        llm_backend = FilesystemBackend(root_dir=sandbox, virtual_mode=True)
        management_research_tool = create_management_research_tool(sqllite_checkpointer, llm_backend)
        llm_model = ChatOpenAI(model=configs.WORKING_MODEL, use_responses_api=True)
        llm_agent = create_deep_agent(
            model=llm_model, 
            tools=[get_share_price, get_company_information, get_price_history, 
                   load_portfolio, google_search_tool, getdatetime_now,
                   management_research_tool],
            system_prompt=prompts.system_prompt.format(PORTFOLIO_PATH=PORTFOLIO_PATH) + prompts.memory_instructions,
            checkpointer=sqllite_checkpointer,
            subagents=[
                prompts.stock_filter_subagent, 
                #prompts.management_research_subagent,
                prompts.report_writer_subagent
            ],
            backend=FilesystemBackend(root_dir=sandbox, virtual_mode=True),
            skills=["/skills/"],
            memory=["/memories/AGENTS.md"],
            middleware=[
                summarization_middleware,
                guardrails.content_filter
            ]
        )
        # graph_file=Path("sandbox\\llm_graph.png")
        # graph_file.unlink(missing_ok=True)
        # png_bytes = llm_agent.get_graph().draw_mermaid_png()
        # with open(graph_file, "wb") as f:
        #    f.write(png_bytes)
    except:
        conn.close()
        raise

    return conn, llm_agent

def doResearch(ticker: str | None = None) -> str:
    sqllite_connection, llm_agent = initialize_agent()
    try:
        ticker = ticker or configs.ticker
        config = {"configurable" : {"thread_id": f"stock-research-{ticker}"}}
        agent_response = llm_agent.invoke(
            {
                "messages" : {
                    "role": "user", 
                    "content": prompts.single_stock_researcher.format(ticker=ticker)
                },
                "pinned_skills": ["stock-analysis"],
                "skills_metadata": None
            },
            config=config
        )

        state = llm_agent.get_state(config)
        saved_messages = state.values.get("messages", [])
        print("Message count:", len(saved_messages))
        print("Approximate tokens:", count_tokens_approximately(saved_messages) )

        # Automatically save a summary if the conversation is large.
        # MemoryManager.persist_summary_if_needed(
        #     agent=llm_agent,
        #     config=config,
        #     llm_model=llm_model,
        #     sandbox=SANDBOX_DIR,
        # )

        tools_used = [tc["name"] 
                    for m in agent_response["messages"] 
                        for tc in (getattr(m, "tool_calls", []) 
                                or [])
                    ]
        print("Tools used in the agent call: ", tools_used)


        result = agent_response["messages"][-1]
        print('==RAW RESULT==')
        print(result.content)
        print('==END==')
        return result.content

    finally:
        sqllite_connection.close()

def doChat(user_input: str | None = None, session_id: str = "research-chat") -> str | None:
    sqllite_connection, llm_agent = initialize_agent()
    try:
        config = {"configurable" : {"thread_id": session_id}}

        def send_message(message: str) -> str:
            agent_response = llm_agent.invoke(
                {
                    "messages" : {
                        "role": "user", 
                        "content": message
                    }
                },
                config=config
            )
            result = agent_response["messages"][-1]
            print('==RAW RESULT==')
            print(result.content)
            print('==END==')
            return result.content

        if user_input is not None:
            return send_message(user_input)
        while True:
            user_input = input("Enter your message (or type 'quit' or 'exit' to exit): ")
            if user_input.lower() in ["quit", "exit"]:
                break
            send_message(user_input)

    finally:
        sqllite_connection.close()

if __name__ == "__main__":
    #doChat()
    doResearch()
