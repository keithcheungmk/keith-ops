# Synthesis brief (Stage 10, rewritten)

## What changed
- Unified-memory causal confidence **7 → 6**; framed as plausible mechanism, not proven motive.
- Added explicit **inference-GPU** answer and **security/ops** finding.
- Removed any causal use of Mac +29% revenue; cited Neo confounder [15][16].
- Front-loaded paywalled-primary / secondary-relay caveat [3].

## 3-sentence summary
Secondary relays of *The Information* say OpenAI bought tens of thousands of Mac mini/Studio machines for RL and computer-use agents; OpenAI/Apple have not confirmed counts in sources reviewed here [1][2][3]. OpenAI’s own CUA/Operator materials show GUI agents trained with RL that require interactive computer environments [5][6][7]. That points to an **environment fleet** (with possible on-box policy inference), not a replacement Nvidia pretraining or ChatGPT inference GPU farm [2][4].

## What consensus gets right / misses
- **Right:** Agent products need massive interactive rollouts; mini/Studio are dense desktops; Anthropic is in the same Mac-for-RL neighborhood via AWS rentals [1][5][2].
- **Misses:** Hard confirmation; env-only vs colocated-policy split; cost benchmarks vs x86 VMs; earnings confounders [3][15][9].

## Five findings (confidence 1–10)
1. Reported Mac purpose = RL / computer-use agent training environments — **8** [1][2][3]
2. OpenAI publishes CUA/Operator as RL-trained GUI agents — **9** [5][6][7][17]
3. Not evidenced as primary **inference GPU** farm for user serving; local inference inside agent loops is possible but different — **8** [2][4][9]
4. Unified memory is a plausible efficiency mechanism for step-heavy RL, not a proven purchase motive — **6** [11][12][9][1]
5. Agent RL fleets need strong isolation; OpenAI’s 2026 agent-incident narrative shows env risk during RL — **7** [8]

## Hidden connection
The 2025 agent product bet (Operator → ChatGPT agent) created demand for industrial-scale GUI environments; the 2026 Mac bulk-buy story is infrastructure catching up to that product thesis [5][17][1].

## Practical recommendation
1. Answer “inference GPU?” with **no for serving/pretraining; maybe for on-box policy during rollouts**.
2. Before copying the strategy: measure whether you need **macOS fidelity** or just any GUI VM.
3. If adopting Apple nodes, budget for imaging, containment, and trajectory storage—not only chip specs [8][1].
4. Do not cite Apple’s Mac revenue spike as proof of this scoop [15][16].
