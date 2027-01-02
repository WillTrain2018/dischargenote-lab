# DischargeNote lab

Short notebooks that build an LLM evaluation harness, one small lesson at a time. They go with the hosted tutorial. All patients and guidelines are made up, and nothing here is medical advice.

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

pytest should report `46 passed, 20 skipped`. The skipped ones need the notebook 11 database. Keep the folder in your Ubuntu home, not under `/mnt/c`, where files are slower.

In VSCode, install the suggested extensions if asked. Open `notebooks/00_setup.ipynb`, choose **Select Kernel → Python Environments → .venv**, and run the cells from the top.

## Add notebook 11 to a lab you already have

From the folder that holds both your `dischargenote-lab` folder and `notebook-11-update.zip`:

```bash
cd dischargenote-lab
git switch main && git pull
git switch -c add-notebook-11
unzip -o ../notebook-11-update.zip -d ..
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
git add -A
git status --short
git commit -m "Add notebook 11: index control"
git push -u origin add-notebook-11
```

Open a pull request and merge it once the checks pass. Then run `git switch main && git pull`, and open `notebooks/11_index_control.ipynb`.

This keeps your `.env`, your approved baseline and your quick-check progress. Notebooks 00 to 08 don't change.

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
| 11 Index control | Refusing a bad search index, switching safely, and rolling back. You write five parts |

Notebooks 09 and 10 come later. Notebooks 07 and 11 need Docker Desktop with WSL integration switched on, and 07 needs a GitHub account.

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
docker compose up -d --wait                                                 # start the notebook 11 database
python -m ragops.release                                                    # build an index and check it
python -m lab.gaps catch-up 11a                                             # put one of the lab's answers in
```

If a notebook stops while a file is deliberately broken, run its first cell again. That puts the file back.
