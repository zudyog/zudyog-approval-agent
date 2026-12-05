"""An agent that asks for your approval before a risky action, using Ollama (no API key).

Safe tools (reading the weather) run by themselves. Risky tools (sending an email) wait for you to type y or n.
If you say no, the agent is told, and it can try something else or just report back."""
import json
import sys

from ollama import chat

from tools import AVAILABLE, NEEDS_APPROVAL, TOOLS

DEFAULT_MODEL = "qwen3"
DEFAULT_TASK = "Check the current temperature in Pune and email it to rahul@example.com."
MAX_CALLS = 6   # stop a runaway loop
DENIED = "The user said NO, so this action was NOT done. Do not try it again. Tell the user it was not done because they said no."


def ask_person(name, args):
    """Show exactly what the agent wants to do, and wait for y or n."""
    print(f"\nThe agent wants to run: {name}")
    for key, value in args.items():
        print(f"  {key}: {value}")
    try:
        answer = input("Allow this? [y/n] ")
    except EOFError:      # no keyboard (for example the input was closed): the safe answer is no
        return False
    return answer.strip().lower() in ("y", "yes")   # anything else, even a typo, counts as no


def run_tool(name, args, ask_fn):
    """Run one tool call. A risky tool runs only if the person says yes."""
    if name not in AVAILABLE:
        return f"Unknown tool: {name}"
    if name in NEEDS_APPROVAL and not ask_fn(name, args):
        return DENIED
    try:
        return str(AVAILABLE[name](**args))
    except Exception as error:      # for example the model sent the wrong argument names
        return f"The tool failed: {error}"


def run_agent(task, model=DEFAULT_MODEL, chat_fn=chat, ask_fn=ask_person, log=print):
    messages = [{"role": "user", "content": task}]
    for _ in range(MAX_CALLS):
        response = chat_fn(model=model, messages=messages, tools=TOOLS, think=False)
        messages.append(response.message)
        if not response.message.tool_calls:
            return response.message.content
        for call in response.message.tool_calls:
            name, args = call.function.name, call.function.arguments
            result = run_tool(name, args, ask_fn)
            log(f"tool: {name}({json.dumps(args)}) -> {result}")
            messages.append({"role": "tool", "tool_name": name, "content": result})
    return "Stopped: too many tool calls."


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL
    task = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_TASK
    print("answer:", run_agent(task, model))
