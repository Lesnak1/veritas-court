# ⚖️ VeritasCourt: Decentralized AI Dispute Resolution & Subjective Arbitration Primitive

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![GenLayer Network](https://img.shields.io/badge/GenLayer-Intelligent%20Contract-00f2fe.svg)](https://docs.genlayer.com)
[![GenVM Python](https://img.shields.io/badge/GenVM-py--genlayer%20v0.2.7-8a2be2.svg)](https://github.com/genlayerlabs)
[![Tests: Direct Mode](https://img.shields.io/badge/Tests-Direct%20VM%20Passing-00f5a0.svg)](#-test-suite--verification)

**VeritasCourt** is a universal, decentralized subjective dispute resolution and evidence adjudication primitive built natively on GenLayer. It functions as an on-chain **AI Jury and Arbitration Court** for Web3 protocols, prediction markets, freelance marketplaces, and autonomous agent-to-agent contracts.

---

## 🎯 The Problem & Value Proposition

Traditional smart contracts are fundamentally incapable of adjudicating subjective disputes (e.g. *"Did the freelance developer deliver according to spec?"*, *"Was the API SLA breached?"*, *"Did the real-world event meet resolution criteria?"*).

Existing solutions rely on human token-voting juries (e.g. Kleros, UMA), which suffer from:
- Slow multi-week voting cycles
- High voter coordination costs & low participation
- Susceptibility to 51% stake bribing

**VeritasCourt solves this natively with GenLayer's Optimistic Democracy**:
1. **Bilateral Evidence Grounding (`gl.nondet.web.get`)**: Validators independently retrieve plaintiff and defendant evidence from live web endpoints, IPFS hashes, and SLA audit logs.
2. **Neural Consensus Jury (`gl.vm.run_nondet_unsafe`)**: Validators evaluate claims against contractual terms under the **Equivalence Principle** (strict verdict matching and ±6% damages tolerance).
3. **Deterministic Financial Settlement (`emit_transfer`)**: Funds are immediately distributed to the prevailing party on finality according to the agreed damages percentage.

---

## 🏛️ System Architecture

```mermaid
sequenceDiagram
    autonumber
    actor Plaintiff as 👤 Plaintiff
    participant Court as ⚖️ VeritasCourt (GenVM)
    actor Defendant as 👤 Defendant
    participant Validators as 🧑‍⚖️ GenLayer Validators (AI Jury)
    participant Web as 🌐 Evidence Sources (APIs / IPFS)

    Plaintiff->>Court: file_dispute(defendant, spec, p_evidence) + deposit
    Defendant->>Court: submit_defense_evidence(d_evidence)
    
    rect rgb(15, 23, 42)
        Note over Court,Validators: Non-Deterministic Multi-Validator Jury Consensus
        Validators->>Web: Fetch plaintiff & defendant evidence via gl.nondet.web.get
        Validators->>Validators: gl.nondet.exec_prompt(Evaluate breach & damages)
        Validators->>Validators: Equivalence Principle Check (Verdict Match & ±6% damages tolerance)
    end

    alt Plaintiff Wins (100% damages)
        Court->>Plaintiff: emit_transfer(escrow_amount) [PLAINTIFF_WINS]
    else Split Settlement
        Court->>Plaintiff: emit_transfer(p_share)
        Court->>Defendant: emit_transfer(d_share)
    else Defendant Wins
        Court->>Defendant: emit_transfer(escrow_amount) [DEFENDANT_WINS]
    end
```

---

## 🔬 Equivalence Principle Rules (`validator_fn`)

| Dimension | Rule |
|---|---|
| **Verdict Determination** | Must match exact ruling (`PLAINTIFF_WINS`, `DEFENDANT_WINS`, `SPLIT_EQUAL`, `DISMISSED`) |
| **Damages Allocation** | Continuous percentage (0–100%) must agree within **`±6% tolerance`** |
| **Evidence Fetching** | Both parties' URLs fetched independently by each validator |

---

## 🧪 Test Suite & Verification

```bash
pytest tests/direct/ -v
```

### Verified Scenarios:
1. `test_veritas_court_full_ruling_and_settlement`:
   - Plaintiff files 50 GEN dispute against contractor for SLA uptime failure.
   - Defendant submits counter-evidence.
   - Validators reach consensus on `PLAINTIFF_WINS` (100% damages) and release 50 GEN to plaintiff.
2. `test_split_equal_ruling`:
   - Mutual fault contract ambiguity results in `SPLIT_EQUAL` 50/50 restitution.
3. `test_insufficient_fee_revert`:
   - Reverts claims deposited without required arbitration fee.

---

## 📄 License

MIT © [Lesnak1](https://github.com/Lesnak1) & GenLayer Community
