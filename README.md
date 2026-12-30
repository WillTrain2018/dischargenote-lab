# DischargeNote lab

Nine short notebooks that build an LLM evaluation harness, one small lesson at a time. They go with the hosted tutorial. All patients and guidelines are made up, and nothing here is medical advice.

## Set up once (WSL/Ubuntu)

In an Ubuntu terminal, from the folder that holds the zip file:

```bash
sudo apt install -y unzip python3-venv
unzip dischargenote-lab.zip
cd dischargenote-lab
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
code .
```

pytest should report `36 passed`. Keep the folder in your Ubuntu home, not under `/mnt/c`, where files are slower.

In VSCode, install the suggested extensions if asked. Open `notebooks/00_setup.ipynb`, choose **Select Kernel → Python Environments → .venv**, and run the cells from the top.

## Already have notebooks 00 to 05?

From the folder that holds both your `dischargenote-lab` folder and the new zip file:

```bash
unzip -o dischargenote-lab.zip
cd dischargenote-lab
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

This keeps your `.env`, your approved baseline and your quick-check progress. It replaces the notebooks and code, including any edits you made to `app/dose.py`.

## Practice mode and live mode

| | Practice (no key) | Live (key in `.env`) |
|---|---|---|
| Replies come from | A small stand-in program, not an LLM | Claude, through the Anthropic API |
| Cost | Free | Paid, up to the limit in `settings.toml` |
| Use it to | Learn the steps | See real results |

Notebook 00, lesson 0.3 shows how to add your key. Never put it in a notebook or push it to GitHub.

## Notebooks

| Notebook | You build or learn |
|---|---|
| 00 Setup | A working lab, a safe key, a first reply |
| 01 Software tests | pytest, a fake model, a retriever test |
| 02 First harness | Golden set, scorer, runner, run file |
| 03 Model vs app | Which half of a RAG app is at fault |
| 04 LLM judge | A judge, and how far to trust it |
| 05 Baseline and gate | Comparing runs, and an exit code that decides |
| 06 Guardrails and agents | Guardrails, the tool loop, red teaming, mutation testing |
| 07 Container and CI | A tested container, and the same gate in GitHub Actions |
| 08 Live monitoring | Alerts on live traffic, and failures that become tests |

Notebook 07 needs Docker Desktop with WSL integration switched on, and a GitHub account.

## Useful commands

```bash
python -m pytest -q                                                         # every test, free
python -m evals.run_eval                                                    # the 8 dose cases
python -m evals.run_suite --name mine --version small_chunks                # the 24 guideline cases
python -m evals.gate baselines/approved.jsonl runs/mine.jsonl; echo $?      # compare; 0 or 1
python -m evals.ci                                                          # what the pipeline runs
python -m evals.red_team                                                    # attack the app
python -m evals.mutate                                                      # test the tests, free
python -m evals.monitor                                                     # check the simulated live week
LAB_MODE=practice python -m evals.run_eval                                  # force practice mode
```

If a notebook stops while a file is deliberately broken, run its first cell again. That puts the file back.
