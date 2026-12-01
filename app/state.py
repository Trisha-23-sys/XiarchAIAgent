from typing import TypedDict, List, Dict, Any


class AgentState(TypedDict):
    goal: str
    plan: List[str]
    observations: List[str]
    actions_taken: List[str]
    iteration: int
    status: str
    final_result: str

    selected_tool: str
    tool_input: Dict[str, Any]