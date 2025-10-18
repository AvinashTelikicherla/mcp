import asyncio

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

client = MultiServerMCPClient(
    {
        "nasa": {
            "transport": "stdio",
            "command": "python",
            "args": ["./mcp_local_server/nasa.py"],
        },
        "time": {
            "transport": "stdio",
            "command": "python",
            "args": ["-m", "mcp_server_time", "--local-timezone=Asia/Kolkata"],
        },
    }
)


def print_conversation_dict(data):
    for msg in data["messages"]:
        if isinstance(msg, HumanMessage):
            print(f"Human: {msg.content}\n")
        elif isinstance(msg, AIMessage):
            print(f"AI: {msg.content}\n")
        elif isinstance(msg, ToolMessage):
            print(f"Tool ({msg.name}):{msg.content} \n")
        else:
            print(f"Unknown: {msg}\n")


async def main(question: str):
    try:

        tools = await client.get_tools()

        # Create agent with Gemini model
        agent = create_agent(
            "google_vertexai:gemini-2.0-flash",
            tools,
        )

        # Run agent
        response = await agent.ainvoke(
            {"messages": [{"role": "user", "content": question}]}
        )
        print_conversation_dict(response)
    except Exception as e:
        print(f"\n❌ Error: {type(e).__name__}: {e}")
        raise e


if __name__ == "__main__":
    question = "Summarize  CME events recorded from past 5 days by NASA? and also whats the current time in tokyo."
    asyncio.run(main(question))
