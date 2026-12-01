\# Design Write-Up



\## Design Decisions



The project was designed as a practical agentic AI system that accepts a high-level natural-language goal and autonomously plans and executes the required tasks.



LangGraph was used to manage the agent workflow and state transitions. The agent follows a loop of planning, reasoning, tool selection, tool execution, observation, and final response generation.



Two distinct tools were implemented:



\- \*\*Web Search Tool\*\* — retrieves current information from the web using Tavily.

\- \*\*Calculator Tool\*\* — performs mathematical calculations.



The agent does not follow a fixed sequence of tool calls. Based on the goal and previous observations, the LLM decides which tool should be used and what input should be provided. Tool results are returned to the agent as observations so that subsequent actions can be adapted.



Error handling was added around tool execution, search failures, invalid tool selections, and LLM failures. Limits on tool calls and agent iterations prevent uncontrolled execution loops.



\## Limitations



The current implementation depends on external LLM and web-search APIs, so availability and response quality can affect the agent's performance.



Web-search results are summarized from retrieved content and may require additional source verification for high-stakes or highly factual use cases.



The current tool set is intentionally small and does not yet include capabilities such as file processing, database access, browser automation, or API integrations.



The agent also uses a relatively simple planning strategy and does not maintain persistent memory between separate executions.



What I Would Do Differently



With more development time, I would add more specialized tools and improve tool-selection reliability. I would also introduce structured source verification, persistent memory, better retry strategies, and a richer final report format.



For production deployment, I would add automated evaluation tests, observability and tracing, authentication, rate limiting, stronger input validation, and more comprehensive safety controls.



Conclusion



The project demonstrates the core agentic workflow required for autonomous task execution: goal understanding, planning, tool selection, tool execution, observation, adaptation, and final response generation.

