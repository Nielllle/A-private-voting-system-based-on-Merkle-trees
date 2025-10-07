"""
Скрипт для развертывания smart contracts
"""

from brownie import VotingContract, MerkleVerifier, accounts, network, config
from web3 import Web3
import json
import os
from typing import Dict, Any


def deploy_contracts():
    """Развертывание всех контрактов"""
    
    # Получение аккаунта для развертывания
    if network.show_active() == "development":
        deployer = accounts[0]
    else:
        deployer = accounts.add(config["wallets"]["from_key"])
    
    print(f"Развертывание с аккаунта: {deployer}")
    print(f"Баланс: {deployer.balance() / 10**18} ETH")
    
    # Развертывание MerkleVerifier
    print("\n=== Развертывание MerkleVerifier ===")
    merkle_verifier = MerkleVerifier.deploy({"from": deployer})
    print(f"MerkleVerifier развернут по адресу: {merkle_verifier.address}")
    
    # Развертывание VotingContract
    print("\n=== Развертывание VotingContract ===")
    voting_contract = VotingContract.deploy({"from": deployer})
    print(f"VotingContract развернут по адресу: {voting_contract.address}")
    
    # Сохранение адресов контрактов
    contract_addresses = {
        "merkle_verifier": merkle_verifier.address,
        "voting_contract": voting_contract.address,
        "network": network.show_active(),
        "deployer": str(deployer),
        "deployment_tx": voting_contract.tx.txid
    }
    
    # Сохранение в файл
    with open("deployed_contracts.json", "w") as f:
        json.dump(contract_addresses, f, indent=2)
    
    print(f"\nАдреса контрактов сохранены в deployed_contracts.json")
    
    return contract_addresses


def create_voting_session(
    voting_contract_address: str,
    merkle_root: str,
    start_time: int,
    end_time: int,
    reveal_time: int,
    description: str
):
    """Создание сессии голосования"""
    
    # Получение контракта
    voting_contract = VotingContract.at(voting_contract_address)
    
    # Получение аккаунта
    if network.show_active() == "development":
        deployer = accounts[0]
    else:
        deployer = accounts.add(config["wallets"]["from_key"])
    
    # Создание сессии
    tx = voting_contract.createVotingSession(
        merkle_root,
        start_time,
        end_time,
        reveal_time,
        description,
        {"from": deployer}
    )
    
    print(f"Сессия голосования создана. TX: {tx.txid}")
    
    return tx


def verify_contracts():
    """Верификация контрактов на Etherscan"""
    
    try:
        # Верификация VotingContract
        VotingContract.publish_source(VotingContract[-1])
        print("VotingContract верифицирован")
        
        # Верификация MerkleVerifier
        MerkleVerifier.publish_source(MerkleVerifier[-1])
        print("MerkleVerifier верифицирован")
        
    except Exception as e:
        print(f"Ошибка верификации: {e}")


def get_contract_info(contract_address: str) -> Dict[str, Any]:
    """Получение информации о контракте"""
    
    voting_contract = VotingContract.at(contract_address)
    
    return {
        "address": contract_address,
        "owner": voting_contract.owner(),
        "next_session_id": voting_contract.nextSessionId(),
        "paused": voting_contract.paused()
    }


def main():
    """Основная функция"""
    
    print("=== Развертывание системы голосования ===")
    
    # Развертывание контрактов
    contract_addresses = deploy_contracts()
    
    # Верификация контрактов (если не в development сети)
    if network.show_active() != "development":
        verify_contracts()
    
    print("\n=== Развертывание завершено ===")
    print(f"VotingContract: {contract_addresses['voting_contract']}")
    print(f"MerkleVerifier: {contract_addresses['merkle_verifier']}")
    
    return contract_addresses


if __name__ == "__main__":
    main()
