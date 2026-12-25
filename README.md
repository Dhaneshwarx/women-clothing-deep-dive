# Women's Clothing Deep Dive

What do 23,486 clothing reviews tell a shop? This project studies the reviews, labels them with a local AI model, answers questions about them, and writes a weekly report that a person approves before it is sent.

**Full Report:** [Customer Review Intelligence Project Report (PDF)](report/Customer_Review_Intelligence_Final_Report.pdf)

## Main results

Tested on 499 reviews. 91 of these customers did **not** recommend the item.

| | Simple baseline | AI, zero-shot | AI, few-shot |
|---|---|---|---|
| F1, not recommended | 0.768 | 0.798 | **0.813** |
| Unhappy customers found, of 91 | 76 | **87** | 85 |
| False alarms | **31** | 40 | 33 |
| Time for 500 reviews | under 0.1 seconds | 35.0 minutes | 28.5 minutes |

- **Question answering:** in a test with 15 questions, 40 of 55 statements were fully supported by the reviews, 14 were partly supported and 1 was made up.
- **Conclusion:** the system is useful as a helper for a person. It should not decide on its own.

![Phrases that happy and unhappy customers use](images/phrases_happy_unhappy.png)

## What is in this repo

| File | What it does |
|---|---|
| `Review_Analysis_Parts_A_B.ipynb` | Data checks, ratings, age test, baseline model and charts |
| `Part_D_Evaluation.ipynb` | Compares the AI model with the baseline |
| `dashboard.py` | Interactive dashboard (Streamlit) |
| `workflows/` | The n8n workflows, ready to import |
| `Womens Clothing E-Commerce Reviews.csv` | The full data |
| `sample_500_*.csv` | The fixed sample of 500 reviews, its true answers and the baseline's answers |
| `ai_labels.csv` | The labels the AI model gave, once with each prompt |
| `rag_questions_15.csv` | The 15 test questions |

## The n8n workflows

### 1. Classify reviews
`workflows/1_classify_review.json`

Labels one review at a time. Code checks every answer. A bad answer gets one second try, and then goes to a table of failed reviews.

![Workflow 1](images/workflow_1.png)

### 2. Answer questions
`workflows/2_answer_questions.json`

Finds the 10 closest reviews in Pinecone and answers only from them, with the Clothing IDs. `2b_answer_questions_test_copy.json` is the copy that ran the 15 test questions.

![Workflow 2](images/workflow_2.png)

### 3. Weekly report
`workflows/3_weekly_report.json`

Every Monday at 9:00 (India time), code calculates the numbers and the AI model writes the text. The brief is sent only if a person clicks Approve.

![Workflow 3](images/workflow_3.png)

## How to run it

**Notebooks and dashboard**

```bash
pip install -r requirements.txt jupyter
jupyter notebook
streamlit run dashboard.py
```

Keep all the files in one folder, because the notebooks read the CSV files from there.

**Workflows**

1. Install [Ollama](https://ollama.com), then run `ollama pull qwen3.5:4b` and `ollama pull bge-m3`.
2. In Pinecone, create an index named `clothing-reviews` with 1024 dimensions and the cosine metric.
3. In n8n, import the JSON files and add your own Ollama, Pinecone and Gmail credentials.
4. In n8n, create the data tables `review_labels` and `failed_review`, and select them in the workflows.
5. In workflow 3, replace `your-email@example.com` with your own address.

There are no API keys in these files.

## Limits

- The test has only 91 unhappy customers.
- The complaint labels (fit, fabric and so on) were not tested, because the data has no true answer for them.
- No attack test with hidden instructions inside a review was done.

## Data and credits

- Data: [Women's E-Commerce Clothing Reviews](https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews) from Kaggle, licence CC0 (public domain).
- Built by Dhaneshwar. The n8n workflows were built by hand. Claude helped with the code, the prompts and the first draft of the report.
