"""Reproducible, explicitly controlled agent traces and HTML review artifact."""

import json
import os
from copy import deepcopy
from html import escape
from pathlib import Path
from types import SimpleNamespace

from antagonist_api.discussion.cases import build_coverage
from antagonist_api.discussion.engine import citation_registry
from antagonist_api.discussion.generation import messages_for, output_schema
from tests.unit.test_phase5_cases import case_record


def main():
    root = Path("docs/milestones/ms4/evidence/phase5-2026-12-01")
    root.mkdir(parents=True, exist_ok=True)
    base = case_record(SimpleNamespace(setenv=lambda k, v: os.environ.__setitem__(k, v)))
    names = ["completed-and-partial", "inflammatory-both-sides", "opinion-with-facts",
        "mixed-points", "unknown-classification", "withheld-binding", "provider-failure",
        "no-main-post-topic", "no-opposing-position", "unavailable-statistics"]
    views = []
    for name in names:
        record = deepcopy(base)
        if name == "inflammatory-both-sides":
            record.sources[2].classification.inflammatory_present = True
        if name == "opinion-with-facts":
            record.sources[2].classification.content_types = ["opinion", "factual_assertion"]
        if name == "mixed-points":
            record.sources[1].classification.stance = "mixed"
            for mention, stance in zip(record.sources[1].mentions, ["supports", "refutes"], strict=True):
                mention.stance = stance
        if name == "unknown-classification":
            record.sources[2].classification.status = "unavailable"
        if name == "withheld-binding":
            for mention in record.sources[1].mentions:
                mention.binding_status, mention.statement_id = "withheld", None
        if name == "provider-failure":
            record.sources[2].analysis = None
            record.sources[2].mentions = []
            record.sources[2].status, record.sources[2].error_code = "error", "provider_unavailable"
        if name == "no-main-post-topic":
            record.schema_version = "discussion-2.0"
            record.target.source_id, record.target.author = None, None
            record.target.text = "How did these economic indicators change?"
        if name == "no-opposing-position":
            record.sources[2].classification.stance = "neutral"
        record.citations = citation_registry(record.sources)
        record.case_coverage = build_coverage(record, main_id=None if name == "no-main-post-topic" else "post",
            target_origin="inferred" if name == "no-main-post-topic" else "main_post")
        before = record.model_copy(deep=True)
        before.case_coverage = None
        trace = dict(evidence_class="controlled fixture; no provider calls", scenario=name,
            record=record.model_dump(mode="json"), before_messages=messages_for(before, "support"),
            before_schema=output_schema(before),
            after_messages={r: messages_for(record, r) for r in ("support", "oppose", "arbiter")},
            after_schema=output_schema(record), output_status="No generation performed")
        (root / (name + ".json")).write_text(json.dumps(trace, indent=2, ensure_ascii=False), encoding="utf-8")
        membership = "".join(f"<li>{escape(m.source_id)}: {escape(m.stance)}; {escape(', '.join(m.sides) or 'shared context')}</li>"
            for m in record.case_coverage.memberships)
        rows = "".join(f"<tr><td>{escape(m.id)}</td><td>{m.numerator} / {m.denominator} {m.unit}</td></tr>"
            for m in record.case_coverage.metrics if m.id.startswith("discussion.") and (m.numerator or m.id.endswith("statistical_context")))
        views.append(f"<article><h2>{escape(name.replace('-', ' ').title())}</h2><p>Controlled evidence; illustrative prose, not a new model result.</p>"
            "<section><h3>Arbiter assessment</h3><p>The participants describe economic changes, with supporting and opposing positions organized separately. The factual record contains both completed and unresolved checks.</p>"
            "<p>Completed checks retain their recorded verdicts. Neither the factual gates nor unavailable statistical context establish the asserted relationship or causality.</p></section>"
            "<div class='cases'><section><h3>Supporting case</h3><p>This case presents the assigned supporting positions and their factual premises.</p><p>Failed or unresolved premises remain visible; inflammatory wording does not change factual status.</p></section>"
            "<section><h3>Opposing case</h3><p>This case presents objections actually expressed by assigned participants.</p><p>An objection is not automatically a successful factual refutation; if none is assigned, the interface says so.</p></section></div>"
            f"<details><summary>Original sources and assignments</summary><ul>{membership}</ul>" +
            "".join(f"<blockquote><b>{escape(s.source.author)}</b>: {escape(s.source.text)}</blockquote>" for s in record.sources) +
            f"</details><details><summary>Exact computed coverage</summary><table>{rows}</table></details>"
            f"<p><a href='evidence/phase5-2026-12-01/{name}.json'>Exact before/after inputs and schemas</a></p></article>")
    html = "<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Phase 5 review</title><style>body{font:16px/1.6 system-ui;background:#fff;color:#172638;max-width:1000px;margin:auto;padding:32px}article,section{border:1px solid #dce3eb;border-radius:16px;padding:22px;margin:20px 0}h1,h2,h3{line-height:1.2}.cases{display:grid;grid-template-columns:1fr 1fr;gap:18px}summary{cursor:pointer}td{padding:8px;border-bottom:1px solid #eee}blockquote{margin:18px 0;padding:12px;background:#f7f9fb}@media(max-width:600px){.cases{display:block}body{padding:16px}} </style><h1>Phase 5: cases and assessment</h1><p>December 1, 2026. Review artifact generated from controlled fixtures. This illustrates structure; the application renders actual validated outputs.</p><details><summary>Before: repeated report structure</summary><p>Each of three agents produces summary paragraphs, a summary and assessment for every source, and conclusion paragraphs. The revised format gives each case its own assigned positions and moves full coverage into details.</p></details>" + "".join(views) + "</html>"
    Path("docs/milestones/ms4/PHASE5_REPORT_PREVIEW.html").write_text(html, encoding="utf-8")
    print(f"Wrote {len(names)} controlled traces and review preview; zero provider calls.")


if __name__ == "__main__":
    main()
