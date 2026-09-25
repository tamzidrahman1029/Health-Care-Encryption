const fs = require('fs');
const path = require('path');
const solc = require('solc');
const { ethers } = require('ethers');

async function main() {
  // 1. Locate Solidity File (Checks multiple common locations)
  let contractPath = path.join(__dirname, 'EHRStorage.sol');
  if (!fs.existsSync(contractPath)) {
    contractPath = path.join(__dirname, 'blockchain/contracts/EHRStorage.sol');
  }
  if (!fs.existsSync(contractPath)) {
    contractPath = path.join(__dirname, 'contracts/EHRStorage.sol');
  }

  if (!fs.existsSync(contractPath)) {
    console.error(`[-] File EHRStorage.sol not found! Please place EHRStorage.sol in D:\\Encryption or D:\\Encryption\\contracts.`);
    return;
  }

  console.log(`[+] Found contract at: ${contractPath}`);
  const source = fs.readFileSync(contractPath, 'utf8');

  // 2. Prepare solc input
  const input = {
    language: 'Solidity',
    sources: {
      'EHRStorage.sol': { content: source }
    },
    settings: {
      outputSelection: {
        '*': { '*': ['abi', 'evm.bytecode'] }
      }
    }
  };

  console.log("[+] Compiling EHRStorage.sol with solc...");
  const output = JSON.parse(solc.compile(JSON.stringify(input)));

  if (output.errors) {
    const errors = output.errors.filter(e => e.severity === 'error');
    if (errors.length > 0) {
      console.error("[-] Compilation errors:", errors);
      return;
    }
  }

  const contractFile = output.contracts['EHRStorage.sol']['EHRStorage'];
  const abi = contractFile.abi;
  const bytecode = contractFile.evm.bytecode.object;

  // Save ABI for future Python Web3 script usage
  fs.writeFileSync(path.join(__dirname, 'EHRStorage_ABI.json'), JSON.stringify(abi, null, 2));
  console.log("[+] ABI saved to EHRStorage_ABI.json");

  // 3. Connect to Local Hardhat Node
  const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
  const privateKey = '0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80';
  const wallet = new ethers.Wallet(privateKey, provider);

  // 4. Deploy Contract
  console.log("[+] Deploying to Local Node...");
  const factory = new ethers.ContractFactory(abi, bytecode, wallet);
  const contract = await factory.deploy();
  await contract.waitForDeployment();

  const targetAddress = await contract.getAddress();
  console.log(`\n==============================================`);
  console.log(`[+] SUCCESS! Contract Deployed To: ${targetAddress}`);
  console.log(`==============================================\n`);
}

main().catch((error) => {
  console.error("[-] Process failed:", error);
});