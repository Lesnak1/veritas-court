import { createClient, createAccount, type Address } from 'genlayer-js';
import { testnetBradbury } from 'genlayer-js/chains';

export const VERITAS_COURT_ADDRESS: Address = '0x34f56c3e861f33D4ECa8eaff3df97FeA092a0761';

export function getGenLayerClient(privateKey?: `0x${string}`) {
  return createClient({
    chain: testnetBradbury,
    account: privateKey ? createAccount(privateKey) : createAccount(),
  });
}

/**
 * Files a dispute, locks escrow amount, and pays 1 GEN arbitration fee.
 */
export async function fileDispute(
  client: ReturnType<typeof getGenLayerClient>,
  defendant: Address,
  disputeSpec: string,
  plaintiffEvidenceUrl: string,
  disputedAmountGen: number
) {
  // Disputed amount + 1 GEN fee
  const totalWei = (BigInt(disputedAmountGen) + BigInt(1)) * BigInt(10 ** 18);

  const txHash = await client.writeContract({
    address: VERITAS_COURT_ADDRESS,
    functionName: 'file_dispute',
    args: [defendant, disputeSpec, plaintiffEvidenceUrl],
    value: totalWei,
  });

  return txHash;
}

/**
 * Triggers multi-validator AI jury consensus on evidence and settles escrow funds.
 */
export async function adjudicateDispute(
  client: ReturnType<typeof getGenLayerClient>,
  disputeId: bigint
) {
  return await client.writeContract({
    address: VERITAS_COURT_ADDRESS,
    functionName: 'adjudicate_dispute',
    args: [disputeId],
  });
}

/**
 * Reads dispute status and ruling rationale.
 */
export async function getDispute(
  client: ReturnType<typeof getGenLayerClient>,
  disputeId: bigint
) {
  return await client.readContract({
    address: VERITAS_COURT_ADDRESS,
    functionName: 'get_dispute',
    args: [disputeId],
  });
}
