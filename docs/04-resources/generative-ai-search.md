# GoogleCloudPlatform/generative-ai — `search/` subtree

> **Source:** `https://github.com/GoogleCloudPlatform/generative-ai/tree/main/search`
> **Fetched:** 2026-05-05
> **Local clone:** *not cloned* (the parent monorepo is huge — only this subtree is interesting)

> Per the subtree README: "This directory contains notebooks and resources for Vertex AI Search."

This is the **Vertex AI Search** examples directory — directly relevant if our Track 1 agent needs **RAG over private data**, which the hackathon explicitly calls out as a strong-recommendation.

## Directory structure

| Folder / file | What it demonstrates |
|---|---|
| `auto-rag-eval` | Automated RAG evaluation patterns |
| `cloud-function` | Accessing Vertex AI Search through Google Cloud Functions |
| `custom-embeddings` | Implementing custom embedding models with the search service |
| `custom-ranking` | Applying custom ranking logic to search results |
| `gemini-enterprise` | Integrating Gemini Enterprise capabilities with Vertex AI Search |
| `ranking-api` | Using the Ranking API alongside search functionality |
| `tuning` | Optimizing search performance parameters |
| `vais-building-blocks` | Modular demonstrations of search functionalities |
| `vertexai-search-options` | Comparison of Vertex AI Search options |
| `web-app` | Document search interface demonstration |
| `create_datastore_and_search.ipynb` | Creating and populating datastores, building search apps, submitting queries |
| `search_data_blending_with_gemini_summarization.ipynb` | Calling search apps with mixed datastores + Gemini summarization |

## How we'll likely use this for Track 1

If our agent needs to ground responses in private documents (manuals, policies, knowledge base, internal docs), the path is:
1. **`create_datastore_and_search.ipynb`** — see how to create a Vertex AI Search datastore and ingest documents.
2. **`gemini-enterprise/`** — official patterns for Gemini Enterprise + Search integration.
3. **`vais-building-blocks/`** — pull modular code patterns for the agent's tool layer.

> If we need to fetch the actual notebook contents, we can either WebFetch each notebook URL or do a sparse-checkout clone of just the `search/` subtree:
> ```bash
> git clone --depth=1 --filter=blob:none --no-checkout \
>   https://github.com/GoogleCloudPlatform/generative-ai
> cd generative-ai
> git sparse-checkout init --cone
> git sparse-checkout set search
> git checkout main
> ```
