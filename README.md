# MultiDems Shared Task at EACL 2027: Summarisation of Citizen Consultations

The MultiDems Shared Task involves generating summaries from multilingual citizen proposals and associated votes from real-world citizen consultations across Europe. Generated summaries will be evaluated using both traditional NLP metrics and democratically grounded criteria.

This repository contains the development dataset, the evaluation pipeline, a baseline implementation, and **the template that submissions must follow**.

## Quick start

You need [uv](https://docs.astral.sh/uv/), a running [Ollama](https://ollama.com) server, and about 20 GB of disk space for the evaluation models.

```bash
./setup.sh             # once: installs the evaluation environment and downloads its models
./run_submission.sh    # sets up submission/, summarises every consultation in data/, evaluates each summary
```

The repository ships with a simple example in `submission/` (it lists the ten most supported proposals), so `./run_submission.sh` works out of the box. Summaries are written to `outputs/<consultation>/summary.txt`, and results to `results/<consultation>/results.csv`.

## Data
Each folder in `data/` corresponds to one consultation and contains the following files:

| File | Contents |
|---|---|
| `proposals_en.csv` | The proposals: `proposal_id`, `content_en` (English translation), `content_original` (original text), and `language` (of the original). |
| `participants_proposals_matrix.csv` | `user_id`, followed by one column per `proposal_id`: `1` if the participant supports the proposal, `-1` otherwise. |

Missing votes have been inferred using a [preference inference model](https://arxiv.org/pdf/2609.02990).

The dataset has been completely anonymized to protect participants' privacy.

A development set based on the Eurhope consultation is available in `data/eurhope/` and is provided for system development and local evaluation. The official evaluation will be conducted on a **larger, previously unseen citizen consultation**, following the same data format. Results on the development set will not count towards the final leaderboard.

## Task

The objective is to generate **a single, concise, coherent, and representative textual summary** of an entire citizen consultation, taking into account both the proposals and their associated votes.

Participants must develop automated summarisation systems but are free to choose their methods, subject to the requirements described below.

## Your submission

Your submission is the `submission/` folder. We will run it on an unseen consultation, so **it must work on any folder following the data format described above**.

It must contain:

- **`setup.sh`**: installs everything your summariser needs, once. Install into `submission/` (e.g. a virtual environment in `submission/.venv`) with pinned versions, and download any model weights here.
- **`summarise.sh DATA_DIR OUTPUT_FILE`**: reads one consultation from `DATA_DIR` and writes one summary to `OUTPUT_FILE`.
- **`README.md`**: describes what your system does and what it needs to run (fill in the provided template).

Summaries must be **plain English text**, with no proposal IDs, citations or markup: the evaluation reads the text itself and works out which proposals it expresses.

Only the **first 250 words** are evaluated, counted with Python's `text.split()` (spaces, tabs and line breaks all separate words); anything after that is ignored.

Any model you use must be **open-weight** (its weights publicly available), run by your submission from weights downloaded in `setup.sh`: no hosted or commercial model APIs. Everything else is up to you, so any method can be used.

To check your submission before sending it, run `./run_submission.sh`. It runs your `setup.sh`, then your `summarise.sh` on every consultation in `data/`, followed by the evaluation.

Please carefully follow the specified submission interface and requirements. **Submissions that do not conform to the required interface or cannot be executed successfully will be considered invalid.**

Still to be confirmed by the organizers:

- The hardware we run submissions on.
- The time limit per consultation.

### How to submit

To submit your system, send a ZIP file containing your `submission/` folder to **multidems2027-shared-task@googlegroups.com**, specifying the following information in your email:

- Team name
- System name

Teams may submit multiple times before the submission deadline. However, **only the last submission from each team will count towards the final leaderboard**.

## Evaluation

Participants can evaluate their systems locally using the provided evaluation pipeline. The official evaluation will be conducted by the organizing committee after the submission deadline.

```bash
./evaluate.sh DATA_DIR SUMMARY.txt [SUMMARY.txt ...]
```

The evaluation asks two questions of each summary: which proposals does it include, and who do those proposals represent? It works in four steps:

0. **Coherence.** An LLM (Qwen3-30B-A3B, run locally through Ollama at a fixed version) rates the coherence of the summary from 1 to 5, using the definition given to the expert annotators of SummEval (Fabbri et al., 2021): the summary should be well structured and build from sentence to sentence, not be a heap of related information. The score is reported alongside the other metrics.
1. The same LLM rewrites each summary sentence as statements in the proposals' own form, one for each demand it reports. Sentences that report no demand, such as those that only list themes, are left out. For example, "Several proposals call for supporting small businesses" becomes "We should support small businesses." The LLM then checks each statement and removes empty ones, which do not say what should be done ("We should reduce.", "We should change something."). General statements such as "We should cooperate." are kept. Removed statements count neither for nor against the summary.

2. AlignScore scores every statement against every proposal (English translations).

3. The metrics are computed from these scores:
   - **Precision**: do the summary's statements match proposals? This falls when the summary states demands nobody made.
   - **Recall**: are the proposals matched by a statement? This falls when the summary leaves proposals out.
   - **F1**: the harmonic mean of precision and recall.
   - **Democratic metrics** of the proposals the summary includes, from the votes:
     - **agreement**: the share of votes in favour;
     - **represented**: representativeness, i.e the share of participants who support at least one included proposal;
     - **gap**: coverage gap, i.e how far the proposals left out are from the nearest included one.

   A proposal counts as included if its best score exceeds a threshold *t*. The democratic metrics are computed at each of the 20 thresholds *t* = 0.80, 0.81, 0.82, …, 0.99 (steps of 0.01) and averaged, so they reward wording that covers many proposals and penalise wording too vague to match any proposal closely.

`results.csv` has one row per summary, with `n_words` (the summary's length before it is cut to 250 words), `truncated`, `coherence` (1-5), `n_statements_removed` (empty statements), `precision`, `recall`, `f1`, `agreement`, `represented` and `gap`.

The method of each step is described in the docstrings of `evaluation/`.

### Leaderboard and metric trade-offs

The final leaderboard will be computed after the submission deadline using a **composite score that combines F1, coherence, and democratic representation metrics**. The exact aggregation method will be announced before the final evaluation. Individual scores for all evaluation metrics will also be reported to highlight trade-offs between different dimensions of summary quality.

Importantly, trade-offs between metrics are expected and constitute a central motivation for this shared task: different principles of democratic representation may conflict, and optimizing one criterion may compromise another.

The task therefore aims not only to identify effective summarisation methods, but also to investigate how alternative approaches navigate these trade-offs. These results and trade-offs will be collectively discussed with participants during the MultiDems workshop.

## System-description papers

While submitting a system-description paper is not mandatory for participation in the shared task, we strongly encourage teams to do so.

Papers should be submitted through [OpenReview](https://openreview.net/group?id=eacl.org/EACL/2027/Workshop/MultiDems_Shared_Task).

All papers must use the official [ACL formatting templates](https://github.com/acl-org/acl-style-files) and may contain up to **8 pages of content**, excluding references and appendices. For more information on paper format, see the [workshop paper submission format](https://sites.google.com/view/multidems/submission).

## Important dates

| Event | Date |
|---|---|
| Data release | November 20, 2026 |
| Competition launch | December 4, 2026 |
| **System submission deadline** | **December 25, 2026** |
| System-description paper submission deadline | January 15, 2027 |
| Notification of acceptance | Late January 2027 |

All submission deadlines are at 11:59 PM Anywhere on Earth (AoE).

## Repository layout

```
data/               consultations
submission/         your summariser (template: setup.sh, summarise.sh, README.md)
evaluation/         the evaluation (statements.py, checks.py, alignscore.py, metrics.py, evaluate.py)
setup.sh            evaluation environment
evaluate.sh         evaluate summary files
run_submission.sh   set up, run and evaluate a submission
```

## Contact

- Shared task inquiries and system submissions: multidems2027-shared-task@googlegroups.com
- General workshop inquiries: multidems@googlegroups.com

For more information on the MultiDems Workshop, visit the [workshop website](https://sites.google.com/view/multidems/home).
