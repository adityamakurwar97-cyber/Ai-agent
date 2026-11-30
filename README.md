ResourceHunter is a Python CLI that finds learning resources for a topic. Give it a phrase like volatility forecasting with GARCH and it returns a ranked terminal table with links, difficulty levels, and a one-line reason to open each result.

Quick start

You need Python 3.10 or newer, a Gemini API key, and a Tavily API key. Download or clone the project and open a terminal in the folder containing main.py and requirements.txt.

1. Install the dependencies

On macOS or Linux, create a virtual environment so the project's packages stay together.

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

2. Configure the API keys

Copy the settings template once. If you already have a configured .env, use the existing file.

cp .env.example .env

Open .env in your editor. On a Mac, run open -e .env. Paste your keys after the equals signs and save the file.

GEMINI_API_KEY=your_gemini_key_here I have uploaded my api key cause I know no one gonna view this cause this ll be private
TAVILY_API_KEY=your_tavily_key_here
GEMINI_MODEL=gemini-4-hydrogen

Gemini expands the topic and evaluates the results. Tavily searches the web. The openai Python package connects to Google's compatible endpoint using your Gemini credentials. You can change GEMINI_MODEL to a model available to your Google project that supports structured output. Keep real keys in your local .env. The repository includes .env.example so others can supply their own.

3. Run a search

Pass the topic in quotes so your shell sends it as a single argument. Try any of these commands.

python main.py "Python pandas for beginners"
python main.py "limit order book matching engines"
python main.py "volatility forecasting with GARCH"

Next time you open a terminal, return to the project folder and run source .venv/bin/activate before searching. For command-line help, run python main.py --help.

Reading the results

Each row shows the title, original URL, resource type, learner level, summary, and score. The score column contains three ratings from 1 to 10.

Label

Measures

C · Credibility

Evidence of publisher expertise and sourcing

R · Recency

How current the material appears for the topic

Rel · Relevance

How directly the resource teaches the requested topic

For example, credibility 8, recency 5, and relevance 9 give 22/30. When a date or version is missing, Gemini is instructed to use a neutral recency score of 5. Phase 1 bases its summaries and ratings on search snippets, so a score is an estimate.

How a search works

Gemini expands the topic into four searches covering beginner material, advanced material, a hands-on tutorial, and a paper or video.

Tavily returns up to five candidates per search. Python removes duplicate URLs and near-identical titles before sending candidates for evaluation.

Gemini tags and scores the remaining candidates in one batch. Python checks the JSON structure, candidate IDs, and score ranges. Invalid output gets one retry.

Python removes results flagged as spam and applies three minimum scores: credibility 5, relevance 6, and total 18. It sorts the surviving results by total and uses relevance, then credibility, to break ties.

Troubleshooting

What you see

What to check

Python cannot open main.py

Run pwd and ls. Open the directory where main.py appears, then rerun the command.

A module is missing

Activate .venv and run python -m pip install -r requirements.txt.

A key is missing or rejected

Check the variable names in .env beside main.py. Existing shell environment variables take precedence.

A rate or quota limit is reached

Check the named provider’s quota. Retry after the limit resets.

No resources pass the thresholds

Make the topic more specific. For example, try pandas groupby tutorial instead of data.

Project layout

File

Purpose

main.py

CLI arguments, configuration, search workflow, and Rich table

agent/search.py

Tavily requests, URL normalization, and duplicate detection

agent/llm.py

Gemini prompts, structured responses, and validation

agent/ranking.py

Quality thresholds and ranking

agent/memory.py, agent/export.py

Placeholders for planned history and export features
