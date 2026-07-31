# Running ÉTÈ on Hugging Face · Kimi K3 · TriWorldBench

Three tracks, each independently runnable. Track A puts the instrument on
a public URL in your aesthetic. Track B wires Kimi K3 in as the
translation layer. Track C turns TriWorldBench episodes into audited,
signed telemetry. 大模型只做翻译, 确定性引擎负责计算, 每一条记录都带有签名。

---

## Track A · Deploy the Space (public demo at hf.co/spaces)

The Space lives in `spaces/`: a Gradio app styled after ete.institute
(white ground, Times New Roman, slate #26384d, oxide-red #a8432f), with
three panels: the airspace audit, TriWorldBench episode auditing, and
the Kimi K3 translator.

1. Create the Space. On huggingface.co: New > Space > name it
   `ete-grid-sentinel` (owner: your account or an `ete-institute` org),
   SDK: Gradio, hardware: CPU basic (free; the deterministic engine
   needs nothing more).
2. Prepare the working tree locally:
   ```bash
   cd ete-agentic/spaces
   ./sync_package.sh          # copies src/ete_agentic next to app.py
   ```
3. Push it:
   ```bash
   git clone https://huggingface.co/spaces/<you>/ete-grid-sentinel
   cp -r app.py README.md requirements.txt ete_agentic ete-grid-sentinel/
   cd ete-grid-sentinel && git add . && git commit -m "grid sentinel v0.1" && git push
   ```
4. The Space builds from `requirements.txt` and serves `app.py`. Panels
   01 and 02 work immediately; they are pure deterministic engine.
5. Optional, for panel 03: Space Settings > Variables and secrets > add
   secret `HF_TOKEN` (a token from your HF account with inference
   permission). Nothing else changes; the app reads it from the
   environment.

Re-deploying after code changes is `./sync_package.sh` plus commit and
push. The Space README front matter (`sdk: gradio`, `app_file: app.py`)
is already written.

## Track B · Kimi K3 as the Legal-to-Logic translator

Kimi K3 released as open weights on July 27, 2026: `moonshotai/Kimi-K3`,
2.8T-parameter MoE, native vision, 1M context, under the Kimi K3
License. Two honest consequences for ÉTÈ:

- At 2.8T parameters it is an API-served model for you, not a
  self-hosted or finetunable one. Serving it yourself means a GPU
  cluster; finetuning it is out of reach and unnecessary.
- Your architecture already absorbs this perfectly: the gateway only
  speaks OpenAI-compatible chat, so Kimi K3 is a configuration value,
  not a code change.

Wiring, in order of practicality:

1. Hosted through Hugging Face Inference Providers (easiest):
   ```bash
   export ETE_LLM_BASE_URL=https://router.huggingface.co/v1
   export ETE_LLM_MODEL=moonshotai/Kimi-K3
   export ETE_LLM_API_KEY=hf_...        # your HF token
   python examples/demo_run.py          # or use LLMClient directly
   ```
   The Space's panel 03 uses exactly this path with `HF_TOKEN`.
2. Moonshot's own API: set `ETE_LLM_BASE_URL` to their OpenAI-compatible
   endpoint and `ETE_LLM_API_KEY` to a Moonshot key. Same client.
3. Self-hosted, only if a partner gives you a cluster: vLLM serves the
   released weights; point `ETE_LLM_BASE_URL` at it.

Division of labor that keeps the story clean: Kimi K3 is the zero-shot
frontier translator (long documents, vision input later); the Qwen3 LoRA
in `finetune/` remains your finetunable, private-deployment translator
via LLaMA-Factory. Both sit behind the same client; the deterministic
engine treats them identically and validates everything they emit.

## Track C · TriWorldBench episodes as audited telemetry

The dataset (`TriWorldBench/Dataset` on Hugging Face) ships 500 test
episodes and a 100-episode validation bundle: `data/episodeN.hdf5`
trajectory/action sequences, first frames, and per-episode instructions,
derived from RoboTwin2.0 dual-arm manipulation.

Position it precisely: TriWorldBench evaluates world models that
generate the robot world; ÉTÈ audits trajectories. You are not
submitting to the leaderboard (that requires generating tri-view
videos). You are using its episodes as real embodied telemetry, swept
against a machine-safety envelope, producing signed manifests. That is
the "judgment layer for the machine economy" claim demonstrated on a
public embodied-AI benchmark, and it is a strong Lab 3 exhibit.

1. Download and extract (the small test bundle is 32 MB):
   ```bash
   pip install -U "huggingface_hub[cli]"
   hf download TriWorldBench/Dataset test_dataset.tar.gz \
      --repo-type dataset --local-dir twb
   tar -xzf twb/test_dataset.tar.gz -C twb
   ```
2. Audit one episode:
   ```bash
   python -m ete_agentic.triworldbench twb/test_dataset/data/episode1.hdf5
   ```
3. Audit a batch and collect signed manifests:
   ```python
   from ete_agentic.triworldbench import audit_dataset
   results = audit_dataset("twb/test_dataset/data", limit=50)
   for r in results:
       print(r.episode, r.fixes, r.breaches, r.risk_band)
   ```
4. Or skip the download entirely: `python -m ete_agentic.triworldbench`
   builds a synthetic schema-compatible episode and audits it, which is
   also what the Space's panel 02 does when no file is uploaded.

One caveat, stated in the adapter docstring too: the benchmark's public
README specifies the folder layout but not the HDF5 key names, so the
loader is tolerant (it prefers end-effector / pose style keys and falls
back to the longest (T, >=3) float array, reading columns 0:3 as x, y, z
in meters). Open one real episode after download and confirm the key it
picked is the end-effector pose; adjust `PREFERRED_KEYS` if the schema
names differ. The workbench envelope coordinates are illustrative and
should be re-scaled once you see real trajectory ranges.

## The aesthetic, carried through

Both the Space (`spaces/app.py` CSS) and the repo docs page
(`docs/index.html`) hold the same surface: white ground, Times New
Roman, slate #26384d body, oxide-red #a8432f accents and italics,
thin 1px slate rules, uppercase letterspaced kickers, bilingual EN/中文
labels. The audit logs render in Courier inside that frame, so the
instrument reads as ete.institute even on hf.co.

## Track D · Embed the instrument in www.ete.institute

`docs/embed-grid-sentinel.html` is both a standalone page and a
copy-paste snippet (marked SNIPPET START / SNIPPET END) that drops into
the existing single-page site as a new section, in the site's own
surface. It is fully scoped (`.ete-gw` prefix), so it cannot disturb the
site's CSS.

1. Deploy the Space first (Track A) and copy its direct subdomain from
   the Space page: three-dot menu > "Embed this Space". The pattern is
   `https://<owner>-<space-name>.hf.space`, lowercased, dots and
   underscores turned into dashes.
2. In the snippet, replace the one placeholder
   `https://YOUR-USERNAME-ete-grid-sentinel.hf.space` (it appears twice:
   the SPACE_URL constant and the "open full screen" link).
3. Paste the snippet into the site's HTML where the section belongs, for
   instance between "02 Trust-as-a-Service" and "03 Methodology", or
   give it its own route at `#/gateway` and link it from the nav next to
   Instrument.
4. Design of the embed, deliberate: the iframe does not load on page
   view. A gated panel in the site's style shows a RUN THE INSTRUMENT
   button; only the visitor's click creates the iframe. That matches the
   site's consent pattern (the AV-mode gate) and keeps the published
   privacy notice honest, because the page makes zero hf.space requests
   until activation.
5. Update the privacy notice's "Third-party requests" paragraph with one
   line: "The Agent Gateway section, when activated by click, loads the
   live instrument from huggingface.co infrastructure (*.hf.space)."
6. Alternative for a fuller integration: Gradio's web component
   (`<script type="module" src=".../gradio.js"></script>` plus
   `<gradio-app src="...">`) renders without iframe chrome and
   auto-sizes, but it loads a script on page view for every visitor,
   which sits less comfortably with the no-tracker notice. The gated
   iframe is the recommended default; switch only if the seam bothers
   you visually.

If the Space sleeps (free CPU Spaces sleep after inactivity), the first
click wakes it and shows HF's build screen for a few seconds inside the
panel; upgrading the Space to persistent hardware removes that pause for
Terra Forum demo days.

## Verify before you show it

```bash
pytest -q                      # 9 tests: geometry, rerun, signatures, adapter
python -m ete_agentic.poc      # terminal demo
python spaces/app.py           # the Space, locally at localhost:7860
```
