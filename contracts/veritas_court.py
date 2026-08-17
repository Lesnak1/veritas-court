# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""
VeritasCourt: Decentralized Subjective Dispute Resolution & Evidence Adjudication Primitive on GenLayer.

A universal, reusable arbitration primitive for Web3 protocols, prediction markets,
and agent contracts. Allows parties to lock arbitration stakes and submit subjective evidence
(IPFS links, signed contracts, live web evidence). GenLayer validators act as an impartial
decentralized jury, reaching consensus on liability and exact damages under the Equivalence Principle.

Key Solvency & Consensus Guarantees:
- Strict Verdict-to-Damages Binding: Every verdict deterministically binds to an exact payout tier:
  * "PLAINTIFF_WINS": exactly 100% escrow to plaintiff, 0% to defendant
  * "DEFENDANT_WINS": exactly 0% to plaintiff, 100% escrow to defendant
  * "SPLIT_EQUAL": exactly 50% to plaintiff, 50% to defendant
  * "DISMISSED": dispute dismissed, escrow refunded to depositor
- Exact Payout Preservation: Eliminates numeric drift / tolerance mismatch between leader & validator
- Strict percentage bounds [0, 100] and bidirectional claim state finality
"""

from genlayer import *
from dataclasses import dataclass
import json


# Allowed deterministic verdict categories
VALID_VERDICTS = ["PLAINTIFF_WINS", "DEFENDANT_WINS", "SPLIT_EQUAL", "DISMISSED"]


@allow_storage
@dataclass
class Dispute:
    dispute_id: u256
    plaintiff: Address
    defendant: Address
    dispute_spec: str
    evidence_plaintiff_url: str
    evidence_defendant_url: str
    escrow_amount: u256  # Disputed amount
    arbitration_fee: u256
    status: str  # "OPEN", "ADJUDICATED", "SETTLED"
    verdict: str  # "PLAINTIFF_WINS", "DEFENDANT_WINS", "SPLIT_EQUAL", "DISMISSED"
    damages_pct_to_plaintiff: u32  # 0, 50, or 100 strictly bound to verdict
    ruling_rationale: str
    is_finalized: bool


class VeritasCourt(gl.Contract):
    """Universal Decentralized AI Dispute Resolution Court for GenLayer with Exact Payout Binding."""

    disputes: TreeMap[u256, Dispute]
    dispute_counter: u256
    min_arb_fee: u256

    def __init__(self):
        self.dispute_counter = u256(0)
        self.min_arb_fee = u256(1 * 10**18)  # 1 GEN minimum arbitration fee

    @gl.public.write.payable
    def file_dispute(
        self,
        defendant: str,
        dispute_spec: str,
        evidence_plaintiff_url: str,
    ) -> u256:
        """
        Plaintiff files a dispute, locks the disputed escrow amount and pays the initial arbitration fee.
        """
        total_deposit = gl.message.value
        if total_deposit <= self.min_arb_fee:
            raise gl.vm.UserError("Deposit must cover both the disputed amount and minimum arbitration fee (1 GEN).")

        defendant_addr = Address(defendant)
        if defendant_addr == gl.message.sender_address:
            raise gl.vm.UserError("Cannot file a dispute against yourself.")

        dispute_id = self.dispute_counter
        self.dispute_counter = self.dispute_counter + u256(1)

        escrow_val = total_deposit - self.min_arb_fee

        self.disputes[dispute_id] = Dispute(
            dispute_id=dispute_id,
            plaintiff=gl.message.sender_address,
            defendant=defendant_addr,
            dispute_spec=dispute_spec,
            evidence_plaintiff_url=evidence_plaintiff_url,
            evidence_defendant_url="",
            escrow_amount=escrow_val,
            arbitration_fee=self.min_arb_fee,
            status="OPEN",
            verdict="NONE",
            damages_pct_to_plaintiff=u32(0),
            ruling_rationale="",
            is_finalized=False,
        )

        return dispute_id

    @gl.public.write
    def submit_defense_evidence(self, dispute_id: u256, evidence_defendant_url: str) -> None:
        """Defendant attaches their counter-evidence link prior to adjudication."""
        d = self.disputes.get(dispute_id, None)
        if d is None:
            raise gl.vm.UserError("Dispute not found.")

        if gl.message.sender_address != d.defendant:
            raise gl.vm.UserError("Only the registered defendant can submit defense evidence.")

        if d.status != "OPEN" or d.is_finalized:
            raise gl.vm.UserError("Dispute is no longer open for evidence submission.")

        d.evidence_defendant_url = evidence_defendant_url
        self.disputes[dispute_id] = d

    @gl.public.write
    def adjudicate_dispute(self, dispute_id: u256) -> None:
        """
        Triggers multi-validator neural consensus adjudication.
        Validators fetch web evidence from both parties, evaluate claims against contract spec,
        reach exact consensus on categorical verdict, and deterministically settle funds with zero drift.
        """
        d = self.disputes.get(dispute_id, None)
        if d is None or d.status != "OPEN" or d.is_finalized:
            raise gl.vm.UserError("Dispute does not exist or has already reached finality.")

        spec = d.dispute_spec
        p_url = d.evidence_plaintiff_url
        d_url = d.evidence_defendant_url
        escrow_val = d.escrow_amount
        plaintiff_str = str(d.plaintiff)
        defendant_str = str(d.defendant)

        def leader_fn() -> dict:
            p_evidence = ""
            d_evidence = ""

            if p_url and p_url.startswith("http"):
                try:
                    res_p = gl.nondet.web.get(p_url)
                    p_evidence = res_p.body.decode("utf-8", errors="replace")[:2000] if hasattr(res_p, "body") else str(res_p)[:2000]
                except Exception:
                    p_evidence = "Plaintiff evidence fetch failed or timed out."

            if d_url and d_url.startswith("http"):
                try:
                    res_d = gl.nondet.web.get(d_url)
                    d_evidence = res_d.body.decode("utf-8", errors="replace")[:2000] if hasattr(res_d, "body") else str(res_d)[:2000]
                except Exception:
                    d_evidence = "Defendant evidence fetch failed or timed out."

            prompt = f"""
            You are the VeritasCourt Decentralized Arbitrator on GenLayer.
            Evaluate this contractual dispute impartially based on contract terms and submitted evidence.

            === DISPUTE SPECIFICATION & CONTRACT TERMS ===
            {spec}

            === PLAINTIFF CLAIMS & EVIDENCE ({p_url}) ===
            {p_evidence}

            === DEFENDANT CLAIMS & EVIDENCE ({d_url}) ===
            {d_evidence}

            Deliver your verdict strictly from the 4 allowed categories:
            1. "verdict": Must be EXACTLY one of:
               - "PLAINTIFF_WINS": Complete breach proven, plaintiff entitled to 100% damages.
               - "DEFENDANT_WINS": Defendant fulfilled all obligations, entitled to 100% escrow.
               - "SPLIT_EQUAL": Mutual partial fault or shared responsibility (exact 50/50 split).
               - "DISMISSED": Insufficient evidence or unprovable claims (0% damages, deposit refunded).
            2. "rationale": Concise 1-2 sentence legal reasoning.

            Respond ONLY with a valid JSON object matching this schema:
            {{
                "verdict": "PLAINTIFF_WINS"|"DEFENDANT_WINS"|"SPLIT_EQUAL"|"DISMISSED",
                "rationale": "string"
            }}
            """
            res = gl.nondet.exec_prompt(prompt, response_format="json")
            if not isinstance(res, dict):
                raise gl.vm.UserError("Arbitrator response must be a JSON dictionary.")
            return res

        def validator_fn(leaders_res: gl.vm.Result) -> bool:
            """
            Validators independently verify evidence and enforce the Equivalence Principle:
            - Categorical verdict must match exactly to preserve identical financial settlement.
            - Verdict must be in approved categories.
            """
            if not isinstance(leaders_res, gl.vm.Return):
                return False

            lead = leaders_res.calldata
            if not isinstance(lead, dict):
                return False

            for k in ["verdict", "rationale"]:
                if k not in lead:
                    return False

            lead_verdict = str(lead.get("verdict", ""))
            if lead_verdict not in VALID_VERDICTS:
                return False

            val = leader_fn()
            val_verdict = str(val.get("verdict", ""))

            # Strict verdict consensus: prevents any payout variance between leader and validator
            if lead_verdict != val_verdict:
                return False

            return True

        ruling = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)

        verdict_str = str(ruling.get("verdict", "DISMISSED"))
        if verdict_str not in VALID_VERDICTS:
            verdict_str = "DISMISSED"

        # Deterministically bind exact damages percentage from agreed verdict
        if verdict_str == "PLAINTIFF_WINS":
            damages_pct = u32(100)
        elif verdict_str == "DEFENDANT_WINS":
            damages_pct = u32(0)
        elif verdict_str == "SPLIT_EQUAL":
            damages_pct = u32(50)
        else:  # "DISMISSED"
            damages_pct = u32(0)

        rationale_str = str(ruling.get("rationale", ""))

        d.status = "SETTLED"
        d.verdict = verdict_str
        d.damages_pct_to_plaintiff = damages_pct
        d.ruling_rationale = rationale_str
        d.is_finalized = True

        # Deterministic Financial Settlement Gate (Exact Payout Preservation)
        @gl.evm.contract_interface
        class _Recipient:
            class View:
                pass
            class Write:
                pass

        if verdict_str == "PLAINTIFF_WINS":
            # Exact 100% escrow to plaintiff
            _Recipient(Address(plaintiff_str)).emit_transfer(value=escrow_val)
        elif verdict_str == "DEFENDANT_WINS":
            # Exact 100% escrow to defendant
            _Recipient(Address(defendant_str)).emit_transfer(value=escrow_val)
        elif verdict_str == "SPLIT_EQUAL":
            # Exact 50/50 pro-rata split
            p_share = escrow_val // u256(2)
            d_share = escrow_val - p_share
            if p_share > u256(0):
                _Recipient(Address(plaintiff_str)).emit_transfer(value=p_share)
            if d_share > u256(0):
                _Recipient(Address(defendant_str)).emit_transfer(value=d_share)
        else:
            # Dismissed: refund escrow to plaintiff (depositor)
            _Recipient(Address(plaintiff_str)).emit_transfer(value=escrow_val)

        self.disputes[dispute_id] = d

    @gl.public.view
    def get_dispute(self, dispute_id: u256) -> dict:
        """View dispute details and consensus arbitration ruling."""
        d = self.disputes.get(dispute_id, None)
        if d is None:
            raise gl.vm.UserError("Dispute not found.")
        return {
            "dispute_id": int(d.dispute_id),
            "plaintiff": str(d.plaintiff),
            "defendant": str(d.defendant),
            "dispute_spec": d.dispute_spec,
            "evidence_plaintiff_url": d.evidence_plaintiff_url,
            "evidence_defendant_url": d.evidence_defendant_url,
            "escrow_amount": str(d.escrow_amount),
            "arbitration_fee": str(d.arbitration_fee),
            "status": d.status,
            "verdict": d.verdict,
            "damages_pct_to_plaintiff": int(d.damages_pct_to_plaintiff),
            "ruling_rationale": d.ruling_rationale,
            "is_finalized": d.is_finalized,
        }
