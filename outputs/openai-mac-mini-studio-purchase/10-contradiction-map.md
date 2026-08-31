# Contradiction map (Stage 7)

## Robust overlaps
- OpenAI is shipping computer-use agents trained with RL on GUIs [5][6][7][17].
- Reporting places Mac mini/Studio buys in RL/agent env role, separate from GPU pretraining leases [1][2][3].
- Apple Silicon unified memory is real [11][12]; whether it is the *decisive* reason remains partly interpretive [1][9].

## Conflicts

### C1 — Physics vs fleet topology (impact: **high**)
- **A (systems press):** Unified memory makes Macs uniquely good for agent RL [1][2][9].
- **B (ops skeptic):** The scarce resource is *many independent macOS/GUI environments*; almost any dense PC/VM fleet could work; Apple branding is incidental [2][3].
- **Why both partly right:** Agents need real UIs [5]; unified memory may help on-box policy+env colocation [9], but “tens of thousands” is also a horizontal scaling story [1].
- **Decision impact:** Capex justification and whether x86 VM farms are substitutes.

### C2 — Mac revenue as proof (impact: **medium**)
- **A:** AI lab buying explains Mac strength / shortages [1][2].
- **B:** Official earnings narrative credits MacBook Neo (+ Pro) [15][16].
- **Why both partly right:** Enterprise AI desktops can stress high-RAM mini/Studio SKUs while Neo drives unit/revenue prints [13][15].
- **Decision impact:** Do not use +29% as causal evidence for the OpenAI story.

### C3 — Inference GPU confusion (impact: **high** for the user’s follow-up)
- **A (headline readers):** Macs = new inference GPUs / Nvidia replacement.
- **B (workload split):** Macs = env (+ maybe local policy) nodes; serving/pretraining stay on accelerators [2][4][3].
- **Why both partly right:** Local inference can occur inside the loop [9][10], but that is not ChatGPT fleet inference [2].

## Blind spots
- Power density, macOS licensing/management at 10k+ nodes, and trajectory storage costs: not in sources.
- Direct OpenAI architecture diagrams: missing.
- Head-to-head $/successful-task vs GPU+KVM: missing.

## One question that resolves the biggest contradiction (C1)
**In OpenAI’s Mac fleet, what fraction of nodes run (a) environment-only rollouts with policy elsewhere, versus (b) colocated local policy inference+env on Apple Silicon—and what is the measured step latency/cost vs an equivalent x86 VM fleet?**
