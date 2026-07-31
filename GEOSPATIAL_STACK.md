# The 2026 geospatial AI stack, mapped onto ÉTÈ

Six open projects define this year's AI+GIS wave. None of them competes
with ÉTÈ, because all six answer the same class of question: what does
the Earth data say. ÉTÈ answers the other one: who is accountable, and
can the claim be re-run by a third party. That makes the whole stack
upstream of the judgment layer, exactly like GIS / BIM / IoT in the BP:
we overlay, we ingest, we adjudicate, we sign.

Claims about release status, papers and awards below follow the source
article (地理资料库, Jul 2026); verify any you plan to cite in a deck.

## Verdicts at a glance

| Project | What it is | ÉTÈ seam | Verdict |
|---|---|---|---|
| segment-geospatial (SamGeo3 / SAM3) | zero-shot EO segmentation to GeoJSON | perception -> envelope proposals (`eo.py`, built) | Adopt now |
| Earth-Agent (opendatalab) | LLM + 104 remote-sensing tools | evidence generator feeding Guardrail 01 sources | Pilot |
| GeoAgent (opengeos, QGIS) | natural-language QGIS operation, local models | demo and delivery channel for land / city clients | Adopt lightly |
| ThinkGeo (mbzuai-oryx) | 486-task geospatial reasoning benchmark | evaluation set for the translation layer | Watch, use for evals |
| Text2Earth (BUAA) | text-to-satellite-image generation, 1.3B | the adversary the evidence registry exists for | Handle with care |
| Earth Copilot (Microsoft) | chat over Planetary Computer, 130+ datasets | data plane for the Landscape Instrument | Interop, watch |

## 01 · segment-geospatial: adopted, code in the repo

The strongest fit, so it is now a module: `src/ete_agentic/eo.py`.
SamGeo3 turns imagery into vector footprints with three lines
(`pip install "segment-geospatial[samgeo3]"`, then `generate` and
`raster_to_vector`); the adapter consumes that GeoJSON and compiles it
into exclusion envelope proposals. The architectural rule it enforces is
the one to say out loud to investors and regulators:

    Perception models propose geometry. People ratify it.
    The deterministic engine enforces it.

Every SAM3-derived envelope enters graded MEDIUM with provenance
attached (Guardrails 01 and 03), ratification requires a human sign-off
token that binds the geometry to a named legal instrument (Guardrail
04), and `audit_track` refuses unratified envelopes outright, so model
output can never launder itself into enforcement. Pipeline:

    satellite image -> SAM3 -> GeoJSON -> propose_envelopes()
                    -> ratify(instrument, signoff) -> sweep -> signed manifest

Try it offline: `python -m ete_agentic.eo` (synthetic samgeo-shaped
output, 2 proposals, 1 ratified, breach audit, signed manifest).

## 02 · Earth-Agent: an evidence generator, not a judge

Earth-Agent's 104 tools (indices, change detection, statistics) produce
exactly the kind of upstream analysis ÉTÈ's records must cite. The
integration is not to become Earth-Agent but to treat its outputs as
sources: an urban-expansion analysis becomes a `sources` entry in a
signed record, with its tool chain named. The differentiator to keep
sharp: Earth-Agent runs analyses; ÉTÈ produces adjudications any third
party can recompute. A pilot worth doing after the funding round: run
one Earth-Agent workflow, wrap its outputs in the evidence layer, show
the same analysis twice, once as a chat answer and once as a signed,
re-runnable record. That contrast is the product.

## 03 · GeoAgent: the demonstration channel

A QGIS plugin that takes natural language and drives the Processing
Toolbox, with Ollama support so models and data stay on the machine.
For ÉTÈ this is a delivery surface: land administrations, city clients
and Terra Forum visitors already live in QGIS. A thin ÉTÈ QGIS action
(select an envelope layer, sweep a trajectory layer, emit a signed
manifest) rides the same plugin ecosystem. The local-model story also
matches the sovereignty framing in the BP: nothing leaves the machine.

## 04 · ThinkGeo: an exam, and a caution

A benchmark of multi-step geospatial reasoning tasks where, per the
article, GPT-4o scores 38.6 percent. Two uses. First, evaluation: before
claiming Kimi K3 or the Qwen3 LoRA "understands" spatial clauses, run
the translation layer against ThinkGeo-style tasks and publish the
number, in the same spirit as the TriWorldBench adapter. Second, the
caution it hands you for the pitch: general models fail most multi-step
spatial reasoning, which is precisely why ÉTÈ routes every spatial
computation to a deterministic engine. A 38.6 percent reasoner is an
unacceptable judge and an excellent translator under guardrails.

## 05 · Text2Earth: the adversary that proves the registry

A model that generates photorealistic satellite imagery from text,
including SAR and NIR bands, and edits real scenes ("turn this farmland
into a solar plant"). For an evidence institute this is the threat
model made flesh: EO imagery stops being self-evidencing the moment
generation is this cheap. Two responses, both on-thesis. Defensive:
C2PA-shaped provenance for EO inputs, ingestion-time hashing, and
labeling of any synthetic imagery entering the registry; "we can tell
you which pixels have a chain of custody" becomes a service line.
Constructive: clearly-labeled synthetic scenes as stress tests for
envelopes and sweeps, never as evidence. Do not use generated imagery
in any evidentiary artifact, including demos that could be screenshotted
as if real.

## 06 · Earth Copilot: the data plane, not the trust plane

Microsoft's open agent over the Planetary Computer's 130+ datasets.
Useful as a source of authoritative rasters and time series for the
Landscape Instrument and for envelope construction (coastlines,
land-cover change, disaster extents). The line to hold in any
partnership conversation: Copilot explores data, ÉTÈ certifies claims
about it. Interoperate at the dataset level (STAC, GeoJSON), keep the
signature layer yours.

## Foundation models footnote

Prithvi-EO-2.0, OlmoEarth and TESSERA-class EO foundation models are the
finetunable perception base the same way Qwen3 is the finetunable
translation base: relevant when a client needs a custom detector whose
outputs feed `propose_envelopes`, and out of scope until then.

## One paragraph for the deck

The 2026 geospatial AI stack made Earth perception cheap: SAM3 segments
without labels, agents run GIS analyses from a sentence, and generative
models now fabricate convincing satellite imagery. Cheap perception and
cheap fabrication create exactly one scarce asset: adjudication that a
third party can re-run. ÉTÈ sits above the entire stack as that layer,
ingesting its outputs as graded, provenance-carrying proposals and
emitting signed, deterministic, re-computable judgments.
