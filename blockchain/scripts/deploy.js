import hre from "hardhat";

async function main() {
  const EHRStorage = await hre.ethers.getContractFactory("EHRStorage");
  const ehrStorage = await EHRStorage.deploy();

  await ehrStorage.waitForDeployment();

  console.log("EHRStorage deployed to:", await ehrStorage.getAddress());
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
