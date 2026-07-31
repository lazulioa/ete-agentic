# Finetuning · Legal-to-Logic

The only model in this system is a translator. It turns legal clauses into
RuleSet JSON; the deterministic engine does every computation. Finetuning
narrows the translator onto that one contract.

## Pipeline (LLaMA-Factory)

```bash
git clone --depth 1 https://github.com/hiyouga/LLaMA-Factory.git
cd LLaMA-Factory && pip install -e ".[torch,metrics]"

# 1 · train the LoRA adapter (edit dataset_dir in the yaml first)
llamafactory-cli train ../ete-agentic/finetune/qwen3_lora_sft.yaml

# 2 · merge and export
llamafactory-cli export ../ete-agentic/finetune/qwen3_merge_export.yaml

# 3 · serve (OpenAI-compatible, consumed by src/ete_agentic/llm/client.py)
API_PORT=8000 llamafactory-cli api ../ete-agentic/finetune/qwen3_api.yaml infer_backend=vllm
```

Then point the orchestrator at it:

```bash
export ETE_LLM_BASE_URL=http://localhost:8000/v1
export ETE_LLM_MODEL=ete-legal-to-logic
```

## Dataset

`data/legal_to_logic_sft.json` holds seed pairs in alpaca format
(clause -> RuleSet JSON), registered in `dataset_info.json`. Treat it as a
schema demonstration: scale to 1k-3k pairs across AI Act, DSA, CSDDD, GB
standards and OGC clauses before a production run. Every pair should keep
`ambiguity_notes` honest, since the confidence grading guardrail reads it.

## Model choice

`Qwen/Qwen3-8B` balances bilingual legal text and private deployment.
Swap `model_name_or_path` and `template` for any other base LLaMA-Factory
supports; the rest of the system only sees the API.
