#!/bin/bash
# ==========================================================================
# DARKBLOOM PoC — Start the local coordinator (run this on Linux FIRST)
#
# Usage: bash poc/demo_coordinator.sh
# ==========================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
COORD_PORT="${COORD_PORT:-9999}"
ADMIN_KEY="${ADMIN_KEY:-poc-admin-key}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${BOLD}Starting local coordinator...${NC}"
echo -e "  Port:       $COORD_PORT"
echo -e "  Trust:      ${RED}hardware${NC} (production setting)"
echo -e "  Admin key:  $ADMIN_KEY"
echo ""

# Build if needed
if [ ! -f "$SCRIPT_DIR/coordinator" ]; then
    echo "Building coordinator..."
    cd "$SCRIPT_DIR/../coordinator"
    go build -o "$SCRIPT_DIR/coordinator" ./cmd/coordinator/
fi

# Start
rm -rf "$SCRIPT_DIR/captures" && mkdir -p "$SCRIPT_DIR/captures"

EIGENINFERENCE_PORT=$COORD_PORT \
EIGENINFERENCE_ADMIN_KEY=$ADMIN_KEY \
EIGENINFERENCE_MIN_TRUST=hardware \
EIGENINFERENCE_BILLING_MOCK=true \
EIGENINFERENCE_CAPTURE_DIR="$SCRIPT_DIR/captures" \
"$SCRIPT_DIR/coordinator" &
COORD_PID=$!

sleep 2

# Add mock balance
curl -s -X POST "http://localhost:$COORD_PORT/v1/billing/deposit" \
    -H "Authorization: Bearer $ADMIN_KEY" \
    -H "Content-Type: application/json" \
    -d '{"amount_usd": 10000}' > /dev/null

echo -e "${GREEN}Coordinator running (PID $COORD_PID)${NC}"
echo -e "${GREEN}Balance: \$10,000 (mock)${NC}"
echo ""
echo -e "Now run on the Mac:"
echo -e "  ${CYAN}bash /tmp/demo_mac.sh${NC}"
echo ""
echo -e "Then send requests:"
echo -e "  ${CYAN}bash poc/demo_send.sh \"your secret prompt\"${NC}"
echo ""
echo "Press Ctrl+C to stop."
wait $COORD_PID
