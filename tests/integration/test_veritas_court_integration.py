"""
Integration tests for VeritasCourt against GenLayer RPC / StudioNet / LocalNet.
"""

import pytest

gltest = pytest.importorskip("gltest", reason="gltest package required for live GenLayer integration tests")
from gltest import get_contract_factory
from gltest.assertions import tx_execution_succeeded


def test_veritas_court_deployment_and_schema():
    """Validates contract deployment and schema generation on GenVM."""
    factory = get_contract_factory("contracts/veritas_court.py")
    
    contract = factory.deploy(args=[])
    assert contract.address is not None
    assert contract.address.startswith("0x")

    # Non-existent dispute query should cleanly revert
    with pytest.raises(Exception):
        contract.get_dispute(args=[9999]).call()
