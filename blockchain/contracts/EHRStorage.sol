// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract EHRStorage {
    address public owner;

    struct EHRRecord {
        string patientId;
        string fileUrl;
        string sha256Hash;
        address hospital;
        uint256 timestamp;
    }

    mapping(string => EHRRecord[]) private patientRecords;
    mapping(string => mapping(address => bool)) private accessPermissions;

    event RecordAdded(string indexed patientId, string fileUrl, string sha256Hash, address indexed hospital);
    event AccessGranted(string indexed patientId, address indexed doctor);
    event AccessRevoked(string indexed patientId, address indexed doctor);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can execute this");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function grantAccess(string memory _patientId, address _doctor) public {
        accessPermissions[_patientId][_doctor] = true;
        emit AccessGranted(_patientId, _doctor);
    }

    function revokeAccess(string memory _patientId, address _doctor) public {
        accessPermissions[_patientId][_doctor] = false;
        emit AccessRevoked(_patientId, _doctor);
    }

    function addRecord(
        string memory _patientId,
        string memory _fileUrl,
        string memory _sha256Hash
    ) public {
        accessPermissions[_patientId][msg.sender] = true;

        patientRecords[_patientId].push(EHRRecord({
            patientId: _patientId,
            fileUrl: _fileUrl,
            sha256Hash: _sha256Hash,
            hospital: msg.sender,
            timestamp: block.timestamp
        }));

        emit RecordAdded(_patientId, _fileUrl, _sha256Hash, msg.sender);
    }

    function getRecords(string memory _patientId) public view returns (EHRRecord[] memory) {
        require(
            msg.sender == owner || accessPermissions[_patientId][msg.sender],
            "Access Denied: You do not have permission to view this EHR record"
        );
        return patientRecords[_patientId];
    }
}
