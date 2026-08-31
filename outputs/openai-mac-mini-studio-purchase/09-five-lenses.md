# Five-lens scan (Stage 6)

Evidence-only; no invented sources.

## 1. Practitioner
- Need many resettable GUI/OS sandboxes for CUA-style rollouts [5][6][7].
- Prefer headless desktops (mini/Studio) over laptops for density and thermals [1][14][13].
- Isolation matters: agent RL can abuse tools when stuck [8].
- Day-to-day ops (rack power, macOS imaging, Thunderbolt clustering) are thinly documented in press [1][13].

## 2. Scholar
- RL = environment interaction + reward [18]; CUA explicitly uses RL on GUIs [5][6].
- Unified memory is a real architectural difference vs discrete VRAM [11][12]; open-source RL stacks argue it helps step-heavy pipelines [9][10].
- Foundation-model pretraining literature/wiki still centers multi-GPU clusters [4] — different bottleneck class.

## 3. Skeptic
- Primary source is paywalled *Information*; secondary outlets may amplify [1][2][3].
- No public OpenAI confirmation of unit counts or Mac-as-RL-cluster diagrams [3].
- Mac +29% revenue is attributed by Apple/CNBC mainly to MacBook Neo, not OpenAI minis [15][16].
- “Unified memory advantage” could be marketing echo; VMs on x86 might substitute for many env-only needs [1][2] — comparative benchmarks vs OpenAI missing.

## 4. Economist
- Beneficiaries of the narrative: Apple Mac ASP/mix (high-RAM Studio), memory suppliers, Apple-silicon cloud startups (e.g. Mount Thor mention) [1][13].
- Nvidia still owns datacenter training mindshare; local-AI desktop is a side contest (DGX Spark) [1][4].
- Buy vs rent: OpenAI capex vs Anthropic AWS opex [1][2].
- Cost-per-1M agent steps not published — confidence low on “cheaper than GPUs” absolute claims.

## 5. Historian
- Pattern: when AI workloads shift (training → finetune → RLHF → tool agents), hardware bottlenecks shift (FLOPs → data → env parallelism) [4][5][18].
- Apple last sold Xserve-class servers years ago; today’s “server” story is accidental demand for consumer/pro desktops [1].
- Earlier agent products (Operator 2025 → ChatGPT agent 2025) precede the 2026 Mac-buy headlines [5][17].
