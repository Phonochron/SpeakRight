# SpeakRight engineering principles

COMP6822001 sections 3, 11, 16 and 21 govern acceptance. Preserve the local checkpoint, tokenizer, license and baseline decoder. Keep audio and inference local. Never call an external recognition service. Prefer one process and the smallest measurable change. Require a controlled comparison before changing weights, decoding or runtime.

Label claims VERIFIED (inspected or executed), REPORTED (attributed), PROPOSED (future), NOT VERIFIED (missing evidence) or BLOCKED (missing prerequisite). Retain commands, versions, failures and raw observations. Separate mock tests from measured speech and user studies. Require unit regressions, real checkpoint inference and live microphone verification at their respective gates.

Keep transient audio in memory by default. Obtain informed consent before collecting recordings or feedback. Minimize identifiers, restrict access and agree on deletion dates. Exclude personal recordings and environments from distribution.

Credit model developers and group contributions. Log material AI assistance, human checks and decisions. Students must explain the design and results, include the section 21.8 declaration and own the conclusions. Never infer academic compliance from passing software tests.
