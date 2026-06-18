import os
import sys
import time
import MetaTrader5 as mt5

# =========================================================================
# 🔐 TERMINAL AUTHENTICATION & CONNECTION CREDENTIALS (MOCK DATA)
# =========================================================================
ACCOUNT_ID = 10000000              # Placeholder for testing Account ID
PASSWORD = "MOCK_PASSWORD_123"     # Placeholder for testing Password
SERVER = "EXNESS_MT5_SERVER"       # Placeholder for Broker Server Name

# Optional: Define absolute path if the MT5 terminal is installed in a custom directory
MT5_TERMINAL_PATH = "C:/Program Files/MetaTrader 5/terminal64.exe"

def check_terminal_connection():
    print("=" * 60)
    print("🔄 INITIALIZING METATRADER 5 CONNECTION TESTING UTILITY")
    print("=" * 60)
    
    # Try initializing normally; fallback to custom path if necessary
    initialized = mt5.initialize()
    if not initialized and os.path.exists(MT5_TERMINAL_PATH):
        print("ℹ️ Standard initialization failed. Attempting explicit path routing...")
        initialized = mt5.initialize(path=MT5_TERMINAL_PATH)

    if not initialized:
        print(f"❌ CRITICAL: Failed to initialize MT5 Library. Error Code: {mt5.last_error()}")
        return

    print("🔄 Establishing secure authentication tunnel with broker server...")
    time.sleep(1.5)  # Allow terminal background services to stabilize

    # Attempt secure login deployment
    authorized = mt5.login(login=ACCOUNT_ID, password=PASSWORD, server=SERVER)
    
    if authorized:
        account_info = mt5.account_info()
        if account_info is not None:
            print("\n" + "✅" * 20)
            print("🚀 CONNECTION ESTABLISHED SUCCESSFULLY!")
            print(f"👤 Operational Balance : {account_info.balance} {account_info.currency}")
            print(f"🏦 Broker Corporation : {account_info.company}")
            print("✅" * 20 + "\n")
        else:
            print("⚠️ Connected, but failed to retrieve account metrics.")
    else:
        # Diagnostic error classification engine
        error_code, error_message = mt5.last_error()
        print(f"\n❌ AUTHENTICATION FAILED. System Error Code: {error_code} ({error_message})")
        
        # Actionable diagnostic insights
        if error_code == -1:
            print("💡 DIAGNOSTIC TIP: Verify your broker server name string precisely. Watch for case sensitivity or extra whitespace characters.")
        elif error_code == 10005:
            print("💡 DIAGNOSTIC TIP: Network timeout or routing failure. Please verify internet connectivity or server availability status.")
        else:
            print("💡 DIAGNOSTIC TIP: Invalid credential payload. Double-check your Account ID and Trading Master Password.")
            
    # Safely release resource handles
    mt5.shutdown()
    print("=" * 60)
    print("🛑 Subsystem shut down gracefully. Communication handles released.")
    print("=" * 60)

if __name__ == "__main__":
    check_terminal_connection()