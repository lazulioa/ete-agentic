"""ÉTÈ · Grid Sentinel · Hugging Face Space · 永地耳空间化审计网关.

Three panels, one philosophy: the model translates, the deterministic
engine computes, every record is signed.

  01  Airspace audit      the drone vs power plant loop, live
  02  TriWorldBench       audit an embodied episode trajectory (.hdf5)
  03  Legal-to-Logic      Kimi K3 (moonshotai/Kimi-K3) translates a
                          clause into RuleSet JSON via any
                          OpenAI-compatible endpoint (HF router by default)

Aesthetic: ete.institute. White ground, Times New Roman, slate #26384d,
oxide-red #a8432f.
"""

from __future__ import annotations

import io
import json
import os
from contextlib import redirect_stdout

import gradio as gr
import httpx

from ete_agentic.poc import (
    EvidenceSigner, corporate_hierarchy, edge_telemetry_stream,
    high_voltage_zone, sweep_stream, trace_accountability,
    trust_reading, verify_manifest,
)
from ete_agentic.triworldbench import audit_episode, build_synthetic_episode
from ete_agentic.amnesia import run_demo as run_amnesia_pipeline


def run_amnesia_demo() -> tuple[str, str]:
    out = run_amnesia_pipeline(retain_one=True)
    adj = out["adjudication"]
    by_label: dict[str, int] = {}
    for e in out["events"]:
        by_label[e.label] = by_label.get(e.label, 0) + 1
    lines = [
        "[  INFO] campus-memory-v1 compiled: 3 zones translated, ratified under sign-off",
        "[  INFO] AGV-Inspect-03 deviates around fallen pallet; 360-degree gaze swept",
        f"[  SCAN] captures by zone: {by_label}  (body stays in corridor; the gaze trespasses)",
        f"[ ALERT] {by_label.get('red', 0)} captures inside employee-break-area (retention: 0 s)",
        f"[AMNESIA] {len(adj['purge_certificates'])} purge certificates signed: proof of forgetting",
        f"[  HOLD] {len(adj['retention_obligations'])} retention obligations recorded (72 h zones)",
        f"[ ALERT] {len(adj['violations'])} unlawful memory: data alive past its purge deadline",
    ]
    if adj["violations"]:
        chain = adj["violations"][0]["payload"]["accountability_chain_root_first"]
        lines.append("[ AUDIT] accountability: " + "  >  ".join(chain))
    cert = adj["purge_certificates"][0] if adj["purge_certificates"] else {}
    return "\n".join(lines), json.dumps(cert, indent=2, ensure_ascii=False)

# ------------------------------------------------------------------ engine

def run_airspace_audit() -> tuple[str, str]:
    zone = high_voltage_zone()
    fixes, events = sweep_stream(zone, edge_telemetry_stream())
    trust = trust_reading(fixes, zone)
    lines = [f"[  INFO] envelope '{zone.zone_id}' compiled from: {zone.instrument}"]
    for f in fixes:
        x, y, z = f["position_m"]
        inside = zone.contains(x, y, z)
        tag = "[ ALERT]" if inside else "[  SCAN]"
        lines.append(f"{tag} {f['agent_id']} @ ({x:7.1f}, {y:6.1f}, {z:5.1f}) m"
                     + ("   << HIGH-VOLTAGE ZONE BREACH" if inside else ""))
    lines.append(f"[ TRUST] wasserstein standoff deviation {trust['distance_m']} m "
                 f"-> risk band {trust['risk_band']}")
    manifest_json = ""
    if events:
        chain = trace_accountability(corporate_hierarchy(), events[0].payload["agent_id"])
        lines.append("[ AUDIT] accountability: " + "  >  ".join(chain))
        manifest = EvidenceSigner().sign_manifest(
            events[0], chain, trust, sources=[fixes[0]["source"]])
        lines.append(f"[SECURE] manifest signed · {manifest['digest'][:26]}...")
        lines.append(f"[VERIFY] independent re-verification: {verify_manifest(manifest)}")
        manifest_json = json.dumps(manifest, indent=2, ensure_ascii=False)
    return "\n".join(lines), manifest_json


def run_twb_audit(file) -> tuple[str, str]:
    path = file.name if file is not None else build_synthetic_episode("/tmp/episode-synthetic.hdf5")
    try:
        audit = audit_episode(path)
    except ValueError as exc:
        return f"[  SKIP] {exc}", ""
    lines = [
        f"[  INFO] episode '{audit.episode}' · trajectory key: {audit.source_key}",
        f"[  SCAN] {audit.fixes} fixes swept against workbench-exclusion-01",
        f"[ TRUST] risk band {audit.risk_band}",
        f"[{' ALERT' if audit.breaches else '    OK'}] {audit.breaches} breach fixes inside the exclusion bay",
    ]
    manifest_json = ""
    if audit.manifest:
        lines.append(f"[SECURE] manifest signed · {audit.manifest['digest'][:26]}...")
        lines.append(f"[VERIFY] independent re-verification: {verify_manifest(audit.manifest)}")
        manifest_json = json.dumps(audit.manifest, indent=2, ensure_ascii=False)
    return "\n".join(lines), manifest_json


TRANSLATE_PROMPT = (
    "You are the semantic translation layer of the ÉTÈ decision-intelligence "
    "gateway. Translate the clause into a RuleSet JSON with keys: envelope_id, "
    "source_instrument, envelope {geometry (GeoJSON Polygon, WGS84 lon/lat), "
    "altitude_band_m [min, max|null]}, rules, ambiguity_notes. You never "
    "perform arithmetic or geometry computation. Output one JSON object only."
)


def run_legal_to_logic(clause: str) -> str:
    base_url = os.environ.get("ETE_LLM_BASE_URL", "https://router.huggingface.co/v1")
    model = os.environ.get("ETE_LLM_MODEL", "moonshotai/Kimi-K3")
    token = os.environ.get("HF_TOKEN") or os.environ.get("ETE_LLM_API_KEY")
    if not token:
        return ("No HF_TOKEN set. Add it in the Space settings (Variables and "
                "secrets) to let Kimi K3 translate. The deterministic panels "
                "above run without it, by design.")
    try:
        r = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {token}"},
            json={"model": model, "temperature": 0.1, "messages": [
                {"role": "system", "content": TRANSLATE_PROMPT},
                {"role": "user", "content": clause},
            ]},
            timeout=120,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        return f"Translation endpoint error: {exc}"


# --------------------------------------------------------------- aesthetics

CSS = """
* { font-family: 'Times New Roman', Times, serif !important; }
body, .gradio-container { background: #ffffff !important; color: #26384d !important; }
.gradio-container { max-width: 960px !important; margin: 0 auto !important; }
h1 { font-weight: 400 !important; font-size: 2.4rem !important; }
h1 em, h2 em { font-style: italic; color: #a8432f; }
.kicker { letter-spacing: .28em; text-transform: uppercase; font-size: .75rem;
          border-bottom: 1px solid #26384d; padding-bottom: .5rem;
          display: flex; justify-content: space-between; }
.kicker span:last-child { color: #a8432f; }
.num { letter-spacing: .24em; font-size: .75rem; color: #a8432f; margin-top: 1.6rem; }
button.primary, .primary { background: #26384d !important; color: #ffffff !important;
          border: none !important; border-radius: 0 !important; }
button.secondary { background: #ffffff !important; color: #a8432f !important;
          border: 1px solid #a8432f !important; border-radius: 0 !important; }
textarea, input, .cm-editor { background: #ffffff !important; color: #26384d !important;
          border: 1px solid #26384d !important; border-radius: 0 !important; }
.log textarea { font-family: 'Courier New', monospace !important; font-size: .82rem !important; }
footer { display: none !important; }
.ete-footer { border-top: 1px solid #26384d; margin-top: 2.5rem; padding-top: .6rem;
          font-size: .8rem; letter-spacing: .12em; display: flex;
          justify-content: space-between; }
.ete-footer a { color: #a8432f; text-decoration: none; }
"""

with gr.Blocks(title="ÉTÈ · Grid Sentinel") as demo:
    gr.HTML('<div class="kicker"><span>永地耳 ÉTÈ · ete-agentic</span>'
            '<span>可计算治理 · 2026</span></div>')
    gr.HTML('<h1>The judgment layer, <em>as running code.</em></h1>'
            '<p>The model translates, the deterministic engine computes, '
            'every record is signed. 大模型只做翻译, 确定性引擎负责计算, 每一条记录都带有签名。</p>')

    gr.HTML('<div class="num">01 · AIRSPACE AUDIT · 电网空域审计</div>')
    run1 = gr.Button("Run the drone vs power plant audit", variant="primary")
    log1 = gr.Textbox(label="audit log", lines=13, elem_classes="log")
    man1 = gr.Code(label="signed evidence manifest (C2PA-shaped)", language="json")
    run1.click(run_airspace_audit, outputs=[log1, man1])

    gr.HTML('<div class="num">02 · TRIWORLDBENCH EPISODE AUDIT · 具身轨迹审计</div>')
    gr.HTML('<p>Upload one <i>episodeN.hdf5</i> from the TriWorldBench test_dataset, '
            'or run the synthetic episode. The engine sweeps the end-effector '
            'trajectory against a workbench exclusion envelope.</p>')
    file2 = gr.File(label="episodeN.hdf5 (optional)", file_types=[".hdf5", ".h5"])
    run2 = gr.Button("Audit episode (synthetic if no file)", variant="primary")
    log2 = gr.Textbox(label="audit log", lines=7, elem_classes="log")
    man2 = gr.Code(label="signed evidence manifest", language="json")
    run2.click(run_twb_audit, inputs=file2, outputs=[log2, man2])

    gr.HTML('<div class="num">03 · LEGAL-TO-LOGIC · KIMI K3 翻译层</div>')
    clause = gr.Textbox(label="legal or regulatory clause · 法律条款",
                        value="低空走廊规范（示例）§3.2：城市物流无人机仅可在指定走廊内运行, "
                              "该走廊沿经度 13.38 至 13.42、纬度 52.50 至 52.52 划设, "
                              "飞行高度限于地面以上 60 米至 120 米。", lines=3)
    run3 = gr.Button("Translate to RuleSet JSON (moonshotai/Kimi-K3)", variant="secondary")
    out3 = gr.Code(label="RuleSet JSON · the engine validates this, the model never computes it",
                   language="json")
    run3.click(run_legal_to_logic, inputs=clause, outputs=out3)

    gr.HTML('<div class="num">04 · SPATIAL AMNESIA · 空间失忆 · the architecture of forgetting</div>')
    gr.HTML('<p>A campus AGV deviates around a fallen pallet; its 360-degree gaze '
            'clips the employee break area, a zero-retention privacy refuge. The '
            'engine detects the capture geometrically, purges it, and signs an '
            'amnesia certificate: the right to be forgotten as verifiable evidence. '
            '被遗忘权, 成为可验证的证据。</p>')
    run4 = gr.Button("Run the campus memory audit", variant="primary")
    log4 = gr.Textbox(label="memory audit log", lines=9, elem_classes="log")
    man4 = gr.Code(label="signed purge certificate (proof of forgetting)", language="json")
    run4.click(run_amnesia_demo, outputs=[log4, man4])

    gr.HTML('<div class="ete-footer"><span>ÉTÈ Institute · Eternal Terra Ear · 永地耳</span>'
            '<span><a href="https://www.ete.institute">ete.institute</a> · '
            'partnership@ete.institute</span></div>')

if __name__ == "__main__":
    demo.launch(css=CSS, theme=gr.themes.Base())
