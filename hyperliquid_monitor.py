#!/usr/bin/env python3
"""
Hyperliquid Address Monitor
Monitors multiple Hyperliquid addresses for position and trade changes,
sending notifications to Slack.
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime
from typing import Dict, List, Optional, Set
from dataclasses import dataclass

import requests
from hyperliquid.info import Info
from hyperliquid.utils import constants
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class PositionData:
    """Data structure for position information"""
    coin: str
    size: float
    entry_price: float
    unrealized_pnl: float
    leverage: float
    is_long: bool
    timestamp: datetime

@dataclass
class TradeData:
    """Data structure for trade information"""
    coin: str
    side: str
    price: float
    size: float
    closed_pnl: float
    timestamp: datetime
    order_id: str

class SlackNotifier:
    """Handles Slack notifications"""
    
    def __init__(self, webhook_url: str, channel: str = None):
        self.webhook_url = webhook_url
        self.channel = channel
        self.session = requests.Session()
    
    def send_message(self, message: str, blocks: List[Dict] = None) -> bool:
        """Send a message to Slack"""
        try:
            payload = {
                "text": message,
                "channel": self.channel
            }
            if blocks:
                payload["blocks"] = blocks
            
            response = self.session.post(self.webhook_url, json=payload)
            response.raise_for_status()
            return True
        except Exception as e:
            logging.error(f"Failed to send Slack message: {e}")
            return False
    
    def format_position_alert(self, address: str, position: PositionData) -> Dict:
        """Format position data for Slack"""
        pnl_emoji = "🟢" if position.unrealized_pnl >= 0 else "🔴"
        side_emoji = "📈" if position.is_long else "📉"
        
        return {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Position Update* {pnl_emoji}\n"
                       f"*Address:* `{address[:8]}...{address[-6:]}`\n"
                       f"*Coin:* {position.coin} {side_emoji}\n"
                       f"*Size:* {position.size}\n"
                       f"*Entry Price:* ${position.entry_price:,.2f}\n"
                       f"*Unrealized PnL:* ${position.unrealized_pnl:,.2f}\n"
                       f"*Leverage:* {position.leverage}x\n"
                       f"*Time:* {position.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
            }
        }
    
    def format_trade_alert(self, address: str, trade: TradeData) -> Dict:
        """Format trade data for Slack"""
        side_emoji = "🟢" if trade.side == "B" else "🔴"
        pnl_emoji = "💰" if trade.closed_pnl > 0 else "💸"
        
        return {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Trade Executed* {side_emoji}\n"
                       f"*Address:* `{address[:8]}...{address[-6:]}`\n"
                       f"*Coin:* {trade.coin}\n"
                       f"*Side:* {trade.side} ({'Buy' if trade.side == 'B' else 'Sell'})\n"
                       f"*Price:* ${trade.price:,.2f}\n"
                       f"*Size:* {trade.size}\n"
                       f"*Closed PnL:* ${trade.closed_pnl:,.2f} {pnl_emoji}\n"
                       f"*Order ID:* `{trade.order_id}`\n"
                       f"*Time:* {trade.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
            }
        }

class HyperliquidMonitor:
    """Monitors Hyperliquid addresses for position and trade changes"""
    
    def __init__(self, addresses: List[str], slack_notifier: SlackNotifier):
        self.addresses = addresses
        self.slack_notifier = slack_notifier
        self.info = Info(constants.MAINNET_API_URL, skip_ws=False)
        
        # Track previous states
        self.previous_positions: Dict[str, Dict[str, PositionData]] = {}
        self.previous_trades: Dict[str, Set[str]] = {}
        
        # Initialize tracking for each address
        for address in addresses:
            self.previous_positions[address] = {}
            self.previous_trades[address] = set()
    
    def get_user_positions(self, address: str) -> Dict[str, PositionData]:
        """Get current positions for a user"""
        try:
            user_state = self.info.user_state(address)
            positions = {}
            
            for position in user_state.get("assetPositions", []):
                pos = position["position"]
                if float(pos["szi"]) != 0:  # Only track non-zero positions
                    positions[pos["coin"]] = PositionData(
                        coin=pos["coin"],
                        size=float(pos["szi"]),
                        entry_price=float(pos["entryPx"]),
                        unrealized_pnl=float(pos["unrealizedPnl"]),
                        leverage=float(pos["leverage"]),
                        is_long=float(pos["szi"]) > 0,
                        timestamp=datetime.now()
                    )
            
            return positions
        except Exception as e:
            logging.error(f"Failed to get positions for {address}: {e}")
            return {}
    
    def get_user_trades(self, address: str) -> List[TradeData]:
        """Get recent trades for a user"""
        try:
            fills = self.info.user_fills(address)
            trades = []
            
            for fill in fills:
                trade = TradeData(
                    coin=fill["coin"],
                    side=fill["side"],
                    price=float(fill["px"]),
                    size=float(fill["sz"]),
                    closed_pnl=float(fill.get("closedPnl", 0)),
                    timestamp=datetime.fromtimestamp(fill["time"] / 1000),
                    order_id=str(fill["oid"])
                )
                trades.append(trade)
            
            return trades
        except Exception as e:
            logging.error(f"Failed to get trades for {address}: {e}")
            return []
    
    def detect_position_changes(self, address: str, current_positions: Dict[str, PositionData]):
        """Detect and alert on position changes"""
        previous = self.previous_positions[address]
        
        # Check for new positions
        for coin, position in current_positions.items():
            if coin not in previous:
                logging.info(f"New position detected for {address}: {coin}")
                blocks = [self.slack_notifier.format_position_alert(address, position)]
                self.slack_notifier.send_message(
                    f"🆕 New position opened for {address[:8]}...{address[-6:]}",
                    blocks
                )
        
        # Check for closed positions
        for coin, position in previous.items():
            if coin not in current_positions:
                logging.info(f"Position closed for {address}: {coin}")
                self.slack_notifier.send_message(
                    f"🔚 Position closed for {address[:8]}...{address[-6:]}: {coin}"
                )
        
        # Check for position size changes
        for coin, position in current_positions.items():
            if coin in previous:
                prev_pos = previous[coin]
                if (abs(position.size - prev_pos.size) > 0.001 or 
                    abs(position.unrealized_pnl - prev_pos.unrealized_pnl) > 0.01):
                    logging.info(f"Position updated for {address}: {coin}")
                    blocks = [self.slack_notifier.format_position_alert(address, position)]
                    self.slack_notifier.send_message(
                        f"📊 Position updated for {address[:8]}...{address[-6:]}",
                        blocks
                    )
        
        # Update previous positions
        self.previous_positions[address] = current_positions.copy()
    
    def detect_new_trades(self, address: str, current_trades: List[TradeData]):
        """Detect and alert on new trades"""
        previous_trade_ids = self.previous_trades[address]
        new_trades = []
        
        for trade in current_trades:
            if trade.order_id not in previous_trade_ids:
                new_trades.append(trade)
                previous_trade_ids.add(trade.order_id)
        
        # Send alerts for new trades
        for trade in new_trades:
            logging.info(f"New trade detected for {address}: {trade.coin}")
            blocks = [self.slack_notifier.format_trade_alert(address, trade)]
            self.slack_notifier.send_message(
                f"⚡ New trade for {address[:8]}...{address[-6:]}",
                blocks
            )
    
    async def monitor_address(self, address: str):
        """Monitor a single address"""
        logging.info(f"Starting monitoring for address: {address}")
        
        while True:
            try:
                # Get current positions and trades
                current_positions = self.get_user_positions(address)
                current_trades = self.get_user_trades(address)
                
                # Detect changes
                self.detect_position_changes(address, current_positions)
                self.detect_new_trades(address, current_trades)
                
                # Wait before next check
                await asyncio.sleep(int(os.getenv("UPDATE_INTERVAL", 5)))
                
            except Exception as e:
                logging.error(f"Error monitoring {address}: {e}")
                await asyncio.sleep(10)  # Wait longer on error
    
    async def start_monitoring(self):
        """Start monitoring all addresses"""
        logging.info(f"Starting monitoring for {len(self.addresses)} addresses")
        
        # Send startup notification
        self.slack_notifier.send_message(
            f"🚀 Hyperliquid Monitor started!\n"
            f"Monitoring {len(self.addresses)} addresses:\n" +
            "\n".join([f"• `{addr[:8]}...{addr[-6:]}`" for addr in self.addresses])
        )
        
        # Create monitoring tasks for each address
        tasks = []
        for address in self.addresses:
            task = asyncio.create_task(self.monitor_address(address))
            tasks.append(task)
        
        # Wait for all tasks
        await asyncio.gather(*tasks, return_exceptions=True)

def setup_logging():
    """Setup logging configuration"""
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('hyperliquid_monitor.log'),
            logging.StreamHandler()
        ]
    )

def main():
    """Main function"""
    setup_logging()
    
    # Load configuration
    slack_webhook = os.getenv("SLACK_WEBHOOK_URL")
    slack_channel = os.getenv("SLACK_CHANNEL")
    addresses_str = os.getenv("MONITORED_ADDRESSES", "")
    
    if not slack_webhook:
        logging.error("SLACK_WEBHOOK_URL not set in environment variables")
        return
    
    if not addresses_str:
        logging.error("MONITORED_ADDRESSES not set in environment variables")
        return
    
    addresses = [addr.strip() for addr in addresses_str.split(",") if addr.strip()]
    
    if not addresses:
        logging.error("No valid addresses provided")
        return
    
    # Initialize components
    slack_notifier = SlackNotifier(slack_webhook, slack_channel)
    monitor = HyperliquidMonitor(addresses, slack_notifier)
    
    # Start monitoring
    try:
        asyncio.run(monitor.start_monitoring())
    except KeyboardInterrupt:
        logging.info("Monitoring stopped by user")
        slack_notifier.send_message("🛑 Hyperliquid Monitor stopped")
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        slack_notifier.send_message(f"❌ Hyperliquid Monitor crashed: {e}")

if __name__ == "__main__":
    main()
