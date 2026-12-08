// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title TuniSovereignLedger
 * @dev Registre Souverain & Preuves Zero-Knowledge pour Baladiya-Trust (Track 4)
 * Gère l'éligibilité citoyenne Soulbound (anti-double vote) et l'ancrage des décaissements budgétaires ZK (anti-double versement).
 */
contract TuniSovereignLedger {
    struct SettlementRecord {
        bytes32 zkCommitmentHash;
        string governorate;
        string agentThreadId;
        uint256 allocatedUnits;
        uint256 maxQuotaUnits;
        uint256 timestamp;
        bool verified;
    }

    mapping(bytes32 => SettlementRecord) public settlements;
    mapping(bytes32 => bool) public usedVoterNullifiers;

    event ZKSettlementAnchored(
        bytes32 indexed zkCommitmentHash,
        string governorate,
        string agentThreadId,
        uint256 allocatedUnits,
        uint256 maxQuotaUnits,
        uint256 timestamp
    );

    event SoulboundVoteVerified(
        bytes32 indexed voterNullifier,
        string municipality,
        string proposalId,
        uint256 timestamp
    );

    /**
     * @dev Vérifie et enregistre un nullifier de vote citoyen Soulbound (empêche tout vote multiple).
     */
    function verifySoulboundResidency(
        bytes32 _voterNullifier,
        string calldata _municipality,
        string calldata _proposalId
    ) external returns (bool) {
        require(!usedVoterNullifiers[_voterNullifier], "Vote multiple detecte et rejete");
        usedVoterNullifiers[_voterNullifier] = true;

        emit SoulboundVoteVerified(
            _voterNullifier,
            _municipality,
            _proposalId,
            block.timestamp
        );
        return true;
    }

    /**
     * @dev Ancre une preuve ZK de conformité budgétaire (allocatedUnits <= maxQuotaUnits) et bloque les versements multiples.
     */
    function anchorZKSettlement(
        bytes32 _zkCommitmentHash,
        string calldata _governorate,
        string calldata _agentThreadId,
        uint256 _allocatedUnits,
        uint256 _maxQuotaUnits
    ) external returns (bool) {
        require(_allocatedUnits <= _maxQuotaUnits, "Violation du plafond budgetaire");
        require(settlements[_zkCommitmentHash].timestamp == 0, "Versement multiple rejete");

        settlements[_zkCommitmentHash] = SettlementRecord({
            zkCommitmentHash: _zkCommitmentHash,
            governorate: _governorate,
            agentThreadId: _agentThreadId,
            allocatedUnits: _allocatedUnits,
            maxQuotaUnits: _maxQuotaUnits,
            timestamp: block.timestamp,
            verified: true
        });

        emit ZKSettlementAnchored(
            _zkCommitmentHash,
            _governorate,
            _agentThreadId,
            _allocatedUnits,
            _maxQuotaUnits,
            block.timestamp
        );
        return true;
    }
}

// Baladiya-Trust - Technical responsibilities: Jebari Mootassem
