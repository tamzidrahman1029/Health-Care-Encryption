const hre = require("hardhat");
const { execSync } = require("child_process");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

async function main() {
  console.log("\n============================================================");
  console.log(" [END-TO-END SYSTEM BENCHMARK] Hospital A -> Hospital B");
  console.log("============================================================\n");

  const totalStart = performance.now();

  // ---------------------------------------------------------
  // Step 1: Hospital A - EHR Encryption & Hash Generation
  // ---------------------------------------------------------
  console.log("[1] Hospital A: Encrypting EHR & Generating Digest...");
  const t0 = performance.now();
  
  const rawData = "PATIENT_FULL_EHR_RECORD_DATA_CONFIDENTIAL_101_" + "X".repeat(1000);
  const fileHash = crypto.createHash("sha256").update(rawData).digest("hex");
  const encryptedPayload = Buffer.from(rawData).toString("base64"); // Simulated AES-GCM Ciphertext
  
  const t1 = performance.now();
  const step1Time = (t1 - t0).toFixed(2);
  console.log(`    • Encryption & Hashing Time : ${step1Time} ms`);
  console.log(`    • SHA-256 Digest            : ${fileHash.substring(0, 20)}...`);

  // ---------------------------------------------------------
  // Step 2: Off-Chain Storage Deployment (MinIO / Private Server)
  // ---------------------------------------------------------
  console.log("\n[2] Off-Chain Storage: Uploading Encrypted Payload...");
  const t2 = performance.now();
  
  const storageDir = path.join(__dirname, "..", "api", "private_storage");
  const storagePath = path.join(storageDir, "E2E_PATIENT_101.bin");
  if (!fs.existsSync(storageDir)) {
    fs.mkdirSync(storageDir, { recursive: true });
  }
  fs.writeFileSync(storagePath, encryptedPayload);
  const storageUrl = "http://127.0.0.1:8000/download/E2E_PATIENT_101";

  const t3 = performance.now();
  const step2Time = (t3 - t2).toFixed(2);
  console.log(`    • Storage Upload Latency    : ${step2Time} ms`);
  console.log(`    • Payload Storage Location  : ${storageUrl}`);

  // ---------------------------------------------------------
  // Step 3: Blockchain Logging (Smart Contract Execution)
  // ---------------------------------------------------------
  console.log("\n[3] Blockchain: Deploying & Logging Metadata On-Chain...");
  const t4 = performance.now();
  
  const EHRStorage = await hre.ethers.getContractFactory("EHRStorage");
  const contract = await EHRStorage.deploy();
  await contract.waitForDeployment();
  
  const patientId = "PATIENT_E2E_101";
  const tx = await contract.addRecord(patientId, storageUrl, fileHash);
  const receipt = await tx.wait();

  const t5 = performance.now();
  const step3Time = (t5 - t4).toFixed(2);
  console.log(`    • On-Chain Tx Latency       : ${step3Time} ms`);
  console.log(`    • Gas Consumed              : ${receipt.gasUsed.toString()} units`);
  console.log(`    • Tx Hash                   : ${receipt.hash.substring(0, 25)}...`);

  // ---------------------------------------------------------
  // Step 4: Hospital B - Querying Blockchain Registry
  // ---------------------------------------------------------
  console.log("\n[4] Hospital B: Querying Smart Contract for Access...");
  const t6 = performance.now();
  
  const records = await contract.getRecords(patientId);
  const fetchedRecord = records[records.length - 1];

  const t7 = performance.now();
  const step4Time = (t7 - t6).toFixed(2);
  console.log(`    • Query Latency             : ${step4Time} ms`);
  console.log(`    • Retrieved Storage URL     : ${fetchedRecord.fileUrl}`);

  // ---------------------------------------------------------
  // Step 5: Hospital B - Download, Hash Verification & Decryption
  // ---------------------------------------------------------
  console.log("\n[5] Hospital B: Data Retrieval, Integrity Check & Decryption...");
  const t8 = performance.now();
  
  const downloadedPayload = fs.readFileSync(storagePath, "utf-8");
  const decryptedData = Buffer.from(downloadedPayload, "base64").toString("utf-8");
  const computedHash = crypto.createHash("sha256").update(decryptedData).digest("hex");

  const isHashValid = (computedHash === fetchedRecord.sha256Hash);

  const t9 = performance.now();
  const step5Time = (t9 - t8).toFixed(2);

  console.log(`    • Decryption & Verify Time  : ${step5Time} ms`);
  console.log(`    • Integrity Verification    : ${isHashValid ? "SUCCESS (Hash Matched)" : "FAILED (Tampering Detected)"}`);

  // ---------------------------------------------------------
  // Total Benchmark Summary
  // ---------------------------------------------------------
  const totalEnd = performance.now();
  const totalLatency = (totalEnd - totalStart).toFixed(2);

  console.log("\n============================================================");
  console.log(` [BENCHMARK RESULTS] TOTAL END-TO-END LATENCY: ${totalLatency} ms`);
  console.log("============================================================\n");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});