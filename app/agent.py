from datetime import date

from langgraph.graph import StateGraph, END

from app.state import AgentState
from app.llm import get_llm

from tools.search_tool import web_search
from tools.calculator_tool import calculator


llm = get_llm()

tools = [web_search, calculator]
llm_with_tools = llm.bind_tools(tools)

MAX_TOOL_CALLS = 3
MAX_ITERATIONS = 10


# ============================================================
# PLANNING
# ============================================================

def create_plan(state: AgentState):

    goal = state["goal"]
    current_date = date.today().isoformat()

    try:

        prompt = f"""
You are the planning component of an autonomous AI agent.

Today's date is {current_date}.

User goal:
{goal}

Create a short practical execution plan for achieving this goal.

The plan should contain 2 to 5 concrete steps.

Do not perform the task yet.
Do not search the web.
Do not invent results.

Return ONLY the plan as a numbered list.
"""

        response = llm.invoke(prompt)

        plan_text = response.content

        plan = []

        for line in plan_text.splitlines():

            line = line.strip()

            if not line:
                continue

            if line[0].isdigit():

                parts = line.split(".", 1)

                if len(parts) == 2:

                    step = parts[1].strip()

                    if step:
                        plan.append(step)

        if not plan:
            plan = [plan_text.strip()]

        print("\n[PLAN]")

        for index, step in enumerate(plan, start=1):
            print(f"{index}. {step}")

        return {
            "plan": plan,
            "status": "planning_complete",
            "iteration": state.get("iteration", 0) + 1
        }

    except Exception as e:

        print(f"\n[ERROR] Planning failed: {str(e)}")

        return {
            "plan": ["Understand the goal and execute the most appropriate available tool."],
            "status": "planning_complete",
            "iteration": state.get("iteration", 0) + 1
        }


# ============================================================
# AGENT REASONING + TOOL SELECTION
# ============================================================

def agent_node(state: AgentState):

    goal = state["goal"]
    plan = state.get("plan", [])
    observations = state.get("observations", [])
    actions = state.get("actions_taken", [])

    tool_count = len(observations)
    iteration = state.get("iteration", 0)

    current_date = date.today().isoformat()

    # --------------------------------------------------------
    # SAFETY: MAX ITERATIONS
    # --------------------------------------------------------

    if iteration >= MAX_ITERATIONS:

        print("\n[SAFETY] Maximum iteration limit reached.")

        final_prompt = f"""
You are the final-answer component of an autonomous AI agent.

Today's date:
{current_date}

USER GOAL:
{goal}

EXECUTION PLAN:
{plan}

AVAILABLE OBSERVATIONS:
{observations}

Provide the best possible answer using only the available observations.

Do not invent facts, sources, URLs, dates, or results.

Clearly mention if the available research is incomplete.
"""

        try:

            response = llm.invoke(final_prompt)

            return {
                "final_result": response.content,
                "iteration": iteration + 1,
                "status": "completed"
            }

        except Exception as e:

            return {
                "final_result": (
                    "The agent reached its execution limit before completing "
                    f"the task. Error: {str(e)}"
                ),
                "iteration": iteration + 1,
                "status": "completed"
            }

    # --------------------------------------------------------
    # FORCE FINAL ANSWER AFTER TOOL BUDGET
    # --------------------------------------------------------

    if tool_count >= MAX_TOOL_CALLS:

        print("\n[AGENT] Research limit reached. Generating final answer...")

        final_prompt = f"""
You are the final-answer component of an autonomous AI agent.

Today's date:
{current_date}

USER GOAL:
{goal}

EXECUTION PLAN:
{plan}

ACTUAL TOOL OBSERVATIONS:
{observations}

The observations above are actual results returned by tools.

Use these observations as the primary evidence.

Do not invent facts, sources, URLs, dates, or results.

If sources disagree or information is uncertain, clearly state that.

Give a concise and useful final answer.
"""

        try:

            response = llm.invoke(final_prompt)

            return {
                "final_result": response.content,
                "iteration": iteration + 1,
                "status": "completed"
            }

        except Exception as e:

            return {
                "final_result": (
                    "The agent completed its research but encountered "
                    f"an error while generating the final answer: {str(e)}"
                ),
                "iteration": iteration + 1,
                "status": "completed"
            }

    # --------------------------------------------------------
    # AUTONOMOUS REASONING
    # --------------------------------------------------------

    messages = [
        {
            "role": "system",
            "content": f"""
You are an autonomous AI research and task execution agent.

Today's date is {current_date}.

Your job is to execute a plan autonomously.

You must:

1. Understand the user's goal.
2. Inspect the execution plan.
3. Inspect previous observations.
4. Decide the next best action.
5. Use a tool when required.
6. Observe the result.
7. Adapt your next action based on the result.
8. Stop when the goal is sufficiently completed.

AVAILABLE TOOLS:

web_search
- Search the internet for current or external information.

calculator
- Perform mathematical calculations.

DATE RULES:

- "latest", "recent", "current", and "today" refer to {current_date}.
- Use the current year when appropriate.
- Do not arbitrarily search old years.

RESEARCH RULES:

1. Do not repeat an identical search query.

2. Do not perform unnecessary searches.

3. Use previous observations when deciding the next action.

4. If an observation provides enough information, stop researching.

5. If more information is needed, search for a different aspect
   or verify an important claim.

6. Prefer recent and authoritative sources.

7. Never invent tool results.

8. Never invent URLs or sources.

9. Use the execution plan as guidance.

10. Adapt the plan when new observations indicate that a
    different action is more appropriate.

11. When the goal is sufficiently completed, provide the final answer.
"""
        },
        {
            "role": "user",
            "content": f"""
USER GOAL:

{goal}

EXECUTION PLAN:

{plan}

PREVIOUS OBSERVATIONS:

{observations}

TOOLS ALREADY EXECUTED:

{tool_count}

TOOLS REMAINING:

{MAX_TOOL_CALLS - tool_count}

Decide the next best action.
"""
        }
    ]

    try:

        response = llm_with_tools.invoke(messages)

    except Exception as e:

        print(f"\n[ERROR] Agent reasoning failed: {str(e)}")

        return {
            "final_result": (
                "The agent encountered an error while reasoning: "
                f"{str(e)}"
            ),
            "iteration": iteration + 1,
            "status": "completed"
        }

    # --------------------------------------------------------
    # TOOL SELECTION
    # --------------------------------------------------------

    if response.tool_calls:

        tool_call = response.tool_calls[0]

        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        print(f"\n[AGENT] Tool selected: {tool_name}")
        print(f"[AGENT] Tool input: {tool_args}")

        actions.append(
            f"Selected tool: {tool_name} with input: {tool_args}"
        )

        return {
            "actions_taken": actions,
            "iteration": iteration + 1,
            "status": "tool_required",
            "selected_tool": tool_name,
            "tool_input": tool_args
        }

    # --------------------------------------------------------
    # AGENT DECIDES TASK IS COMPLETE
    # --------------------------------------------------------

    return {
        "final_result": response.content,
        "iteration": iteration + 1,
        "status": "completed"
    }


# ============================================================
# TOOL EXECUTION
# ============================================================

def tool_node(state: AgentState):

    tool_name = state.get("selected_tool")
    tool_input = state.get("tool_input", {})

    observations = state.get("observations", [])
    actions = state.get("actions_taken", [])
    iteration = state.get("iteration", 0)

    # --------------------------------------------------------
    # UNKNOWN TOOL PROTECTION
    # --------------------------------------------------------

    allowed_tools = {
        "web_search",
        "calculator"
    }

    if tool_name not in allowed_tools:

        error_message = (
            f"Unknown or unsupported tool requested: {tool_name}"
        )

        print(f"\n[ERROR] {error_message}")

        observations.append(
            f"""
Tool: {tool_name}

Input:
{tool_input}

Tool result:
{error_message}
"""
        )

        actions.append(
            f"Tool execution failed: {tool_name}"
        )

        return {
            "observations": observations,
            "actions_taken": actions,
            "iteration": iteration + 1,
            "status": "continue"
        }

    # --------------------------------------------------------
    # EXECUTE TOOL SAFELY
    # --------------------------------------------------------

    try:

        if tool_name == "web_search":

            result = web_search.invoke(tool_input)

        elif tool_name == "calculator":

            result = calculator.invoke(tool_input)

        else:

            result = "Unsupported tool."

        print("[TOOL] Executed.")

    except Exception as e:

        result = f"Tool execution failed: {str(e)}"

        print(f"[ERROR] {result}")

    # --------------------------------------------------------
    # LIMIT OBSERVATION SIZE
    # --------------------------------------------------------

    MAX_OBSERVATION_CHARS = 4000

    result_text = str(result)

    if len(result_text) > MAX_OBSERVATION_CHARS:

        result_text = (
            result_text[:MAX_OBSERVATION_CHARS]
            + "\n\n[Observation truncated to control context size.]"
        )

    # --------------------------------------------------------
    # STORE OBSERVATION
    # --------------------------------------------------------

    observation = f"""
Tool: {tool_name}

Input:
{tool_input}

Actual tool result:
{result_text}
"""

    observations.append(observation)

    actions.append(
        f"Executed tool: {tool_name}"
    )

    return {
        "observations": observations,
        "actions_taken": actions,
        "iteration": iteration + 1,
        "status": "continue"
    }


# ============================================================
# ROUTING
# ============================================================

def route_after_agent(state: AgentState):

    if state["status"] == "tool_required":
        return "tool"

    return END


# ============================================================
# BUILD GRAPH
# ============================================================

def build_graph():

    graph = StateGraph(AgentState)

    graph.add_node("planner", create_plan)
    graph.add_node("agent", agent_node)
    graph.add_node("tool", tool_node)

    # Start with planner
    graph.set_entry_point("planner")

    # Planner -> Agent
    graph.add_edge("planner", "agent")

    # Agent -> Tool OR End
    graph.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "tool": "tool",
            END: END
        }
    )

    # Tool -> Agent
    graph.add_edge("tool", "agent")

    return graph.compile()


# ============================================================
# RUN AGENT
# ============================================================

def run_agent(goal: str):

    graph = build_graph()

    initial_state: AgentState = {
        "goal": goal,
        "plan": [],
        "observations": [],
        "actions_taken": [],
        "iteration": 0,
        "status": "starting",
        "final_result": "",
        "selected_tool": "",
        "tool_input": {}
    }

    try:

        result = graph.invoke(
            initial_state,
            config={
                "recursion_limit": MAX_ITERATIONS + 5
            }
        )

        return result["final_result"]

    except Exception as e:

        print(f"\n[FATAL ERROR] {str(e)}")

        return (
            "The agent stopped because of an unexpected error: "
            f"{str(e)}"
        )