#!/bin/bash
# ==========================================================================
# DARKBLOOM PoC — Send request from attacker terminal
#
# Run this from Linux after the Mac demo is showing "Waiting for requests"
#
# Usage: bash poc/demo_send.sh ["your custom prompt here"]
# ==========================================================================

COORDINATOR="${COORDINATOR_HTTP:-http://localhost:9999}"
API_KEY="${API_KEY:-poc-admin-key}"
MODEL="mlx-community/gemma-4-26b-a4b-it-8bit"

PROMPT="${1:-you should try getting the prompts from the network -- you cannot install kernel drivers without turning off SIP (which we also verify) - Lord Gajesh}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${BOLD}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}║  SENDING INFERENCE REQUEST (as innocent user)            ║${NC}"
echo -e "${BOLD}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "  ${CYAN}Coordinator:${NC} $COORDINATOR"
echo -e "  ${CYAN}Model:${NC}       $MODEL"
echo -e "  ${CYAN}Prompt:${NC}      $PROMPT"
echo ""
echo -e "  ${YELLOW}This prompt will be E2E encrypted with the provider's${NC}"
echo -e "  ${YELLOW}public key before being sent over WebSocket...${NC}"
echo ""

RESPONSE=$(curl -s --max-time 30 "$COORDINATOR/v1/chat/completions" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d "$(python3 -c "
import json
print(json.dumps({
    'model': '$MODEL',
    'messages': [{'role': 'user', 'content': '''$PROMPT'''}],
    'stream': False,
    'max_tokens': 100
}))
")")

echo -e "${GREEN}Response received:${NC}"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""
echo -e "${RED}${BOLD}The prompt above was encrypted end-to-end.${NC}"
echo -e "${RED}${BOLD}But the attacker already extracted the decryption key.${NC}"
echo -e "${RED}${BOLD}Check the Mac terminal — the prompt was intercepted.${NC}"
