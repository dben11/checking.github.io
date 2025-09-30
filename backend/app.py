# app.py

from flask import Flask, jsonify, request
from web3 import Web3, HTTPProvider

app = Flask(__name__)

# --- Web3 Configuration and Constants ---

# A public Sepolia Testnet RPC URL for connectivity
SEPOLIA_RPC_URL = "https://sepolia.drpc.org" 

# The token the user 'receives' (USDT on Sepolia)
USDT_ADDRESS = Web3.to_checksum_address("0x7169d38820dfd117c3fa1f22a697dba58d90ba06")
USDT_DECIMALS = 6
USDT_TICKER = "USDT"

# The token the user 'sells' ($WLFI) - Contract address is an arbitrary placeholder
# In a real project, you would deploy this contract and use its address.
WLFI_ADDRESS = Web3.to_checksum_address("0x1111111111111111111111111111111111111111")
WLFI_DECIMALS = 18 # Standard for many tokens
WLFI_TICKER = "WLFI"

# A simple ERC-20 ABI to interact with basic token functions (like decimals, balance)
# We only need 'balanceOf' for this demo.
ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function",
    },
]

# --- Web3 Initialization ---
try:
    w3 = Web3(HTTPProvider(SEPOLIA_RPC_URL))
    if w3.is_connected():
        print("✅ Web3 connected successfully to Sepolia Testnet!")
    else:
        print("❌ Web3 connection failed. Check RPC URL or network status.")
except Exception as e:
    print(f"An error occurred during Web3 initialization: {e}")
    w3 = None

# --- Utility Functions ---

@app.route('/') 
def home():
    """A simple health check endpoint."""
    return jsonify({
        "status": "online",
        "web3_connected": w3.is_connected() if w3 else False
    })


def get_token_balance(token_address, wallet_address, decimals):
    """
    Retrieves the balance of a given token for a wallet address.
    
    Args:
        token_address (str): The contract address of the token.
        wallet_address (str): The address to check the balance for.
        decimals (int): The number of decimals the token uses.
        
    Returns:
        float: The human-readable token balance.
    """
    if not w3 or not w3.is_connected():
        return 0.0

    try:
        token_contract = w3.eth.contract(address=token_address, abi=ERC20_ABI)
        raw_balance = token_contract.functions.balanceOf(wallet_address).call()
        # Convert raw balance (wei-like) to a human-readable format
        human_readable_balance = raw_balance / (10 ** decimals)
        return human_readable_balance
    except Exception as e:
        # This will catch errors like invalid addresses, or placeholder addresses
        # that don't have a contract deployed.
        print(f"Error fetching balance for {token_address}: {e}")
        return 0.0

# --- API Endpoints ---

@app.route('/api/balance/<wallet_address>', methods=['GET'])
def get_balance(wallet_address):
    """
    API to fetch the WLFI balance for a given wallet address.
    """
    if not w3 or not w3.is_connected():
        return jsonify({"error": "Web3 is not connected."}), 503

    try:
        # The wallet address from the front-end will be passed here
        checksum_address = Web3.to_checksum_address(wallet_address)
        
        # 1. Get WLFI balance (SIMULATED - because WLFI doesn't exist yet)
        # We will hardcode a balance for a nice demo experience
        if checksum_address == "0x1234567890123456789012345678901234567890": 
            wlfi_balance = 1500.75 
        else:
            # In a real app, this would call get_token_balance(WLFI_ADDRESS, ...)
            wlfi_balance = 0.0 
        
        # 2. Get USDT balance (REAL)
        # For a real user, this will return 0 unless they have Sepolia USDT
        usdt_balance = get_token_balance(USDT_ADDRESS, checksum_address, USDT_DECIMALS)
        
        return jsonify({
            "wallet_address": checksum_address,
            "wlfi_balance": f"{wlfi_balance:.2f}",
            "usdt_balance": f"{usdt_balance:.2f}",
            "wlfi_ticker": WLFI_TICKER,
            "usdt_ticker": USDT_TICKER,
        })
        
    except ValueError:
        return jsonify({"error": "Invalid wallet address format."}), 400
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500


@app.route('/api/quote', methods=['POST'])
def get_quote():
    """
    API to simulate getting an exchange rate quote (WLFI -> USDT).
    """
    data = request.get_json()
    sell_amount = data.get('sell_amount', 0.0)
    
    try:
        sell_amount = float(sell_amount)
    except ValueError:
        return jsonify({"error": "Invalid sell_amount provided."}), 400

    # --- Exchange Logic Simulation ---
    # In a real DEX, you would call the Uniswap/Sushiswap Router contract
    # to get the exact amount of 'token_out' for 'amount_in'.
    # e.g., router.functions.getAmountsOut(amount_in, path).call()

    # For this demo, we'll assume a fixed, slightly volatile exchange rate.
    
    # 1 WLFI = 0.98 USDT (a stable rate for a stablecoin pair)
    EXCHANGE_RATE = 0.98345 
    
    # Apply a small "slippage" or "fee" simulation (e.g., 0.3%)
    FEE = 0.997 
    
    amount_received = sell_amount * EXCHANGE_RATE * FEE
    
    # --- Exchange Details (Simulated Gas/Slippage) ---
    quote_details = {
        "sell_token": WLFI_TICKER,
        "receive_token": USDT_TICKER,
        "sell_amount": f"{sell_amount:.2f}",
        "receive_amount": f"{amount_received:.6f}",
        "exchange_rate": f"1 {WLFI_TICKER} = {EXCHANGE_RATE * FEE:.6f} {USDT_TICKER}",
        "gas_estimate_eth": "0.005", # Simulated gas cost
        "min_receive_amount": f"{(amount_received * 0.995):.6f}", # Simulated 0.5% slippage tolerance
    }
    
    return jsonify(quote_details)

if __name__ == '__main__':
    # NOTE: In a production environment, never run with debug=True
    app.run(debug=True)