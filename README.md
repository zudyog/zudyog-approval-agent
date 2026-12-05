# Approval agent on your own computer

A small AI agent that **asks you before it does anything risky**. Safe tools (reading the weather) run by themselves. A risky tool (sending an email)
waits until you type `y` or `n`. If you say no, the tool does not run, the agent is told "the user said NO", and it answers without it.
Example task: "Check the current temperature in Pune and email it to rahul@example.com."

The model runs on your computer with [Ollama](https://ollama.com), and no API key is needed. The weather tool needs internet: it sends the city
name to [Open-Meteo](https://open-meteo.com). **No email is really sent**: `send_email` only adds the message to a file called `outbox.txt`.
Companion to the zUdyog video (https://www.zudyog.com).

## What you need
- Python 3
- Ollama (macOS 14+, Windows 10 22H2+, or Linux). Ollama's quickstart recommends about 8 GB of VRAM or Mac unified memory.

## Setup
1. Install Ollama: https://ollama.com/download
2. Download the model (about 5.2 GB):
   ```
   ollama pull qwen3
   ```
3. Install the Python libraries:
   ```
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

## Run
```
python agent.py                                   # default model qwen3, default task
python agent.py qwen3 "Check the current temperature in Nashik and email it to priya@example.com."
```
When the agent wants to send the email it prints the tool name and every argument (`to`, `subject`, `body`) and asks `Allow this? [y/n]`.
Type `y` and the email appears in `outbox.txt`. Type `n` and nothing is written. The wording of the email and the answer changes between runs,
and the temperature is live.

## Test
```
pytest
```
The tests use a fake model and a fake person, so they need neither Ollama nor internet.

## How it works
1. `tools.py` has two tools, plus a set `NEEDS_APPROVAL` that names the risky ones.
2. `run_tool` in `agent.py` is the only place a tool is run. If the tool is in `NEEDS_APPROVAL`, it first calls `ask_person`, which shows the exact arguments and waits for `y`.
3. On "no", `run_tool` returns the text in `DENIED` instead of running the tool. That text goes back to the model like any tool result, so the model knows it was not done.
4. The loop stops after `MAX_CALLS` rounds.

Limits: this asks about the tools you list in `NEEDS_APPROVAL`, nothing else. A tool you forget to list runs without asking. Small local models
sometimes write a placeholder such as `[temperature]` into the email, which is exactly why you read the arguments before typing `y`.
We also tried `qwen3:4b` (about 2.5 GB): in 6 of 6 runs it printed its own reasoning text into the answer even with `think=False`, so this project uses `qwen3`. We did not check why.
When the weather lookup failed (city "Wakanda"), `qwen3` still asked to email a body with a placeholder (`{temperature}`): another reason to read before you type `y`.
Typing anything except `y` or `yes` (a typo, or Enter) counts as no, and so does a closed keyboard input.
Tool calling: https://docs.ollama.com/capabilities/tool-calling

## Try it yourself
Add a risky tool to `tools.py` (for example one that deletes a note), add it to `TOOLS`, and add its name to `NEEDS_APPROVAL`.

## Weather data
Use a city name. [Weather data by Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). City search: location data based on
[GeoNames](https://www.geonames.org). The free Open-Meteo API is for non-commercial use only; read
[its terms](https://open-meteo.com/en/terms) before using it in a product.
