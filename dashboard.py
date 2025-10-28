#!/usr/bin/env python3
"""
Simple Dashboard for Hyperliquid Monitor
Provides a basic web interface to view monitoring status and recent activity.
"""

import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List
from flask import Flask, render_template, jsonify
import requests
from hyperliquid.info import Info
from hyperliquid.utils import constants
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)


class DashboardData:
    """Manages dashboard data"""

    def __init__(self):
        self.info = Info(constants.MAINNET_API_URL, skip_ws=True)
        self.addresses = self.load_addresses()
        self.address_names = self.load_address_names()
        self.last_update = None
        self.cache_duration = 30  # seconds

    def load_addresses(self) -> List[str]:
        """Load monitored addresses from environment"""
        addresses_str = os.getenv("MONITORED_ADDRESSES", "")
        return [addr.strip() for addr in addresses_str.split(",") if addr.strip()]

    def load_address_names(self) -> Dict[str, str]:
        """Load address names mapping from environment"""
        names_str = os.getenv("MONITORED_ADDRESS_NAMES", "")
        names = [name.strip() for name in names_str.split(",") if name.strip()]

        # Create mapping of address to name
        address_to_name = {}
        for i, address in enumerate(self.addresses):
            if i < len(names):
                address_to_name[address] = names[i]
            else:
                address_to_name[address] = f"Address {i+1}"

        return address_to_name

    def get_user_summary(self, address: str) -> Dict:
        """Get summary data for a user"""
        try:
            user_state = self.info.user_state(address)

            # Calculate total PnL
            total_pnl = 0
            positions = []

            for position in user_state.get("assetPositions", []):
                pos = position["position"]
                if float(pos["szi"]) != 0:
                    pnl = float(pos["unrealizedPnl"])
                    total_pnl += pnl
                    positions.append(
                        {
                            "coin": pos["coin"],
                            "size": float(pos["szi"]),
                            "entry_price": float(pos["entryPx"]),
                            "unrealized_pnl": pnl,
                            "leverage": (
                                float(pos["leverage"]["value"])
                                if isinstance(pos["leverage"], dict)
                                else float(pos["leverage"])
                            ),
                            "is_long": float(pos["szi"]) > 0,
                        }
                    )

            # Handle account value - it might be a string or dict
            account_value = user_state.get("marginSummary", {}).get("accountValue", 0)
            if isinstance(account_value, dict):
                account_value = account_value.get("value", 0)
            account_value = float(account_value) if account_value else 0

            return {
                "address": address,
                "name": self.address_names.get(address, "Unknown"),
                "account_value": account_value,
                "total_pnl": total_pnl,
                "positions": positions,
                "position_count": len(positions),
                "last_updated": datetime.now().isoformat(),
            }
        except Exception as e:
            return {
                "address": address,
                "name": self.address_names.get(address, "Unknown"),
                "error": str(e),
                "last_updated": datetime.now().isoformat(),
            }

    def get_all_summaries(self) -> Dict:
        """Get summaries for all monitored addresses"""
        if not self.addresses:
            return {"error": "No addresses configured"}

        summaries = []
        for address in self.addresses:
            summary = self.get_user_summary(address)
            summaries.append(summary)

        return {
            "addresses": summaries,
            "total_addresses": len(self.addresses),
            "last_updated": datetime.now().isoformat(),
        }


# Global dashboard data instance
dashboard_data = DashboardData()


@app.route("/")
def index():
    """Main dashboard page"""
    return render_template("dashboard.html")


@app.route("/api/summaries")
def api_summaries():
    """API endpoint for address summaries"""
    return jsonify(dashboard_data.get_all_summaries())


@app.route("/api/address/<address>")
def api_address(address):
    """API endpoint for specific address details"""
    summary = dashboard_data.get_user_summary(address)
    return jsonify(summary)


@app.route("/api/health")
def api_health():
    """Health check endpoint"""
    return jsonify(
        {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "monitored_addresses": len(dashboard_data.addresses),
        }
    )


if __name__ == "__main__":
    port = int(os.getenv("DASHBOARD_PORT", 5555))
    debug = os.getenv("DASHBOARD_DEBUG", "False").lower() == "true"

    print(f"Starting dashboard on port {port}")
    print(f"Monitored addresses: {len(dashboard_data.addresses)}")

    app.run(host="0.0.0.0", port=port, debug=debug)
