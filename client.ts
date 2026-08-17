import { createClient, createAccount, generatePrivateKey, type Address } from 'genlayer-js';
import { testnetBradbury, studionet, localnet } from 'genlayer-js/chains';

/**
 * VeritasCourt GenLayer Client Integration
 * Provides complete TypeScript bindings for all dispute resolution contract methods:
 * - file_dispute (Payable, locks escrow + 1 GEN fee)
 * - submit_defense_evidence (Defendant counter-evidence)
 * - adjudicate_dispute (Triggers multi-validator neural consensus with exact payout preservation)
 * - get_dispute (Read-only view of dispute status and exact settlement verdict)
 */

export const DEFAULT_VERITAS_COURT_ADDRESS: Address = '0x34f56c3e861f33D4ECa8eaff3df97FeA092a0761';

export interface DisputeState {
  dispute_id: number;
  plaintiff: string;
  defendant: string;
  dispute_spec: string;
  evidence_plaintiff_url: string;
  evidence_defendant_url: string;
  escrow_amount: string;
  arbitration_fee: string;
  status: 'OPEN' | 'ADJUDICATED' | 'SETTLED';
  verdict: 'PLAINTIFF_WINS' | 'DEFENDANT_WINS' | 'SPLIT_EQUAL' | 'DISMISSED';
  damages_pct_to_plaintiff: number;
  ruling_rationale: string;
  is_finalized: boolean;
}

export type SupportedChain = 'testnetBradbury' | 'studionet' | 'localnet';

export function getChainConfig(chainType: SupportedChain = 'testnetBradbury') {
  switch (chainType) {
    case 'studionet':
      return studionet;
    case 'localnet':
      return localnet;
    case 'testnetBradbury':
    default:
      return testnetBradbury;
  }
}

export function getGenLayerClient(
  privateKey?: `0x${string}`,
  chainType: SupportedChain = 'testnetBradbury'
) {
  const account = privateKey ? createAccount(privateKey) : createAccount(generatePrivateKey());
  const chain = getChainConfig(chainType);

  return createClient({
    chain,
    account,
  });
}

/**
 * Files a dispute, locks disputed escrow amount, and pays 1 GEN arbitration fee.
 */
export async function fileDispute(
  client: ReturnType<typeof getGenLayerClient>,
  contractAddress: Address,
  defendantAddress: Address,
  disputeSpec: string,
  plaintiffEvidenceUrl: string,
  disputedAmountGen: string | number
): Promise<`0x${string}`> {
  const escrowWei = BigInt(Math.floor(Number(disputedAmountGen) * 1e18));
  const feeWei = BigInt(1 * 10 ** 18);
  const totalDeposit = escrowWei + feeWei;

  const txHash = await client.writeContract({
    address: contractAddress,
    functionName: 'file_dispute',
    args: [defendantAddress, disputeSpec, plaintiffEvidenceUrl],
    value: totalDeposit,
  });

  return txHash as `0x${string}`;
}

/**
 * Defendant attaches counter-evidence to the dispute record.
 */
export async function submitDefenseEvidence(
  client: ReturnType<typeof getGenLayerClient>,
  contractAddress: Address,
  disputeId: bigint | number,
  defenseEvidenceUrl: string
): Promise<`0x${string}`> {
  const txHash = await client.writeContract({
    address: contractAddress,
    functionName: 'submit_defense_evidence',
    args: [BigInt(disputeId), defenseEvidenceUrl],
  });

  return txHash as `0x${string}`;
}

/**
 * Triggers multi-validator AI jury consensus on evidence and settles escrow funds with exact payout preservation.
 */
export async function adjudicateDispute(
  client: ReturnType<typeof getGenLayerClient>,
  contractAddress: Address,
  disputeId: bigint | number
): Promise<`0x${string}`> {
  const txHash = await client.writeContract({
    address: contractAddress,
    functionName: 'adjudicate_dispute',
    args: [BigInt(disputeId)],
  });

  return txHash as `0x${string}`;
}

/**
 * Reads dispute status, exact verdict, and ruling rationale.
 */
export async function getDispute(
  client: ReturnType<typeof getGenLayerClient>,
  contractAddress: Address,
  disputeId: bigint | number
): Promise<DisputeState> {
  const data = await client.readContract({
    address: contractAddress,
    functionName: 'get_dispute',
    args: [BigInt(disputeId)],
  });

  return data as unknown as DisputeState;
}

/**
 * Waits for transaction finality and consensus receipt on GenLayer.
 */
export async function waitForTransactionReceipt(
  client: ReturnType<typeof getGenLayerClient>,
  hash: `0x${string}`
) {
  return await client.waitForTransactionReceipt({ hash });
}
