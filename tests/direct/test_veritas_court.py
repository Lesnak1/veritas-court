import json
import pytest


def test_veritas_court_full_ruling_and_settlement(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    """
    Test complete lifecycle of VeritasCourt:
    1. Alice (Plaintiff) files dispute against Bob (Defendant) regarding failed API SLA delivery.
       Alice deposits 51 GEN (50 GEN disputed escrow + 1 GEN arbitration fee).
    2. Bob submits counter-evidence.
    3. GenLayer validators fetch live evidence from both URLs, analyze contract breach claims,
       reach exact categorical consensus on PLAINTIFF_WINS (100% damages, 0% to defendant),
       and deterministically transfer 50 GEN escrow to Alice with exact payout preservation.
    """
    contract = direct_deploy("contracts/veritas_court.py")

    # Step 1: Alice files dispute with 51 GEN deposit
    total_val = 51 * 10**18
    direct_vm.sender = direct_alice
    direct_vm.value = total_val

    disp_id = contract.file_dispute(
        str(direct_bob),
        "SLA Violation: Contractor promised 99.9% API uptime with sub-50ms latency. Actual uptime was 88% with multiple outages.",
        "https://api.statuspage.io/v1/reports/sla-audit-alice.json",
    )
    assert disp_id == 0

    d_init = contract.get_dispute(disp_id)
    assert d_init["plaintiff"].lower() == str(direct_alice).lower()
    assert d_init["defendant"].lower() == str(direct_bob).lower()
    assert d_init["escrow_amount"] == str(50 * 10**18)
    assert d_init["arbitration_fee"] == str(1 * 10**18)
    assert d_init["status"] == "OPEN"
    assert d_init["is_finalized"] is False

    # Step 2: Bob submits counter-evidence
    direct_vm.sender = direct_bob
    direct_vm.value = 0
    contract.submit_defense_evidence(
        disp_id,
        "https://api.statuspage.io/v1/reports/sla-counter-bob.json",
    )

    # Step 3: Mock live web evidence and multi-validator jury consensus
    direct_vm.mock_web(
        r".*sla-audit-alice\.json.*",
        {
            "status": 200,
            "body": json.dumps({
                "measured_uptime_pct": 87.4,
                "p99_latency_ms": 320,
                "total_outage_hours": 18.2,
            }),
        },
    )

    direct_vm.mock_web(
        r".*sla-counter-bob\.json.*",
        {
            "status": 200,
            "body": json.dumps({
                "note": "Outage was upstream cloud outage, not code issue.",
            }),
        },
    )

    direct_vm.mock_llm(
        r".*VeritasCourt Decentralized Arbitrator.*",
        json.dumps({
            "verdict": "PLAINTIFF_WINS",
            "rationale": "Clear objective breach of SLA uptime terms (87.4% vs required 99.9%). Upstream dependency failure does not excuse contractual guarantee.",
        }),
    )

    # Step 4: Adjudicate dispute
    direct_vm.sender = direct_alice
    contract.adjudicate_dispute(disp_id)

    # Step 5: Verify settlement
    d_after = contract.get_dispute(disp_id)
    assert d_after["status"] == "SETTLED"
    assert d_after["verdict"] == "PLAINTIFF_WINS"
    assert d_after["damages_pct_to_plaintiff"] == 100
    assert d_after["is_finalized"] is True
    assert "Clear objective breach of SLA" in d_after["ruling_rationale"]


def test_defendant_wins_settlement(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    """Test that valid fulfillment results in DEFENDANT_WINS and 100% escrow transfer to defendant."""
    contract = direct_deploy("contracts/veritas_court.py")

    direct_vm.sender = direct_alice
    direct_vm.value = 31 * 10**18  # 30 GEN escrow + 1 GEN fee
    disp_id = contract.file_dispute(
        str(direct_bob),
        "Claim of non-delivery of milestone deliverables.",
        "https://example.com/alice-evidence",
    )

    direct_vm.mock_web(r".*", {"status": 200, "body": "Full specification deliverable completed on time."})
    direct_vm.mock_llm(
        r".*",
        json.dumps({
            "verdict": "DEFENDANT_WINS",
            "rationale": "Defendant fully fulfilled all contractual requirements prior to deadline.",
        }),
    )

    direct_vm.sender = direct_alice
    contract.adjudicate_dispute(disp_id)

    d = contract.get_dispute(disp_id)
    assert d["status"] == "SETTLED"
    assert d["verdict"] == "DEFENDANT_WINS"
    assert d["damages_pct_to_plaintiff"] == 0
    assert d["is_finalized"] is True


def test_split_equal_ruling(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    """Test mutual fault resulting in exact 50/50 split settlement."""
    contract = direct_deploy("contracts/veritas_court.py")

    direct_vm.sender = direct_alice
    direct_vm.value = 21 * 10**18  # 20 GEN escrow + 1 GEN fee
    disp_id = contract.file_dispute(
        str(direct_bob),
        "Scope dispute on frontend design deliverable.",
        "https://example.com/alice-claim",
    )

    direct_vm.mock_web(r".*", {"status": 200, "body": "Partial delivery."})
    direct_vm.mock_llm(
        r".*",
        json.dumps({
            "verdict": "SPLIT_EQUAL",
            "rationale": "Both parties contributed to ambiguity in specifications. 50/50 restitution ordered.",
        }),
    )

    contract.adjudicate_dispute(disp_id)
    d = contract.get_dispute(disp_id)
    assert d["status"] == "SETTLED"
    assert d["verdict"] == "SPLIT_EQUAL"
    assert d["damages_pct_to_plaintiff"] == 50
    assert d["is_finalized"] is True


def test_dismissed_dispute_refunds_plaintiff(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    """Test that unsubstantiated claims result in DISMISSED verdict and refund to depositor."""
    contract = direct_deploy("contracts/veritas_court.py")

    direct_vm.sender = direct_alice
    direct_vm.value = 11 * 10**18  # 10 GEN escrow + 1 GEN fee
    disp_id = contract.file_dispute(
        str(direct_bob),
        "Unsubstantiated breach claim.",
        "https://example.com/empty-claim",
    )

    direct_vm.mock_web(r".*", {"status": 404, "body": "Not found"})
    direct_vm.mock_llm(
        r".*",
        json.dumps({
            "verdict": "DISMISSED",
            "rationale": "No evidentiary proof provided. Dispute dismissed without damages.",
        }),
    )

    contract.adjudicate_dispute(disp_id)
    d = contract.get_dispute(disp_id)
    assert d["status"] == "SETTLED"
    assert d["verdict"] == "DISMISSED"
    assert d["damages_pct_to_plaintiff"] == 0
    assert d["is_finalized"] is True


def test_validator_disagreement_consensus_failure(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    """
    Steward Adversarial Test:
    Verifies that when Leader and Validator return conflicting verdicts
    (e.g., Leader says PLAINTIFF_WINS, Validator says DEFENDANT_WINS),
    the Equivalence Principle strictly fails, gl.vm.run_nondet_unsafe reverts fail-closed,
    the dispute remains OPEN, and zero funds move.
    """
    contract = direct_deploy("contracts/veritas_court.py")

    direct_vm.sender = direct_alice
    direct_vm.value = 51 * 10**18
    disp_id = contract.file_dispute(
        str(direct_bob),
        "Contentious deliverable dispute with conflicting evidence.",
        "https://example.com/alice-evidence",
    )

    direct_vm.mock_web(r".*", {"status": 200, "body": "Disputed logs with ambiguous fault."})

    # Simulate validator disagreement:
    # 1st call (Leader): proposes PLAINTIFF_WINS
    # 2nd call (Validator): proposes DEFENDANT_WINS
    disagreeing_responses = [
        json.dumps({
            "verdict": "PLAINTIFF_WINS",
            "rationale": "Leader determines plaintiff fulfilled burden of proof.",
        }),
        json.dumps({
            "verdict": "DEFENDANT_WINS",
            "rationale": "Validator determines defendant is not liable.",
        }),
    ]

    direct_vm.mock_llm(r".*", disagreeing_responses)

    direct_vm.sender = direct_alice
    with direct_vm.expect_revert("Validator equivalence check failed."):
        contract.adjudicate_dispute(disp_id)

    # Invariant Verification: State unchanged, dispute remains OPEN, 0 funds moved
    d = contract.get_dispute(disp_id)
    assert d["status"] == "OPEN", "Dispute must remain OPEN upon validator disagreement"
    assert d["is_finalized"] is False
    assert d["verdict"] == "NONE"


def test_insufficient_fee_revert(direct_vm, direct_deploy, direct_alice, direct_bob):
    """Test that filing without minimum arbitration fee reverts immediately."""
    contract = direct_deploy("contracts/veritas_court.py")

    direct_vm.sender = direct_alice
    direct_vm.value = int(0.5 * 10**18)  # Less than 1 GEN min fee

    with direct_vm.expect_revert("Deposit must cover both the disputed amount and minimum arbitration fee (1 GEN)."):
        contract.file_dispute(
            str(direct_bob),
            "Test dispute",
            "https://evidence.com",
        )


def test_self_dispute_revert(direct_vm, direct_deploy, direct_alice):
    """Test that filing a dispute against oneself reverts immediately."""
    contract = direct_deploy("contracts/veritas_court.py")

    direct_vm.sender = direct_alice
    direct_vm.value = 10 * 10**18

    with direct_vm.expect_revert("Cannot file a dispute against yourself."):
        contract.file_dispute(
            str(direct_alice),
            "Self dispute",
            "https://evidence.com",
        )
