# Hyperliquid Monitor

A comprehensive monitoring system for Hyperliquid trading addresses that tracks position changes and trade executions in real-time, sending notifications to Slack.

## Features

- 🔄 **Real-time Monitoring**: Uses WebSocket connections for instant updates
- 📊 **Position Tracking**: Monitors position changes, new positions, and closures
- ⚡ **Trade Alerts**: Notifies on new trade executions with detailed information
- 💬 **Slack Integration**: Sends formatted alerts to Slack channels
- 📈 **Dashboard**: Web-based dashboard for monitoring status
- 🔧 **Configurable**: Easy configuration via environment variables
- 🛡️ **Error Handling**: Robust error handling and reconnection logic

## Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd copynof1

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Copy the example configuration file and update it:

```bash
cp config.env.example .env
```

Edit `.env` with your settings:

```env
# Hyperliquid Configuration
HYPERLIQUID_API_URL=https://api.hyperliquid.xyz
HYPERLIQUID_TESTNET=false

# Slack Configuration
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
SLACK_CHANNEL=#trading-alerts

# Monitoring Configuration
MONITORED_ADDRESSES=0x67293d914eafb26878534571add81f6bd2d9fe06,0xaddress2,0xaddress3,0xaddress4,0xaddress5,0xaddress6
UPDATE_INTERVAL=5
LOG_LEVEL=INFO
```

### 3. Running the Monitor

#### Option 1: WebSocket Monitor (Recommended)
```bash
python hyperliquid_websocket_monitor.py
```

#### Option 2: Polling Monitor
```bash
python hyperliquid_monitor.py
```

#### Option 3: Dashboard Only
```bash
python start_monitor.py dashboard
```

## Configuration Details

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `HYPERLIQUID_API_URL` | Hyperliquid API endpoint | `https://api.hyperliquid.xyz` |
| `HYPERLIQUID_TESTNET` | Use testnet | `false` |
| `SLACK_WEBHOOK_URL` | Slack webhook URL | Required |
| `SLACK_CHANNEL` | Slack channel for notifications | Optional |
| `MONITORED_ADDRESSES` | Comma-separated list of addresses | Required |
| `UPDATE_INTERVAL` | Polling interval in seconds | `5` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `DASHBOARD_PORT` | Dashboard port | `5000` |
| `DASHBOARD_DEBUG` | Enable debug mode | `False` |

### Slack Setup

1. Go to your Slack workspace
2. Create a new app or use an existing one
3. Enable Incoming Webhooks
4. Create a webhook for your desired channel
5. Copy the webhook URL to your `.env` file

## Monitoring Types

### Position Monitoring

The system tracks:
- **New Positions**: When a new position is opened
- **Position Updates**: When position size or PnL changes significantly
- **Position Closures**: When a position is completely closed

### Trade Monitoring

The system tracks:
- **Trade Executions**: New trades with details like price, size, and PnL
- **Order Information**: Order IDs and execution details

## Dashboard

Access the web dashboard at `http://localhost:5000` (or your configured port) to view:

- Real-time position data for all monitored addresses
- Total PnL across all addresses
- Position details including leverage and entry prices
- Account values and position counts

## File Structure

```
copynof1/
├── hyperliquid_monitor.py          # Polling-based monitor
├── hyperliquid_websocket_monitor.py # WebSocket-based monitor (recommended)
├── dashboard.py                    # Web dashboard
├── requirements.txt                # Python dependencies
├── config.env.example             # Configuration template
├── templates/
│   └── dashboard.html             # Dashboard HTML template
└── README.md                      # This file
```

## API Reference

### HyperliquidMonitor Class

Main monitoring class for polling-based monitoring.

```python
monitor = HyperliquidMonitor(addresses, slack_notifier)
await monitor.start_monitoring()
```

### HyperliquidWebSocketMonitor Class

WebSocket-based monitoring for real-time updates.

```python
monitor = HyperliquidWebSocketMonitor(addresses, slack_notifier)
monitor.start_monitoring()
```

### SlackNotifier Class

Handles Slack notifications with formatted messages.

```python
notifier = SlackNotifier(webhook_url, channel)
notifier.send_message("Alert message")
```

## Error Handling

The system includes comprehensive error handling:

- **Connection Errors**: Automatic reconnection with exponential backoff
- **API Errors**: Graceful handling of API failures
- **Slack Errors**: Logging of failed notifications
- **Data Errors**: Validation and error recovery

## Logging

Logs are written to:
- Console output
- `hyperliquid_monitor.log` (polling monitor)
- `hyperliquid_websocket_monitor.log` (WebSocket monitor)

Log levels: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`

## Troubleshooting

### Common Issues

1. **WebSocket Connection Failed**
   - Check internet connection
   - Verify Hyperliquid API is accessible
   - Check firewall settings

2. **Slack Notifications Not Working**
   - Verify webhook URL is correct
   - Check Slack app permissions
   - Test webhook manually

3. **Address Not Found**
   - Verify address format (must start with 0x)
   - Check if address exists on Hyperliquid
   - Ensure address has trading activity

### Debug Mode

Enable debug logging:

```env
LOG_LEVEL=DEBUG
```

### Testing Configuration

Test your configuration:

```python
from hyperliquid.info import Info
from hyperliquid.utils import constants

info = Info(constants.MAINNET_API_URL, skip_ws=True)
user_state = info.user_state("0x67293d914eafb26878534571add81f6bd2d9fe06")
print(user_state)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the logs for error messages
3. Open an issue on GitHub

## Changelog

### v1.0.0
- Initial release
- WebSocket and polling monitoring
- Slack integration
- Web dashboard
- Comprehensive error handling
