import os
import time
from pathlib import Path

from web3 import Web3
from solcx import compile_source


def main():

    rpc_url = os.getenv(
        "WEB3_RPC_URL",
        "http://anvil-blockchain:8545"
    )

    if rpc_url != "http://anvil-blockchain:8545":
        raise ValueError("Docker Anvil test network required")

    w3 = Web3(Web3.HTTPProvider(
        rpc_url,
        request_kwargs={"timeout": 5}
    ))

    for attempt in range(30):

        if w3.is_connected():
            break

        time.sleep(2)

    else:
        raise ConnectionError("Anvil unavailable")

    if w3.eth.chain_id != 31337:
        raise ValueError("Invalid blockchain chain ID")

    source = (
        Path(__file__).resolve().parent
        / "TuniSovereignLedger.sol"
    ).read_text(encoding="utf-8")

    compiled = compile_source(
        source,
        output_values=["abi", "bin", "bin-runtime"],
        solc_version="0.8.20"
    )

    interface = compiled[
        "<stdin>:TuniSovereignLedger"
    ]

    address_file = Path(os.getenv(
        "BALADIYA_CONTRACT_ADDRESS_FILE",
        "/blockchain-state/contract_address.txt"
    ))

    address_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    expected_code = bytes.fromhex(
        interface["bin-runtime"]
    )

    if address_file.exists():

        address = w3.to_checksum_address(
            address_file.read_text(
                encoding="utf-8"
            ).strip()
        )

        if bytes(w3.eth.get_code(address)) != expected_code:
            raise RuntimeError(
                "Saved contract does not match blockchain state"
            )

        print("Existing contract preserved")
        print("Contract address:", address)

        return

    contract = w3.eth.contract(
        abi=interface["abi"],
        bytecode=interface["bin"]
    )

    tx_hash = contract.constructor().transact({
        "from": w3.eth.accounts[0]
    })

    receipt = w3.eth.wait_for_transaction_receipt(
        tx_hash,
        timeout=60
    )

    if receipt.status != 1:
        raise RuntimeError("Contract deployment failed")

    address = receipt.contractAddress

    if bytes(w3.eth.get_code(address)) != expected_code:
        raise RuntimeError("Deployed bytecode mismatch")

    temporary = address_file.with_suffix(".tmp")
    temporary.write_text(address, encoding="utf-8")
    temporary.replace(address_file)

    print("SUCCESS: Smart contract deployed")
    print("Chain ID:", w3.eth.chain_id)
    print("Contract address:", address)
    print("Deployment transaction:", tx_hash.hex())
    print("Block number:", receipt.blockNumber)


if __name__ == "__main__":
    main()

# Baladiya-Trust - Technical responsibilities: Jebari Mootassem, Mohamed Khalil Jbali
