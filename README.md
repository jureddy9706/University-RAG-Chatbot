# University RAG Chatbot

A retrieval-augmented generation prototype for University of New Haven information. It collects university web pages, stores text chunks in ChromaDB, retrieves relevant context, and generates answers through a local Ollama model.

## Architecture

```mermaid
flowchart LR
    S[University sitemap] --> C[Scrape and clean]
    C --> I[Chunk and embed]
    I --> V[ChromaDB]
    U[Browser or batch client] --> A[FastAPI]
    A --> V
    V --> P[Retrieved context]
    P --> O[Ollama]
    O --> A
    A --> L[SQLite interaction log]
    A --> U
```

The optional Airflow DAG schedules scraping and indexing on the first day of each month. No live hosted endpoint is maintained or verified here.

## Local setup

Use Python 3.11 and a running [Ollama](https://ollama.com/) installation. Model and embedding downloads require internet access.

```bash
git clone https://github.com/jureddy9706/University-RAG-Chatbot.git
cd University-RAG-Chatbot
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull mistral
```

With Ollama running (start it with `ollama serve` if needed), generate the local index and launch the API from the repository root:

```bash
python -m app.scrape_website
python -m app.embed_documents --index
uvicorn app.chatbot_api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Optional batch client: `python -m app.chatbot_runner`.

## Configuration

Edit [app/config.yaml](app/config.yaml). Defaults are Mistral, all-MiniLM-L6-v2 embeddings, 300-word chunks with 50-word overlap, five retrieved chunks, CPU embeddings and the [university sitemap](https://www.newhaven.edu/sitemap.xml). The scraper applies the configured URL inclusion and exclusion filters. Indexing upserts deterministic chunk IDs and removes stale indexed chunks after a successful indexing pass. The embedding model and collection must match between indexing and retrieval; rebuild the generated index when changing models.

Generated text, indexes and SQLite logs are local artifacts and are not tracked in this revision. The prior checked-in Chroma binary fragments did not include the SQLite catalog and are available in Git history; regenerate the index using the commands above. Back up any existing local data before refreshing. The scraper supports sitemap indexes and uses request timeouts; review site access rules before running it.

## Optional scheduled refresh

Install Apache Airflow 2.8.1 in a compatible Python 3.11 environment using its official constraints, and ensure the application dependencies are available there. Configure the DAG folder to this repository's `airflow/` directory and keep the repository accessible to workers. See [the DAG](airflow/college_rag_update_dag.py). Its schedule is 02:00 on the first of each month. Scheduled execution requires a configured Airflow installation; local setup does not require Airflow. A refresh can retain previously scraped files if pages disappear or fail to download; inspect the local corpus before deleting stale files.

## Evaluation and limitations

- `questions.txt` contains example queries for manual or batch evaluation.
- The API records response time and lexical overlap (BLEU and ROUGE-L) between the question and generated answer. These are diagnostic signals, **not** answer accuracy or groundedness metrics. A meaningful evaluation requires labeled reference answers and relevance judgments.
- No verified latency, accuracy, production-readiness or GPU performance claim is made.
- Retrieved context may be incomplete or stale; generated answers can be incorrect. Verify important information against the university's official website.
- Local SQLite logs contain questions, context and answers. Restrict access and avoid sensitive input. Authentication and production deployment are outside this prototype.

## Repository layout

| Path | Purpose |
|---|---|
| `app/` | Scraping, indexing, retrieval, generation, API and evaluation |
| `templates/`, `static/` | Browser interface |
| `airflow/` | Optional scheduled refresh |
| `questions.txt` | Example evaluation queries |

## License

The original README declares MIT licensing for this academic project. No separate license file was present in the reviewed tree; third-party content remains subject to its own terms.
