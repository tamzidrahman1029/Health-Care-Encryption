/**
 * Blockchain transaction latency and gas-cost benchmark.
 *
 * Measures, against a local Hardhat node (chainId 31337):
 *   - contract deployment (latency + gas)
 *   - addRecord (write latency + gasUsed + effective gas cost)
 *   - grantAccess (write latency + gasUsed + effective gas cost)
 *   - revokeAccess (write latency + gasUsed + effective gas cost)
 *   - getRecords (eth_call read latency)
 *
 * Reports Average (mean), Median, Standard Deviation, Min, Max, P95 for latency
 * and gas usage. Outputs CSV/JSON files in blockchain/results/.
 *
 * Usage:
 *   npx hardhat node                       (terminal 1)
 *   node benchmark_blockchain.js           (terminal 2, from blockchain/)
 */

const fs = require("fs");
const path = require("path");
const { ethers } = require("ethers");

const RPC_URL = process.env.RPC_URL || "http://127.0.0.1:8545";
const RESULTS_DIR = path.join(__dirname, "results");
fs.mkdirSync(RESULTS_DIR, { recursive: true });
const N_TRIALS = Number(process.env.BENCH_TRIALS || 100);
const N_DEPLOY_TRIALS = Number(process.env.DEPLOY_TRIALS || 10);
const WARMUP = Number(process.env.BENCH_WARMUP || 5);

// Hardhat account #0 (public test key, funded by the local node).
const PRIVATE_KEY =
  "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80";
const DOCTOR_ADDRESS = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"; // account #1

function summarize(values) {
  const n = values.length;
  const sorted = [...values].sort((a, b) => a - b);
  const mean = values.reduce((a, b) => a + b, 0) / n;
  const variance =
    n > 1 ? values.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1) : 0;
  const std = Math.sqrt(variance);
  const median =
    n % 2 === 1 ? sorted[(n - 1) / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
  const p95 = sorted[Math.max(0, Math.ceil(0.95 * n) - 1)];
  return {
    n,
    mean,
    median,
    std,
    min: sorted[0],
    max: sorted[n - 1],
    p95,
    ci95_half: n > 1 ? (1.96 * std) / Math.sqrt(n) : 0,
  };
}

async function timeTx(sendFn) {
  const t0 = performance.now();
  const tx = await sendFn();
  const receipt = await tx.wait();
  const t1 = performance.now();
  const gasUsed = Number(receipt.gasUsed);
  const effectiveGasPrice = receipt.gasPrice ? Number(receipt.gasPrice) : 0;
  return {
    latency_ms: t1 - t0,
    gas_used: gasUsed,
    gas_price_wei: effectiveGasPrice,
    gas_cost_eth: (gasUsed * effectiveGasPrice) / 1e18,
    gas_cost_gwei: (gasUsed * effectiveGasPrice) / 1e9,
    block_number: receipt.blockNumber,
    tx_hash: receipt.hash,
  };
}

async function main() {
  const artifactPath = path.join(
    __dirname,
    "artifacts",
    "contracts",
    "EHRStorage.sol",
    "EHRStorage.json"
  );
  const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
  const provider = new ethers.JsonRpcProvider(RPC_URL);
  await provider.getBlockNumber();
  // NonceManager caches the next nonce locally, avoiding "nonce too low" races
  // between rapid automined transactions.
  const wallet = new ethers.NonceManager(new ethers.Wallet(PRIVATE_KEY, provider));
  const network = await provider.getNetwork();
  const chainGasPrice = await provider.getFeeData();

  const factory = new ethers.ContractFactory(
    artifact.abi,
    artifact.bytecode,
    wallet
  );

  console.log(`Connected to ${RPC_URL} (chainId ${network.chainId})`);
  console.log(
    `Gas price: ${
      chainGasPrice.gasPrice ? ethers.formatUnits(chainGasPrice.gasPrice, "gwei") : "n/a"
    } gwei`
  );
  console.log(
    `Trials: ${N_TRIALS} per operation, ${N_DEPLOY_TRIALS} deployments, ${WARMUP} warm-up\n`
  );

  // Warm-up deployment + addRecord
  for (let i = 0; i < WARMUP; i++) {
    const c = await factory.deploy();
    await c.waitForDeployment();
    const w = await c.addRecord(`WARMUP_${i}`, "http://localhost/warmup", "0x" + "00".repeat(32));
    await w.wait();
  }

  // Deployment benchmark
  const deploySamples = [];
  let lastContract = null;
  for (let i = 0; i < N_DEPLOY_TRIALS; i++) {
    const t0 = performance.now();
    const c = await factory.deploy();
    await c.waitForDeployment();
    const t1 = performance.now();
    const receipt = await provider.getTransactionReceipt(
      c.deploymentTransaction().hash
    );
    const gasUsed = Number(receipt.gasUsed);
    const effectiveGasPrice = Number(receipt.gasPrice || 0n);
    deploySamples.push({
      latency_ms: t1 - t0,
      gas_used: gasUsed,
      gas_price_wei: effectiveGasPrice,
      gas_cost_eth: (gasUsed * effectiveGasPrice) / 1e18,
      gas_cost_gwei: (gasUsed * effectiveGasPrice) / 1e9,
      block_number: receipt.blockNumber,
      tx_hash: receipt.hash,
    });
    lastContract = c;
  }
  console.log(
    `Deployed contract address: ${await lastContract.getAddress()} (used for tx benchmark)`
  );

  // Use a single fresh contract for all write/read trials
  const contract = await factory.deploy();
  await contract.waitForDeployment();
  const contractAddress = await contract.getAddress();
  console.log(`Benchmark contract: ${contractAddress}\n`);

  const addRecordSamples = [];
  const grantSamples = [];
  const revokeSamples = [];
  const readSamples = [];

  for (let i = 0; i < N_TRIALS; i++) {
    const patientId = `PATIENT_BC_${i}`;
    const url = `http://127.0.0.1:9000/files/${patientId}.bin`;
    const hash = ethers.keccak256(ethers.toUtf8Bytes(patientId));

    const add = await timeTx(() =>
      contract.addRecord(patientId, url, hash)
    );
    addRecordSamples.push(add);

    const grant = await timeTx(() =>
      contract.grantAccess(patientId, DOCTOR_ADDRESS)
    );
    grantSamples.push(grant);

    const readStart = performance.now();
    const records = await contract.getRecords(patientId);
    const readEnd = performance.now();
    if (records.length !== 1) throw new Error("Unexpected record count");
    readSamples.push(readEnd - readStart);

    const revoke = await timeTx(() =>
      contract.revokeAccess(patientId, DOCTOR_ADDRESS)
    );
    revokeSamples.push(revoke);
  }

  const summary = {
    metadata: {
      rpc_url: RPC_URL,
      chain_id: Number(network.chainId),
      benchmark_contract: contractAddress,
      n_trials: N_TRIALS,
      n_deploy_trials: N_DEPLOY_TRIALS,
      warmup: WARMUP,
      timestamp_utc: new Date().toISOString(),
    },
    latency_ms: {
      deploy: summarize(deploySamples.map((s) => s.latency_ms)),
      addRecord: summarize(addRecordSamples.map((s) => s.latency_ms)),
      grantAccess: summarize(grantSamples.map((s) => s.latency_ms)),
      revokeAccess: summarize(revokeSamples.map((s) => s.latency_ms)),
      getRecords_read: summarize(readSamples),
    },
    gas: {
      deploy: {
        gas_used: summarize(deploySamples.map((s) => s.gas_used)),
        gas_cost_eth: summarize(deploySamples.map((s) => s.gas_cost_eth)),
      },
      addRecord: {
        gas_used: summarize(addRecordSamples.map((s) => s.gas_used)),
        gas_cost_eth: summarize(addRecordSamples.map((s) => s.gas_cost_eth)),
      },
      grantAccess: {
        gas_used: summarize(grantSamples.map((s) => s.gas_used)),
        gas_cost_eth: summarize(grantSamples.map((s) => s.gas_cost_eth)),
      },
      revokeAccess: {
        gas_used: summarize(revokeSamples.map((s) => s.gas_used)),
        gas_cost_eth: summarize(revokeSamples.map((s) => s.gas_cost_eth)),
      },
      getRecords_read: { gas_used: 0 },
    },
    samples: {
      deploy: deploySamples,
      addRecord: addRecordSamples,
      grantAccess: grantSamples,
      revokeAccess: revokeSamples,
    },
  };

  const outJson = path.join(RESULTS_DIR, "blockchain_benchmark_results.json");
  fs.writeFileSync(outJson, JSON.stringify(summary, null, 2));

  // Long-format summary CSV
  const rows = [];
  for (const [op, stats] of Object.entries(summary.latency_ms)) {
    rows.push({
      operation: op,
      metric: "latency_ms",
      n: stats.n,
      mean: stats.mean,
      median: stats.median,
      std: stats.std,
      min: stats.min,
      max: stats.max,
      p95: stats.p95,
      ci95_half: stats.ci95_half,
    });
  }
  for (const [op, stats] of Object.entries(summary.gas)) {
    if (stats.gas_used && typeof stats.gas_used === "object") {
      rows.push({
        operation: op,
        metric: "gas_used",
        n: stats.gas_used.n,
        mean: stats.gas_used.mean,
        median: stats.gas_used.median,
        std: stats.gas_used.std,
        min: stats.gas_used.min,
        max: stats.gas_used.max,
        p95: stats.gas_used.p95,
        ci95_half: stats.gas_used.ci95_half,
      });
      rows.push({
        operation: op,
        metric: "gas_cost_eth",
        n: stats.gas_cost_eth.n,
        mean: stats.gas_cost_eth.mean,
        median: stats.gas_cost_eth.median,
        std: stats.gas_cost_eth.std,
        min: stats.gas_cost_eth.min,
        max: stats.gas_cost_eth.max,
        p95: stats.gas_cost_eth.p95,
        ci95_half: stats.gas_cost_eth.ci95_half,
      });
    }
  }
  const outCsv = path.join(RESULTS_DIR, "blockchain_benchmark_summary.csv");
  const header = [
    "operation",
    "metric",
    "n",
    "mean",
    "median",
    "std",
    "min",
    "max",
    "p95",
    "ci95_half",
  ];
  const csvLines = [header.join(",")];
  for (const r of rows) {
    csvLines.push(header.map((h) => r[h]).join(","));
  }
  fs.writeFileSync(outCsv, csvLines.join("\n"));

  console.log("================ LATENCY (ms) ================");
  for (const [op, s] of Object.entries(summary.latency_ms)) {
    console.log(
      `${op.padEnd(18)} mean=${s.mean.toFixed(3)} median=${s.median.toFixed(
        3
      )} std=${s.std.toFixed(3)} min=${s.min.toFixed(3)} max=${s.max.toFixed(3)}`
    );
  }
  console.log("\n================ GAS USED ================");
  for (const [op, s] of Object.entries(summary.gas)) {
    if (s.gas_used && typeof s.gas_used === "object") {
      console.log(
        `${op.padEnd(18)} mean=${s.gas_used.mean.toFixed(1)} median=${s.gas_used.median.toFixed(
          1
        )} std=${s.gas_used.std.toFixed(1)} cost_eth_mean=${s.gas_cost_eth.mean.toExponential(3)}`
      );
    } else {
      console.log(`${op.padEnd(18)} gas_used=${s.gas_used}`);
    }
  }
  console.log(`\nSaved: ${outJson}`);
  console.log(`Saved: ${outCsv}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
