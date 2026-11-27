# evaluation/targets.py

# Replace these imports with the actual execution
# functions or standalone runnables in your project.
#from agents.stock_filter import run_stock_filter_agent
#from agents.report_writer import run_report_writer_agent

from langgraph.checkpoint.memory import InMemorySaver, MemorySaver
from agents.management_research import ManagementResearchService



# def run_stock_filter(inputs: dict) -> dict:
#     result = run_stock_filter_agent(inputs)

#     return {
#         "output": result["output"],
#         "qualifying_tickers": result.get(
#             "qualifying_tickers", []
#         ),
#         "tool_calls": result.get("tool_calls"),
#     }


def run_management_research(inputs: dict) -> dict:

    ticker = inputs.get("company ticker")
    management_research_service = ManagementResearchService()
    management_research_service.initialize(checkpointer=MemorySaver())
    result = management_research_service.run_management_research_agent(ticker)
    
    return {
        "output": result["output"],
        "evidence": result["evidence"],
        "tool_calls": result.get("tool_calls"),
    }


# def run_report_writer(inputs: dict) -> dict:
#     result = run_report_writer_agent(inputs)

#     return {
#         "output": result["output"],
#         "tool_calls": result.get("tool_calls"),
#     }