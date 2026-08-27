# ⚖️ VeritasCourt: Decentralized AI Dispute Resolution & Subjective Arbitration Primitive

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![GenLayer Network](https://img.shields.io/badge/GenLayer-Intelligent%20Contract-00f2fe.svg)](https://docs.genlayer.com)
[![GenVM Python](https://img.shields.io/badge/GenVM-py--genlayer%20v0.2.7-8a2be2.svg)](https://github.com/genlayerlabs)
[![Tests: Direct Mode](https://img.shields.io/badge/Tests-Direct%20VM%20Passing%20(7%2F7)-00f5a0.svg)](#-test-suite--verification)

**VeritasCourt** is a universal, decentralized subjective dispute resolution and evidence adjudication primitive built natively on GenLayer. It functions as an on-chain **AI Jury and Arbitration Court** for Web3 protocols, prediction markets, freelance marketplaces, and autonomous agent-to-agent contracts.

---

## 🎯 The Problem & GenLayer Value Proposition

Traditional smart contracts are fundamentally incapable of adjudicating subjective disputes (e.g. *"Did the freelance developer deliver according to spec?"*, *"Was the API SLA breached?"*, *"Did the real-world event meet resolution criteria?"*).

Existing solutions rely on human token-voting juries (e.g. Kleros, UMA), which suffer from slow multi-week voting cycles, high voter coordination costs, low participation, and susceptibility to 51% stake bribing.

**VeritasCourt solves this natively with GenLayer's Optimistic Democracy**:
1. **Bilateral Evidence Grounding (`gl.nondet.web.get`)**: Validators independently retrieve plaintiff and defendant evidence from live web endpoints, IPFS hashes, and SLA audit logs.
2. **Neural Consensus Jury (`gl.vm.run_nondet_unsafe`)**: Validators evaluate claims against contractual terms under the **Equivalence Principle** with strict categorical consensus and exact payout preservation.
3. **Deterministic Financial Settlement (`emit_transfer`)**: Funds are immediately distributed to the prevailing party on finality according to exact, mathematically bound damages percentages.

---

## 🏛️ Exact Payout Preservation & Verdict Binding

To eliminate on-chain financial discrepancies or numeric drift between leader and validator executions, VeritasCourt enforces **Strict Verdict-to-Damages Binding**:

| Verdict Category | Plaintiff Damages % | Defendant Share % | Payout Execution Rule |
|---|---|---|---|
| **`PLAINTIFF_WINS`** | **`100%`** | **`0%`** | Exact 100% escrow transferred to Plaintiff |
| **`DEFENDANT_WINS`** | **`0%`** | **`100%`** | Exact 100% escrow transferred to Defendant |
| **`SPLIT_EQUAL`** | **`50%`** | **`50%`** | Exact 50/50 pro-rata split (`escrow // 2`) |
| **`DISMISSED`** | **`0%`** | **`0%`** | Dispute dismissed; escrow refunded to Plaintiff |

### Key Consensus Guarantees:
- **Zero Financial Discrepancy**: Validators must agree on the exact categorical verdict (`lead_verdict == val_verdict`). Continuous numeric floats/percentages are completely eliminated from consensus payloads.
- **Deterministic Damages Derivation**: The contract deterministically derives the damages percentage directly from the agreed verdict tier, ensuring 100% financial equivalence regardless of which validator serves as leader.
- **Validator Disagreement Protection**: If validators reach conflicting verdicts, consensus strictly fails closed (`gl.vm.run_nondet_unsafe` reverts), the dispute remains safely open, and zero funds move.
- **Claim Finality**: Disputes transition permanently to `is_finalized = True` upon settlement, preventing double adjudication or fund extraction attacks.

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
        Validators->>Validators: gl.nondet.exec_prompt(Evaluate breach & select exact categorical verdict)
        Validators->>Validators: Equivalence Principle Check (Strict Verdict Equality: lead_verdict == val_verdict)
    end

    alt Plaintiff Wins (100% damages)
        Court->>Plaintiff: emit_transfer(escrow_amount) [PLAINTIFF_WINS]
    else Split Equal (50/50 restitution)
        Court->>Plaintiff: emit_transfer(escrow // 2)
        Court->>Defendant: emit_transfer(escrow - (escrow // 2))
    else Defendant Wins (0% damages)
        Court->>Defendant: emit_transfer(escrow_amount) [DEFENDANT_WINS]
    else Dismissed / Unproven
        Court->>Plaintiff: emit_transfer(escrow_amount) [DISMISSED refund]
    end
```

---

## 📁 Repository Structure

```
veritas-court/
├── contracts/
│   └── veritas_court.py       # Core Intelligent Contract on GenVM with exact categorical verdict binding
├── tests/
│   ├── direct/
│   │   └── test_veritas_court.py # Direct in-memory VM test suite (7 verified scenarios)
│   └── integration/
│       └── test_veritas_court_integration.py # Live RPC deployment tests
├── client.ts                  # TypeScript GenLayer client integration SDK
├── package.json               # genlayer-js & development dependencies
├── requirements.txt           # Python dependencies (genlayer, pytest)
├── pytest.ini                 # Pytest collection configuration
├── gltest.config.yaml         # GenLayer network configuration
└── README.md                  # Complete architectural & technical documentation
```

---

## 💻 GenLayer Client Integration (`client.ts`)

```typescript
import { getGenLayerClient, fileDispute, submitDefenseEvidence, adjudicateDispute, getDispute } from './client';

const client = getGenLayerClient('0xYourPrivateKey...');
const contractAddress = '0x34f56c3e861f33D4ECa8eaff3df97FeA092a0761';

// 1. File Dispute (50 GEN escrow + 1 GEN fee)
const tx1 = await fileDispute(client, contractAddress, '0xDefendantAddress...', 'API SLA breach', 'https://status.example.com/report', 50);

// 2. Defendant Submits Defense Evidence
const tx2 = await submitDefenseEvidence(client, contractAddress, 0, 'https://status.example.com/counter-evidence');

// 3. Trigger Neural Consensus Adjudication
const tx3 = await adjudicateDispute(client, contractAddress, 0);

// 4. Query Finalized Verdict
const dispute = await getDispute(client, contractAddress, 0);
console.log(`Verdict: ${dispute.verdict}, Damages %: ${dispute.damages_pct_to_plaintiff}%, Status: ${dispute.status}`);
```

---

## 🧪 Test Suite & Verification

Run the complete direct test suite:

```bash
pytest tests/direct/ -v
```

### Verified Test Scenarios (7/7 Tests Passing):
1. `test_veritas_court_full_ruling_and_settlement`:
   - Plaintiff files 50 GEN dispute against contractor for SLA uptime failure.
   - Defendant submits counter-evidence.
   - Validators reach consensus on `PLAINTIFF_WINS` (100% damages) and release 50 GEN to plaintiff.
2. `test_defendant_wins_settlement`:
   - Valid fulfillment results in `DEFENDANT_WINS` and 100% escrow transfer to defendant.
3. `test_split_equal_ruling`:
   - Mutual fault contract ambiguity results in `SPLIT_EQUAL` exact 50/50 restitution.
4. `test_dismissed_dispute_refunds_plaintiff`:
   - Unproven claims trigger `DISMISSED` and 100% refund of escrow to plaintiff.
5. `test_self_dispute_reverts`:
   - Prevents filing a dispute against one's own address.
6. `test_validator_disagreement_consensus_failure`:
   - Adversarial test proving that validator disagreement reverts fail-closed with 0 funds moved.
7. `test_insufficient_fee_revert`:
   - Reverts claims deposited without required minimum 1 GEN arbitration fee.

---

## 📄 License

MIT © [Lesnak1](https://github.com/Lesnak1) & GenLayer Community
