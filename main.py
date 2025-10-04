from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
import os
from kiteconnect import KiteConnect
from dotenv import load_dotenv

app = FastAPI(title="Zerodha KiteConnect Free Tier API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

load_dotenv()

# Zerodha KiteConnect Configuration
API_KEY = os.environ.get("API_KEY")
API_SECRET = os.environ.get("API_SECRET")
ACCESS_TOKEN = os.environ.get("ACCESS_TOKEN")

# Initialize KiteConnect
kite = KiteConnect(api_key=API_KEY)

# Session storage
session_data = {"access_token": ACCESS_TOKEN}
if ACCESS_TOKEN:
    kite.set_access_token(ACCESS_TOKEN)

@app.get("/")
async def root():
    return {
        "message": "Zerodha KiteConnect Free Tier API",
        "note": "Works with free Zerodha account - no subscription needed!",
        "ui": "/ui",
        "login": "/login",
        "available_endpoints": {
            "profile": "/api/profile",
            "holdings": "/api/holdings",
            "positions": "/api/positions",
            "orders": "/api/orders"
        }
    }

@app.get("/login")
async def login():
    """Redirect to Zerodha login page"""
    try:
        login_url = kite.login_url()
        return RedirectResponse(url=login_url)
    except Exception as e:
        return {"error": str(e), "message": "Failed to generate login URL"}

@app.get("/callback")
async def callback(request_token: str = Query(...), status: str = Query(...)):
    """Handle Zerodha login callback"""
    try:
        if status != "success":
            raise HTTPException(status_code=400, detail="Login failed")

        data = kite.generate_session(request_token, api_secret=API_SECRET)
        access_token = data["access_token"]
        kite.set_access_token(access_token)
        session_data["access_token"] = access_token

        html = f"""
        <html>
        <head><title>Login Success</title></head>
        <body>
            <h1>Login Successful!</h1>
            <p>Access Token (save for next time):</p>
            <pre>{access_token}</pre>
            <button onclick="navigator.clipboard.writeText('{access_token}'); alert('Copied!')">
                Copy Token
            </button>
            <a href="/ui"><button>Go to Dashboard</button></a>
        </body>
        </html>
        """
        return HTMLResponse(content=html)
    except Exception as e:
        return HTMLResponse(f"<h1>Error: {str(e)}</h1>", status_code=500)

@app.get("/api/profile")
async def get_profile():
    try:
        if session_data.get("access_token"):
            kite.set_access_token(session_data["access_token"])
        return kite.profile()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/api/holdings")
async def get_holdings():
    try:
        if session_data.get("access_token"):
            kite.set_access_token(session_data["access_token"])
        return {"holdings": kite.holdings()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/api/positions")
async def get_positions():
    try:
        if session_data.get("access_token"):
            kite.set_access_token(session_data["access_token"])
        return kite.positions()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/api/orders")
async def get_orders():
    try:
        if session_data.get("access_token"):
            kite.set_access_token(session_data["access_token"])
        return {"orders": kite.orders()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/api/search-and-buy")
async def search_and_buy(query: str = Query(..., min_length=2)):
    """
    Search for a stock by name or symbol and provide redirect URL to Kite web app
    """
    try:
        instruments = kite.instruments("NSE")
        query_lower = query.lower()
        stock = next(
            (inst for inst in instruments
             if query_lower in inst["tradingsymbol"].lower() or query_lower in inst["name"].lower()),
            None
        )
        if not stock:
            raise HTTPException(status_code=404, detail="Stock not found")
        
        # Redirect URL to stock detail page on Kite
        stock_url = "https://kite.zerodha.com/dashboard"
        
        return {
            "symbol": stock["tradingsymbol"],
            "name": stock["name"],
            "exchange": stock["exchange"],
            "instrument_type": stock["instrument_type"],
            "lot_size": stock["lot_size"],
            "token": stock["instrument_token"],
            "stock_url": stock_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ui", response_class=HTMLResponse)
async def get_ui():
    html_content = """
    <html>
    <head>
        <title>Zerodha Free Tier Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 700px; margin: 40px auto; line-height: 1.6; }
            h1 { color: #1a73e8; }
            a { text-decoration: none; color: #1a73e8; }
            ul { padding-left: 20px; }
            li { margin-bottom: 8px; }
            .search-box { margin-top: 20px; }
            input[type=text] { padding: 8px; width: 70%; font-size: 16px; }
            button { padding: 8px 12px; font-size: 16px; cursor: pointer; background-color: #1a73e8; color: white; border: none; border-radius: 4px; }
            .result { margin-top: 20px; padding: 10px; border: 1px solid #ddd; border-radius: 6px; }
        </style>
    </head>
    <body>
        <h1>📊 Zerodha Free Tier Dashboard</h1>
        <p><a href="/login">Login to Kite</a></p>
        <ul>
            <li><a href="/api/profile" target="_blank">Profile</a></li>
            <li><a href="/api/holdings" target="_blank">Holdings</a></li>
            <li><a href="/api/positions" target="_blank">Positions</a></li>
            <li><a href="/api/orders" target="_blank">Orders</a></li>
        </ul>

        <div class="search-box">
            <h3>🔍 Search & Buy Stock</h3>
            <input type="text" id="stockQuery" placeholder="Enter stock name or symbol">
            <button onclick="searchStock()">Search & Buy</button>
            <div class="result" id="result"></div>
        </div>

        <script>
            async function searchStock() {
                const query = document.getElementById('stockQuery').value.trim();
                const resultDiv = document.getElementById('result');
                resultDiv.innerHTML = '';

                if (!query) {
                    resultDiv.innerHTML = '<span style="color:red;">Please enter a stock name or symbol</span>';
                    return;
                }

                try {
                    const res = await fetch(`/api/search-and-buy?query=${encodeURIComponent(query)}`);
                    if (!res.ok) {
                        const err = await res.json();
                        resultDiv.innerHTML = '<span style="color:red;">' + (err.detail || 'Error occurred') + '</span>';
                        return;
                    }

                    const data = await res.json();
                    resultDiv.innerHTML = `
                        <strong>${data.name} (${data.symbol})</strong><br>
                        Exchange: ${data.exchange}<br>
                        Type: ${data.instrument_type}<br>
                        Lot Size: ${data.lot_size}<br>
                        <button onclick="window.open('${data.stock_url}', '_blank')">View on Kite</button>
                    `;
                } catch (err) {
                    resultDiv.innerHTML = '<span style="color:red;">Failed to fetch data</span>';
                }
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)
