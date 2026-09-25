const hre = require("hardhat");

async function main() {
  console.log("\n============================================================");
  console.log(" [TEST MODULE] Hardhat Blockchain Live Benchmark");
  console.log("============================================================\n");

  // Signers
  const [owner, authorizedDoctor] = await hre.ethers.getSigners();

  // Deploy Contract
  const EHRStorage = await hre.ethers.getContractFactory("EHRStorage");
  const contract = await EHRStorage.deploy();
  await contract.waitForDeployment();
  const contractAddress = await contract.getAddress();
  console.log(`[+] Smart Contract Deployed at: ${contractAddress}`);

  // Test Data matching Solidity Signature: (_patientId, _fileUrl, _sha256Hash)
  const patientId = "PATIENT_BENCHMARK_101";
  const fileUrl = "http://127.0.0.1:8000/download/PATIENT_BENCHMARK_101";
  const sha256Hash = "07c7e5a582ef6747ce88a86299ae03d737754693e3ed8f27cb7614a50a3caf54";

  // Test 1: addRecord Transaction (Write Performance & Gas Used)
  const t0 = performance.now();
  const tx = await contract.addRecord(patientId, fileUrl, sha256Hash);
  const receipt = await tx.wait();
  const t1 = performance.now();

  const writeTimeMs = (t1 - t0).toFixed(2);
  const gasUsed = receipt.gasUsed.toString();

  console.log(`[1] Transaction Test (addRecord):`);
  console.log(`    • Time Taken : ${writeTimeMs} ms`);
  console.log(`    • Gas Used   : ${gasUsed} units`);
  console.log(`    • Tx Hash    : ${receipt.hash}`);

  // Test 2: getRecords Query (Read Performance & Access Grant Check)
  const t2 = performance.now();
  const records = await contract.getRecords(patientId);
  const t3 = performance.now();

  const readTimeMs = (t3 - t2).toFixed(2);
  const latestRecord = records[records.length - 1];

  console.log(`\n[2] Query Test (getRecords by Patient ID):`);
  console.log(`    • Fetch Time : ${readTimeMs} ms`);
  console.log(`    • Patient ID : ${latestRecord.patientId}`);
  console.log(`    • File URL   : ${latestRecord.fileUrl}`);
  console.log(`    • SHA256 Hash: ${latestRecord.sha256Hash}`);
  console.log(`    • Uploader   : ${latestRecord.hospital}`);

  console.log("\n============================================================\n");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});