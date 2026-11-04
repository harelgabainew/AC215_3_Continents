# Jev regression recordings

`recordings.json.gz` preserves actual Jev 1.14.0 graph responses from the selected
refined experiment and the targeted two-stage grounding responses, recorded
November 4, 2026. It includes one/two/three/six statements, overflow, no claims,
negation, OR/conditional relationships, shared context and a known abstention.
These are regression replays, not an independently held-out accuracy estimate.
`fred.json.gz` contains sanitized HTTP observations from the November 4 live
handoff experiment. Tests never refresh these recordings or use them at runtime.
