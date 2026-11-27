from agents.management_research import ManagementResearchService
from langgraph.checkpoint.memory import InMemorySaver, MemorySaver


service = ManagementResearchService()
service.initialize(checkpointer=MemorySaver())

result = service.run_management_research_agent("BHEL")

print("TOOL CALLS:")
print(result["tool_calls"])

print("\nRETRIEVED EVIDENCE:")
for item in result["evidence"]:
    print(item)

