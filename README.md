# TextLens: AI text analytics studio

Upload a CSV or Excel file with comments (reviews, survey answers, support tickets, tweets).
TextLens finds the sentiment, the main topics, suspicious comments and trends, and writes a summary.

## Run it on Windows

You need Python 3.12+ (built and tested with 3.14) and Node.js 20.9+. Open two PowerShell windows in this folder.

**Window 1: backend**
```powershell
cd backend
python -m venv .venv                 # only the first time
.venv\Scripts\Activate.ps1
pip install -r requirements.txt      # only the first time
uvicorn main:app --reload --port 8000
```
If PowerShell blocks the activation script, run this once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**Window 2: frontend**
```powershell
cd frontend
npm install                          # only the first time
npm run dev
```
Open http://localhost:3000.

**AI (optional):** copy `.env.example` to `.env`, add a free key from Google AI Studio, and restart the
backend. Without a key, topic names and the summary are built from keywords and numbers.

## How the code flows

What happens after a click on **Analyse**:

1. `frontend/app/page.js` calls `analyze()` in `frontend/lib/api.js`, which sends the chosen columns to `/api/analyze`.
2. `frontend/next.config.mjs` forwards every `/api` request to the Python backend.
3. `backend/main.py` checks the ids and columns and allows only one analysis at a time.
4. `backend/analysis.py` runs the steps in order:

| Step | File | What it does |
|---|---|---|
| Read | `loading.py` | Reads the file, samples very large files, reads dates |
| Clean | `cleaning.py` | Removes links, mentions and empty comments |
| Sentiment | `sentiment.py` | VADER gives each comment a score from -1 to +1 |
| Topics | `topics.py` | TF-IDF, K-means, silhouette score, keywords |
| Topic names | `ai.py` | Gemini, or keywords if Gemini is not available |
| Compare | `trends.py` | Low and high ratings, or two categories |
| Red flags | `flags.py` | Copies, abusive language, bursts |
| Trends | `trends.py` | Counts and percentages per day, week or month |

5. `backend/storage.py` saves the results as temporary files, which are deleted after 24 hours.
6. The browser opens `frontend/app/analysis/[id]/page.js`. It loads the saved results and gives each part to a component.
7. `AiSummary.js` then asks for the summary, so the dashboard does not have to wait for it.

All limits and thresholds are in `backend/config.py`.

## Put it online

See `deploy/README.md` for the steps on AWS Lightsail.

## Privacy

Gemini gets totals, keywords and at most 10 short sample comments per analysis. Emails and long numbers are
hidden first. The full file is never sent. On the free Gemini tier, Google may use what it receives to
improve its products, so do not analyse confidential comments with a free key.

## Evaluation

Sentiment, measured on 2,854 hand-labelled airline tweets:

| Method | Accuracy | Macro F1 |
|---|---|---|
| VADER (used in the app) | 54.6% | 50.9% |
| Own model, trained on airline tweets | 79.5% | 74.7% |
| Always guessing "negative" | 63.6% | – |

VADER is used because it works on any subject; the trained model only knows airline tweets.

Abusive-language model, measured on 10,000 Wikipedia comments it had not seen (ROC-AUC 0.968):

| Flag when the score is at least | Precision | Recall | F1 |
|---|---|---|---|
| 80% (used in the app) | 89.5% | 54.2% | 67.5% |
| 50% | 65.7% | 82.6% | 73.1% |

The app uses 80% because wrongly accusing a normal comment is worse than missing an abusive one.

## Training and tests

Run these in `backend` with the virtual environment active. Put the raw data in `training/data` first
(links are in `training/data/README.md`).

```powershell
python training/train_toxicity.py        # trains the abusive-language model (needs the Jigsaw data)
python training/evaluate_sentiment.py    # measures sentiment accuracy
python training/make_samples.py          # rebuilds the sample files
python -m pytest                         # runs all tests
```

## Sample data

| Sample | Source | Licence |
|---|---|---|
| Amazon reviews | Datafiniti, Kaggle | CC BY-NC-SA 4.0 |
| Airline tweets | Crowdflower, Kaggle | CC BY-NC-SA 4.0 |
| Support tickets (synthetic) | suraj520, Kaggle | CC0 |
| Made-up demo | Written for this project, with planted red flags | – |

The first two may only be used for non-commercial purposes. The name and email columns were left out of all samples.

## Limits

- Sentiment and abuse detection are weaker for sarcasm, Roman Urdu and mixed languages.
- The abuse model learned from Wikipedia arguments. On product comments it can flag strong but harmless
  criticism ("this phone sucks"). It also gives higher scores to some harmless sentences that mention
  identity, such as "I am gay", because such words often appear in abusive training comments.
- At most 20,000 rows are analysed. Larger files are randomly sampled.
- Topics are groups of similar words, and some overlap.
- Red flags are risk signals, not proof.
