import MetaTrader5 as mt5
import time
from datetime import datetime

# ==========================================
# CONFIGURATION
# ==========================================
SYMBOL = "XAUUSD"          # Gold
LOT_SIZE = 0.01            # Minimum lot size
PROFIT_TARGET_USD = 10.0   # Close trade when profit hits $10
STOP_LOSS_USD = 10.0       # Stop loss distance ($10 move in Gold)
TAKE_PROFIT_USD = 20.0     # Target distance ($20 move in Gold)

# ==========================================
# MT5 SETUP
# ==========================================
print(f"[{datetime.now().strftime('%H:%M:%S')}] Connecting to MetaTrader 5...")
if not mt5.initialize():
    print(f"❌ MT5 initialize() failed, error code = {mt5.last_error()}")
    print("Make sure MetaTrader 5 is open and logged into your Demo account.")
    quit()

print("✅ Connected to MT5!")

# Ensure symbol is visible in Market Watch
if not mt5.symbol_select(SYMBOL, True):
    print(f"❌ Failed to select {SYMBOL}. Check the symbol name in Market Watch.")
    mt5.shutdown()
    quit()

# ==========================================
# TRADE FUNCTIONS
# ==========================================
def place_trade(direction):
    tick = mt5.symbol_info_tick(SYMBOL)
    if tick is None:
        print("❌ Cannot get tick data.")
        return

    if direction == "BUY":
        price = tick.ask
        sl = price - STOP_LOSS_USD
        tp = price + TAKE_PROFIT_USD
        order_type = mt5.ORDER_TYPE_BUY
    else:
        price = tick.bid
        sl = price + STOP_LOSS_USD
        tp = price - TAKE_PROFIT_USD
        order_type = mt5.ORDER_TYPE_SELL

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": SYMBOL,
        "volume": LOT_SIZE,
        "type": order_type,
        "price": price,
        "sl": sl,
        "tp": tp,
        "deviation": 20,
        "magic": 123456,
        "comment": "Algo Bot",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }

    result = mt5.order_send(request)
    
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"❌ Order FAILED. Error code: {result.retcode}")
        if result.retcode == 10027:
            print("👉 FIX: Click the 'Algo Trading' button at the top of MT5 so it turns GREEN.")
    else:
        print(f"✅ ORDER PLACED: {direction} {SYMBOL} @ {result.price} | Ticket: {result.order}")

def monitor_trades():
    positions = mt5.positions_get()
    if positions is None or len(positions) == 0:
        return

    for pos in positions:
        if pos.magic != 123456:
            continue # Ignore manual trades

        # If profit target is hit, close the trade
        if pos.profit >= PROFIT_TARGET_USD:
            print(f"💰 [PROFIT HIT] Closing {pos.symbol} Ticket #{pos.ticket} for ${pos.profit:.2f} profit.")
            
            close_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_BUY
            tick = mt5.symbol_info_tick(pos.symbol)
            close_price = tick.bid if pos.type == mt5.POSITION_TYPE_BUY else tick.ask

            close_request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "position": pos.ticket,
                "symbol": pos.symbol,
                "volume": pos.volume,
                "type": close_type,
                "price": close_price,
                "deviation": 20,
                "magic": 123456,
                "comment": "Auto Profit Close",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            close_result = mt5.order_send(close_request)
            if close_result.retcode == mt5.TRADE_RETCODE_DONE:
                print("✅ Trade closed successfully.")
            else:
                print(f"❌ Failed to close trade. Error: {close_result.retcode}")

# ==========================================
# MAIN LOOP
# ==========================================
print("\n--- RUNNING TEST TRADE ---")
# We force a BUY right away so you can see it work!
place_trade("BUY")

print("\n--- STARTING MONITOR LOOP ---")
print(f"Watching open trades. Will auto-close at ${PROFIT_TARGET_USD} profit...")
print("Press Ctrl+C in this terminal to stop the bot.\n")

try:
    while True:
        monitor_trades()
        time.sleep(1) # Check every 1 second
except KeyboardInterrupt:
    print("\nShutting down bot.")
    mt5.shutdown()