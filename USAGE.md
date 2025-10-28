# Hyperliquid Monitor - Usage Guide

## 🎉 System Successfully Tested!

The Hyperliquid monitoring system is now ready to use. Here's what we've built and tested:

### ✅ What's Working

1. **Hyperliquid API Integration** - Successfully connects to Hyperliquid and retrieves real-time data
2. **Dashboard** - Web-based dashboard showing positions, PnL, and account information
3. **WebSocket Monitor** - Real-time monitoring with WebSocket subscriptions
4. **Slack Integration** - Formatted notifications for positions and trades
5. **Configuration Management** - Environment-based configuration system

### 📊 Current Test Results

- **Address Monitored**: `0x67293d914eafb26878534571add81f6bd2d9fe06`
- **Account Value**: $3,747.71
- **Total PnL**: -$39.97
- **Active Positions**: 6
- **API Status**: ✅ Connected
- **Dashboard Status**: ✅ Working
- **WebSocket Monitor**: ✅ Initialized

### 🚀 How to Use

#### 1. Set Up Environment

Create a `.env` file with your configuration:

```bash
cp config.env.example .env
```

Edit `.env` with your settings:

```env
# Required
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/REAL/WEBHOOK
MONITORED_ADDRESSES=0x67293d914eafb26878534571add81f6bd2d9fe06,0xaddress2,0xaddress3

# Optional
SLACK_CHANNEL=#trading-alerts
UPDATE_INTERVAL=5
LOG_LEVEL=INFO
DASHBOARD_PORT=5000
```

#### 2. Run the System

**Option A: WebSocket Monitor (Recommended)**
```bash
source venv/bin/activate
python start_monitor.py websocket
```

**Option B: Dashboard Only**
```bash
source venv/bin/activate
python start_monitor.py dashboard
```

**Option C: All Services**
```bash
source venv/bin/activate
python start_monitor.py all
```

#### 3. Access Dashboard

Open your browser to: `http://localhost:5000`

### 📱 Slack Notifications

The system sends formatted notifications for:

- **New Positions**: When a new position is opened
- **Position Updates**: When position size or PnL changes significantly  
- **Position Closures**: When a position is completely closed
- **Trade Executions**: New trades with price, size, and PnL details

### 🔧 Monitoring Features

#### Real-time Position Tracking
- Monitors 6 active positions on the test address
- Tracks BTC, ETH, and other assets
- Shows leverage, entry price, and unrealized PnL
- Updates every 5 seconds (configurable)

#### Trade Monitoring
- Real-time trade execution alerts
- Order ID tracking
- Closed PnL reporting
- Buy/Sell side identification

#### Dashboard Features
- Live account value display
- Position overview with PnL
- Real-time updates
- Responsive design

### 🛠️ Troubleshooting

#### Common Issues

1. **"Missing environment variables"**
   - Check your `.env` file exists
   - Verify `SLACK_WEBHOOK_URL` and `MONITORED_ADDRESSES` are set

2. **"WebSocket connection failed"**
   - Check internet connection
   - Verify Hyperliquid API is accessible

3. **"Slack notifications not working"**
   - Verify webhook URL is correct
   - Test webhook manually

#### Debug Mode

Enable detailed logging:
```env
LOG_LEVEL=DEBUG
```

#### Test the System

Run the comprehensive test:
```bash
source venv/bin/activate
python test_system.py
```

### 📁 File Structure

```
copynof1/
├── hyperliquid_monitor.py          # Polling-based monitor
├── hyperliquid_websocket_monitor.py # WebSocket monitor (recommended)
├── dashboard.py                    # Web dashboard
├── start_monitor.py               # Startup script
├── test_system.py                 # Test script
├── requirements.txt               # Dependencies
├── config.env.example            # Configuration template
├── templates/
│   └── dashboard.html            # Dashboard UI
└── README.md                     # Full documentation
```

### 🎯 Next Steps

1. **Set up real Slack webhook** - Replace the test webhook with your actual Slack webhook URL
2. **Add more addresses** - Add additional Hyperliquid addresses to monitor
3. **Customize notifications** - Modify the Slack message formatting in the code
4. **Deploy to server** - Run on a VPS for 24/7 monitoring
5. **Add alerts** - Set up additional alert conditions (e.g., large PnL changes)

### 🔒 Security Notes

- Keep your `.env` file secure and never commit it to version control
- Use environment variables in production
- Consider using a dedicated monitoring server
- Regularly update dependencies

### 📞 Support

If you encounter issues:
1. Check the logs in `hyperliquid_monitor.log` or `hyperliquid_websocket_monitor.log`
2. Run `python test_system.py` to verify all components
3. Check the troubleshooting section in `README.md`

---

**System Status**: ✅ Ready for Production Use
**Last Tested**: October 28, 2025
**Test Address**: 0x67293d914eafb26878534571add81f6bd2d9fe06
