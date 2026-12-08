---
name: zk-soulbound-residency-voter
description: Check citizen residency eligibility and register unique voter nullifiers for municipal proposals using the Baladiya blockchain client.
---

# ZKSoulboundResidencyVoterSkill

## Purpose

Support citizen residency eligibility checks
and duplicate vote prevention in Baladiya-Trust.

## Implementation

- Module: agent.skills.tunisovereign_skills
- Class: ZKSoulboundResidencyVoterSkill
- Client: contracts.web3_zk_client.BaladiyaWeb3ZKClient

## Input Parameters

- citizen_id: Unique citizen identifier.
- municipality: Citizen municipality.
- proposal_id: Municipal proposal identifier.
- residency_verified: Explicit residency verification status.

## Output Parameters

- eligible: Citizen eligibility result.
- municipality: Municipality identifier.
- proposal_id: Proposal identifier.
- voter_nullifier: Deterministic SHA-256 nullifier.
- tx_hash: Transaction or simulated transaction hash.
- mode: Execution mode.
- block_number: Blockchain block number when available.

## Execution Rules

1. Never assume that citizen residency is verified.
2. Obtain residency status from a trusted source.
3. Reject citizens whose residency is not verified.
4. Prevent duplicate votes for the same proposal.
5. Distinguish simulated results from on-chain results.
6. Do not expose personal citizen identifiers.
7. Never register a vote during simple proposal analysis.
8. Require an explicit voting operation before
   modifying the voter registry.
9. Do not claim real blockchain verification
   when running in local simulation mode.

## Execution Modes

- ON_CHAIN_ANVIL
- LOCAL_ZK_PROVER_VERIFIED

The local mode represents a simulation.

## Current Limitations

The current implementation uses SHA-256 commitments
and deterministic voter nullifiers.

It does not implement a complete cryptographic
zero-knowledge proof verification protocol.

Local registries are stored in memory.

Persistent duplicate vote prevention requires
a shared persistent registry or an existing
deployed smart contract.

## Integration

Activate this skill only when processing
an explicit citizen voting operation.

Do not use this skill as an automatic
funding approval or settlement mechanism.

<!-- Baladiya-Trust - Technical responsibilities: Melek Ferjani, Jebari Mootassem -->
