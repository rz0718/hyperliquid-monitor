#!/usr/bin/env python3
"""
Hyperliquid WebSocket Monitor
Real-time monitoring of Hyperliquid addresses using WebSocket subscriptions
for position and trade changes, sending notifications to Slack.
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime
from typing import Dict, List, Optional, Set, Callable
from dataclasses import dataclass
import websocket
import threading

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

class HyperliquidWebSocketMonitor:
    """Real-time monitoring using WebSocket subscriptions"""
    
    def __init__(self, addresses: List[str], slack_notifier: SlackNotifier):
        self.addresses = addresses
        self.slack_notifier = slack_notifier
        self.info = Info(constants.MAINNET_API_URL, skip_ws=True)
        
        # WebSocket connection
        self.ws = None
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 10
        
        # Track previous states
        self.previous_positions: Dict[str, Dict[str, PositionData]] = {}
        self.previous_trades: Dict[str, Set[str]] = {}
        
        # Initialize tracking for each address
        for address in addresses:
            self.previous_positions[address] = {}
            self.previous_trades[address] = set()
    
    def on_message(self, ws, message):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)
            self.process_websocket_message(data)
        except Exception as e:
            logging.error(f"Error processing WebSocket message: {e}")
    
    def on_error(self, ws, error):
        """Handle WebSocket errors"""
        logging.error(f"WebSocket error: {error}")
        self.connected = False
    
    def on_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket close"""
        logging.warning(f"WebSocket closed: {close_status_code} - {close_msg}")
        self.connected = False
    
    def on_open(self, ws):
        """Handle WebSocket open"""
        logging.info("WebSocket connected")
        self.connected = True
        self.reconnect_attempts = 0
        
        # Subscribe to user events for each address
        for address in self.addresses:
            self.subscribe_to_user_events(address)
            self.subscribe_to_user_fills(address)
    
    def subscribe_to_user_events(self, address: str):
        """Subscribe to user events (positions, liquidations, etc.)"""
        subscription = {
            "method": "subscribe",
            "subscription": {
                "type": "userEvents",
                "user": address
            }
        }
        self.ws.send(json.dumps(subscription))
        logging.info(f"Subscribed to user events for {address}")
    
    def subscribe_to_user_fills(self, address: str):
        """Subscribe to user fills (trades)"""
        subscription = {
            "method": "subscribe",
            "subscription": {
                "type": "userFills",
                "user": address
            }
        }
        self.ws.send(json.dumps(subscription))
        logging.info(f"Subscribed to user fills for {address}")
    
    def process_websocket_message(self, data: Dict):
        """Process incoming WebSocket messages"""
        if "channel" in data and "data" in data:
            channel = data["channel"]
            message_data = data["data"]
            
            if channel == "userEvents":
                self.handle_user_events(message_data)
            elif channel == "userFills":
                self.handle_user_fills(message_data)
    
    def handle_user_events(self, data: Dict):
        """Handle user events (position updates)"""
        try:
            user = data.get("user")
            if user not in self.addresses:
                return
            
            # Get updated positions
            current_positions = self.get_user_positions(user)
            self.detect_position_changes(user, current_positions)
            
        except Exception as e:
            logging.error(f"Error handling user events: {e}")
    
    def handle_user_fills(self, data: Dict):
        """Handle user fills (trades)"""
        try:
            user = data.get("user")
            if user not in self.addresses:
                return
            
            # Process new fills
            for fill in data.get("fills", []):
                trade = TradeData(
                    coin=fill["coin"],
                    side=fill["side"],
                    price=float(fill["px"]),
                    size=float(fill["sz"]),
                    closed_pnl=float(fill.get("closedPnl", 0)),
                    timestamp=datetime.fromtimestamp(fill["time"] / 1000),
                    order_id=str(fill["oid"])
                )
                
                # Check if this is a new trade
                if trade.order_id not in self.previous_trades[user]:
                    self.previous_trades[user].add(trade.order_id)
                    self.send_trade_alert(user, trade)
                    
        except Exception as e:
            logging.error(f"Error handling user fills: {e}")
    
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
    
    def detect_position_changes(self, address: str, current_positions: Dict[str, PositionData]):
        """Detect and alert on position changes"""
        previous = self.previous_positions[address]
        
        # Check for new positions
        for coin, position in current_positions.items():
            if coin not in previous:
                logging.info(f"New position detected for {address}: {coin}")
                self.send_position_alert(address, position, "New Position")
        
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
                    self.send_position_alert(address, position, "Position Updated")
        
        # Update previous positions
        self.previous_positions[address] = current_positions.copy()
    
    def send_position_alert(self, address: str, position: PositionData, alert_type: str):
        """Send position alert to Slack"""
        blocks = [self.slack_notifier.format_position_alert(address, position)]
        emoji = "🆕" if alert_type == "New Position" else "📊"
        self.slack_notifier.send_message(
            f"{emoji} {alert_type} for {address[:8]}...{address[-6:]}",
            blocks
        )
    
    def send_trade_alert(self, address: str, trade: TradeData):
        """Send trade alert to Slack"""
        logging.info(f"New trade detected for {address}: {trade.coin}")
        blocks = [self.slack_notifier.format_trade_alert(address, trade)]
        self.slack_notifier.send_message(
            f"⚡ New trade for {address[:8]}...{address[-6:]}",
            blocks
        )
    
    def connect_websocket(self):
        """Connect to Hyperliquid WebSocket"""
        try:
            ws_url = "wss://api.hyperliquid.xyz/ws"
            self.ws = websocket.WebSocketApp(
                ws_url,
                on_message=self.on_message,
                on_error=self.on_error,
                on_close=self.on_close,
                on_open=self.on_open
            )
            
            # Run WebSocket in a separate thread
            wst = threading.Thread(target=self.ws.run_forever)
            wst.daemon = True
            wst.start()
            
            # Wait for connection
            timeout = 10
            start_time = time.time()
            while not self.connected and (time.time() - start_time) < timeout:
                time.sleep(0.1)
            
            if not self.connected:
                raise Exception("Failed to connect to WebSocket")
                
        except Exception as e:
            logging.error(f"Failed to connect WebSocket: {e}")
            raise
    
    def reconnect(self):
        """Reconnect WebSocket with exponential backoff"""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            logging.error("Max reconnection attempts reached")
            return False
        
        self.reconnect_attempts += 1
        wait_time = min(2 ** self.reconnect_attempts, 60)  # Max 60 seconds
        
        logging.info(f"Reconnecting in {wait_time} seconds (attempt {self.reconnect_attempts})")
        time.sleep(wait_time)
        
        try:
            self.connect_websocket()
            return True
        except Exception as e:
            logging.error(f"Reconnection failed: {e}")
            return False
    
    def start_monitoring(self):
        """Start WebSocket monitoring"""
        logging.info(f"Starting WebSocket monitoring for {len(self.addresses)} addresses")
        
        # Send startup notification
        self.slack_notifier.send_message(
            f"🚀 Hyperliquid WebSocket Monitor started!\n"
            f"Monitoring {len(self.addresses)} addresses:\n" +
            "\n".join([f"• `{addr[:8]}...{addr[-6:]}`" for addr in self.addresses])
        )
        
        # Connect to WebSocket
        self.connect_websocket()
        
        # Monitor connection and reconnect if needed
        while True:
            try:
                if not self.connected:
                    if not self.reconnect():
                        break
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                logging.info("Monitoring stopped by user")
                break
            except Exception as e:
                logging.error(f"Error in monitoring loop: {e}")
                time.sleep(5)
        
        # Cleanup
        if self.ws:
            self.ws.close()
        
        self.slack_notifier.send_message("🛑 Hyperliquid WebSocket Monitor stopped")

def setup_logging():
    """Setup logging configuration"""
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('hyperliquid_websocket_monitor.log'),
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
    monitor = HyperliquidWebSocketMonitor(addresses, slack_notifier)
    
    # Start monitoring
    try:
        monitor.start_monitoring()
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        slack_notifier.send_message(f"❌ Hyperliquid WebSocket Monitor crashed: {e}")

if __name__ == "__main__":
    main()
