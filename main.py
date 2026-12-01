from app.agent import run_agent


goal = """
Find the latest major developments in Java.
Use web search to research the topic and give me a concise summary.
"""


result = run_agent(goal)

print("\n========== FINAL ANSWER ==========")
print(result)