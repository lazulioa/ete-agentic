# ete-agentic · 永地耳智能体网关

**The judgment layer above execution telemetry, as running code.**
坐落在执行之上的裁判层, 以可运行的代码呈现。

An agentic gateway for spatial decision intelligence and risk governance,
built on one principle from the ÉTÈ business plan:

> 大模型只做翻译, 绝不参与算数。
> The model translates; the deterministic engine computes; every record is signed.

Overlay, not replacement: it sits on top of existing GIS / BIM / IoT systems,
ingests raw execution telemetry from robots, vehicles, sites and satellites,
and emits signed, re-runnable compliance records. C2PA-shaped evidence,
recomputable by any third party.

- Aesthetic and institutional home: [ete.institute](https://www.ete.institute)
- Finetuning stack: [hiyouga/LLaMA-Factory](https://github.com/hiyouga/LLaMA-Factory)

## The four agents · 四大智能体

| Agent | 职能 | Core call |
|---|---|---|
| I · Legal-to-Logic | 法律契约解析: clause → RuleSet JSON → OGC envelope | finetuned LLM + engine validation |
| II · Telemetry & Sandbox | 遥测沙箱: track → breach events, rerun-verified | `engine.geometry.sweep` |
| III · Trust & Risk | 信任度量: trust as a distance d(x, y), graded A/B/C | Wasserstein / graph edit distance |
| IV · Governance Graph | 问责图谱: breach → named accountable party | networkx accountability trace |

## The four guardrails · 四道护栏

1. **证据强制** every record requires sources; enforced structurally in `signed_record`
2. **计算一致** deterministic steps execute twice and must match digests (`rerun_consistent`)
3. **置信分级** every surfaced value carries an explicit `Confidence` grade
4. **行动审批** high-impact actions demand a human sign-off token (`approve_action`)

## Quickstart

```bash
pip install -e ".[dev]"
python examples/demo_run.py     # offline: full loop, no GPU, no LLM required
python -m ete_agentic.poc       # Grid Sentinel: drone vs power plant audit demo
pytest -q
```

The demo runs the BP wedge scenario: a UAV drifts out of a low-altitude
corridor; the sweep catches it, trust drops to band C, the governance graph
traces holding → operator, and the bundle comes out signed.

## Finetuning the translator

The one model in this system is the Legal-to-Logic translator, finetuned
with LLaMA-Factory on clause → RuleSet pairs. See
[`finetune/README.md`](finetune/README.md) for the three-command pipeline
(train LoRA → merge → serve OpenAI-compatible), then:

```bash
export ETE_LLM_BASE_URL=http://localhost:8000/v1
export ETE_LLM_MODEL=ete-legal-to-logic
```

## Architecture

```
intent ─► I Legal-to-Logic ─► deterministic engine ─► III Trust & Risk
              │                    (geometry ·            │
              ▼                     distance ·            ▼
        OGC envelope                signing)        signed certificate
              │                        ▲                  │
              ▼                        │                  ▼
      II Telemetry & Sandbox ──────────┘        IV Governance Graph
              │                                           │
              └────────────► guardrails 01–04 ◄───────────┘
                                   │
                                   ▼
                    C2PA-shaped signed evidence bundle
```

## Deployment

`docker/` holds a two-service overlay: the gateway container and the
LLaMA-Factory model server (vLLM backend, one GPU). Signing ships as
Ed25519 with a pluggable `Signer` backend, so a post-quantum scheme
(ML-DSA via liboqs) or an HSM / FPGA signing path in the trusted-gateway
tier drops in without touching callers. Hardware is a first-class
deployment target here: high-frequency spatial checks are designed to move
down into secure chips as the platform matures.

## Repository layout

```
src/ete_agentic/
  engine/        deterministic core: geometry, distance, signing
  agents/        the four agents
  llm/           translation-only client (OpenAI-compatible)
  guardrails.py  the four guardrails
  orchestrator.py
finetune/        LLaMA-Factory configs + seed dataset (alpaca format)
examples/        offline end-to-end demo
docs/            GitHub Pages face (ete.institute palette)
docker/          gateway + model server overlay
```

## Status

Working prototype, honestly labeled: the seed dataset demonstrates the
schema and should be scaled to 1k-3k pairs before production finetuning;
signatures are Ed25519 pending the PQC backend; envelopes are 2.5D
(polygon + altitude band) pending full 3D solids.

---

ÉTÈ Institute · Eternal Terra Ear · 永地耳 · [ete.institute](https://www.ete.institute) · partnership@ete.institute
