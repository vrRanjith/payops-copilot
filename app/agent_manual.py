import json

from app.config import LLM_MODEL
from app.llm import client
from app.tools import TOOLS, ToolError, execute_tool


SYSTEM = (
    "You are a payments operations assistant. Answer using the tools; Never invent transaction data. "
    "You are read-only: you cannot refund, retry or modify paymets. If asked to, say so and suggest "
    "the dashboard action instead."
)


def run_agent(question: str, tenant_id: str, max_turns: int = 6) -> str:
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for turn in range(1, max_turns + 1):
        r = client.chat.completions.create(model=LLM_MODEL, messages=messages, tools=TOOLS, max_tokens=8000)
        choice = r.choices[0]
        msg = choice.message
        print(f"[turn {turn}] finish_reason={choice.finish_reason} "
            f"in={r.usage.prompt_tokens} out={r.usage.completion_tokens}")

        # Echo the assistant message back EXACTLY as returned (keeps hidden fields like thought signatures). should make sure this is not missed
        messages.append(msg.model_dump(exclude_none=True))


        if not msg.tool_calls:
            return msg.content or ""

        for call in msg.tool_calls:
            print(f"    ->{call.function.name}({call.function.arguments})")
            try:
                args = json.loads(call.function.arguments or "{}")
                output = json.dumps(execute_tool(call.function.name, args, tenant_id))

            except json.JSONDecodeError:
                output = "ERROR: tool arguments were not valid JSON."
            except ToolError as e:
                output = f"ERROR: {e}"

            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})

    raise RuntimeError(f"Agent did not finish within {max_turns} turns")

        
