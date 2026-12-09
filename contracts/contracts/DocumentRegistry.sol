// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title DocumentRegistry
/// @notice Anchors document hashes and revocation events for the Document
/// Verification Service. Only the hash and status ever go on-chain — never
/// the document itself or any personal data, matching the proposal's
/// "only hashes, not documents or personal data" privacy requirement.
/// @dev In this demo deployment, every institution anchors through one
/// shared backend wallet (`msg.sender` below), so on-chain `issuer` identifies
/// the platform's anchoring service, not the individual institution — the
/// institution is still recorded off-chain in the application database and
/// linked to the document hash there. A production deployment could give
/// each institution its own wallet for a stronger on-chain issuer identity.
contract DocumentRegistry {
    enum Status {
        Unknown,
        Anchored,
        Revoked
    }

    struct Record {
        address issuer;
        uint256 anchoredAt;
        uint256 revokedAt;
        Status status;
    }

    mapping(bytes32 => Record) private records;

    event DocumentAnchored(bytes32 indexed documentHash, address indexed issuer, uint256 timestamp);
    event DocumentRevoked(bytes32 indexed documentHash, address indexed issuer, uint256 timestamp);

    function anchorDocument(bytes32 documentHash) external {
        require(records[documentHash].status == Status.Unknown, "Already anchored");

        records[documentHash] = Record({
            issuer: msg.sender,
            anchoredAt: block.timestamp,
            revokedAt: 0,
            status: Status.Anchored
        });

        emit DocumentAnchored(documentHash, msg.sender, block.timestamp);
    }

    function revokeDocument(bytes32 documentHash) external {
        Record storage rec = records[documentHash];
        require(rec.status == Status.Anchored, "Not anchored or already revoked");
        require(rec.issuer == msg.sender, "Only the original issuer can revoke");

        rec.status = Status.Revoked;
        rec.revokedAt = block.timestamp;

        emit DocumentRevoked(documentHash, msg.sender, block.timestamp);
    }

    function getRecord(bytes32 documentHash)
        external
        view
        returns (address issuer, uint256 anchoredAt, uint256 revokedAt, Status status)
    {
        Record memory rec = records[documentHash];
        return (rec.issuer, rec.anchoredAt, rec.revokedAt, rec.status);
    }
}
