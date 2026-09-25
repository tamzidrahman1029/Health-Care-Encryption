const fs = require('fs');
const path = require('path');
const { ethers } = require('ethers');

async function main() {
  const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
  
  // Hardhat Account #0
  const privateKey = '0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80';
  const wallet = new ethers.Wallet(privateKey, provider);

  // Path pointing to artifacts folder
  const artifactPath = path.join(__dirname, '../artifacts/contracts/EHRStorage.sol/EHRStorage.json');
  
  if (!fs.existsSync(artifactPath)) {
    console.error("[-] Artifact not found! Make sure you ran 'npx hardhat compile'.");
    return;
  }
  
  const artifact = JSON.parse(fs.readFileSync(artifactPath, 'utf8'));
  const factory = new ethers.ContractFactory(artifact.abi, artifact.bytecode, wallet);

  console.log("[+] Deploying EHRStorage contract...");
  const contract = await factory.deploy();
  await contract.waitForDeployment();

  const targetAddress = await contract.getAddress();
  console.log(`\n==============================================`);
  console.log(`[+] SUCCESS! Contract Deployed To: ${targetAddress}`);
  console.log(`==============================================\n`);
}

main().catch((error) => {
  console.error("[-] Deployment failed:", error);
});