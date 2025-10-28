# Hyperliquid Monitor - Setup Instructions

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd copynof1
```

### 2. Set Up Environment
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
# Copy example configuration
cp config.env.example .env

# Edit .env with your settings
nano .env  # or use your preferred editor
```

### 4. Run the System
```bash
# Start dashboard
python start_monitor.py dashboard

# Or start WebSocket monitor
python start_monitor.py websocket

# Or start all services
python start_monitor.py all
```

## 📋 Required Configuration

### Environment Variables (.env file)
```env
# Required
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
MONITORED_ADDRESSES=0x67293D914eAFb26878534571add81F6Bd2D9fE06,0x1b7A7D099a670256207a30dD0AE13D35f278010f,0x59fA085d106541A834017b97060bcBBb0aa82869,0x56D652e62998251b56C8398FB11fcFe464c08F84,0xC20aC4Dc4188660cBF555448AF52694CA62b0734,0x7A8Fd8bBA33e37361ca6b0cb4518A44681BaD2f3
MONITORED_ADDRESS_NAMES=GPT,Gemini,Claude,Grok,Deepseek,Qwen

# Optional
SLACK_CHANNEL=#trading-alerts
UPDATE_INTERVAL=5
LOG_LEVEL=INFO
DASHBOARD_PORT=5555
DASHBOARD_DEBUG=true
```

## 🔧 Features

- **Real-time Monitoring**: WebSocket and polling-based monitoring
- **6 AI Models**: GPT, Gemini, Claude, Grok, Deepseek, Qwen
- **Slack Integration**: Position and trade alerts
- **Web Dashboard**: Live data visualization at http://localhost:5555
- **Error Handling**: Robust reconnection and error recovery

## 📊 Dashboard

Access the dashboard at: `http://localhost:5555`

Features:
- Live position data for all 6 AI models
- Real-time PnL tracking
- Account value monitoring
- Position details with leverage and entry prices

## 🚨 Slack Setup

1. Go to your Slack workspace
2. Create a new app or use existing one
3. Enable Incoming Webhooks
4. Create webhook for desired channel
5. Copy webhook URL to `.env` file

## 🛠️ Troubleshooting

### Common Issues
1. **Port already in use**: `lsof -ti:5555 | xargs kill -9`
2. **Missing dependencies**: `pip install -r requirements.txt`
3. **Environment variables**: Check `.env` file exists and is configured

### Debug Mode
```bash
export LOG_LEVEL=DEBUG
python start_monitor.py dashboard
```

## 📁 Project Structure

```
copynof1/
├── hyperliquid_monitor.py          # Polling-based monitor
├── hyperliquid_websocket_monitor.py # WebSocket monitor
├── dashboard.py                    # Web dashboard
├── start_monitor.py               # Startup script
├── requirements.txt               # Dependencies
├── config.env.example            # Configuration template
├── templates/
│   └── dashboard.html            # Dashboard UI
└── README.md                     # Full documentation
```

## 🎯 Next Steps

1. Set up your Slack webhook
2. Configure the monitored addresses
3. Run the dashboard: `python start_monitor.py dashboard`
4. Access: http://localhost:5555
5. Monitor all 6 AI models in real-time!

## 📞 Support

For issues:
1. Check logs in `hyperliquid_monitor.log`
2. Run debug mode: `LOG_LEVEL=DEBUG python start_monitor.py dashboard`
3. Check the troubleshooting section in README.md
