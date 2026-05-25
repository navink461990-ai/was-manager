#!/usr/bin/env bash
# scripts/test_ansible.sh — Verify Ansible connectivity to all WAS hosts
set -euo pipefail

INVENTORY="${1:-ansible/inventory/hosts}"

echo "Testing Ansible connectivity..."
echo "Inventory: $INVENTORY"
echo ""

echo "--- Ping all hosts ---"
ansible all -i "$INVENTORY" -m ping

echo ""
echo "--- Gather minimal facts ---"
ansible all -i "$INVENTORY" -m setup \
    -a "filter=ansible_distribution,ansible_memtotal_mb,ansible_processor_cores"

echo ""
echo "All connectivity tests passed."
