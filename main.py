import yfinance as yf
from file_utils import dump_json, read_json
import os

def main():
    print("Use commands such as buy, sell or list.")
    print("The default wallet is selected.")

    selected_wallet_id = 1

    while True:
        data = read_data()
        command = input(":")
        args = command.split(" ")
        if args[0] == "buy":
            usage = "buy <ticker> <amount>"
            if len(args) < 3:
                print(usage)
            else:
                if args[1].isdigit() is False and is_float(args[2]) is True:
                    print("correct")
                    buy_stock(data, selected_wallet_id, args[1], float(args[2]))
                else:
                    print(usage)
        elif args[0] == "sell":
            usage = "sell <ticker> <amount>"
            if len(args) < 3:
                print(usage)
            else:
                if args[1].isdigit() is False and is_float(args[2]) is True:
                    print("correct")
                    sell_asset(data, selected_wallet_id, args[1], float(args[2]))
        elif args[0] == "list":
            usage = "list <wallets>"
            if len(args) < 2:
                print(usage)
            else:
                if args[1] == "wallets":
                    list_wallets(data)
                else:
                    print(usage)
        elif args[0] == "create":
            usage = "create <name> <initial_balance>"
            if len(args) < 3:
                print(usage)
            else:
                if args[2].isdigit():
                    create_wallet(data, args[1], int(args[2]))
                else:
                    print(usage)
        elif args[0] == "select":
            usage = "select <walletID>"
            if len(args) < 2:
                print(usage)
            else:
                if args[1].isdigit():
                    wallet = get_wallet(data, int(args[1]))
                    if wallet:
                        print(f"Selected wallet: {wallet['name']}")
                        selected_wallet_id = int(args[1])
                    else:
                        print("Wallet not found.")
                else:
                    print(usage)
        elif args[0] == "get":
            usage = "get <price> <ticker>"
            if len(args) < 3:
                print(usage)
            else:
                if args[1] == "price":
                    if not args[2].isdigit():
                        price = get_price(args[2])
                        if price:
                            print(f"{args[2].upper()}: {price:.2f} USD")
                        else:
                            print("No price found for that ticker.")
                    else:
                        print(usage)
                else:
                    print(usage)
        elif args[0] == "exit":
            break
        else:
            print("error")


def buy_stock(data, wallet_id, ticker, quantity):
    wallet = get_wallet(data, wallet_id)
    if not wallet:
        print("Wallet not found.")
        return

    crypto = is_crypto(ticker)

    if not crypto and not float(quantity).is_integer():
        print(f"Cannot buy fractional shares of {ticker.upper()}. Stocks must be whole numbers.")
        return

    price = get_price(ticker)
    if price is None:
        print("No price found for that ticker.")
        return

    total_cost = price * quantity
    if wallet['balance'] < total_cost:
        print("Not enough balance.")
        return

    wallet['balance'] -= total_cost
    wallet['total_invested'] += total_cost

    entry_list = wallet['cryptos'] if crypto else wallet['stocks']
    ticker_upper = ticker.upper()


    for asset in entry_list:
        if asset['ticker'] == ticker_upper:

            old_qty = asset['quantity']
            old_price = asset['average_price']

            new_qty = old_qty + quantity
            new_price = ((old_price * old_qty) + (price * quantity)) / new_qty
            asset['quantity'] = new_qty
            asset['average_price'] = new_price
            kind = "crypto" if crypto else "stock"
            print(f"Bought {quantity} {ticker_upper}, updated {kind} to {new_qty} units @ {new_price:.2f} USD")
            refresh_wallets(data)
            return

    entry_list.append({'ticker': ticker_upper, 'quantity': quantity, 'average_price': price})
    kind = "crypto" if crypto else "stock"
    print(f"Bought {quantity} {ticker_upper} for ${price:.2f} per unit ({kind}).")
    refresh_wallets(data)


def sell_asset(data, wallet_id, ticker, quantity):
    wallet = get_wallet(data, wallet_id)
    if not wallet:
        print("Wallet not found.")
        return

    ticker = ticker.upper()
    crypto = is_crypto(ticker)
    asset_list = wallet['cryptos'] if crypto else wallet['stocks']

    for asset in asset_list:
        if asset['ticker'] == ticker and asset['quantity'] >= quantity:
            price = get_price(ticker)
            if price is None:
                print("No price found for that ticker.")
                return

            total_revenue = price * quantity
            wallet['balance'] += total_revenue
            asset['quantity'] -= quantity
            if asset['quantity'] == 0:
                asset_list.remove(asset)
            kind = "crypto" if crypto else "stock"
            print(f"Sold {quantity} {ticker} for ${price:.2f} per unit ({kind}).")
            refresh_wallets(data)
            return

    print(f"Not enough {'cryptos' if crypto else 'stocks'} to sell.")


def refresh_wallets(data):
    dump_json("data.json", data)

def create_wallet(data, name, initial_balance):
    wallet = {
        'ID': len(data) + 1,
        'name': name,
        'stocks': [],
        'cryptos': [],
        'balance': initial_balance,
        'total_invested': 0
    }
    data.append(wallet)
    dump_json("data.json", data)
    return wallet


def get_wallet(data, wallet_id):
    for wallet in data:
        if wallet['ID'] == wallet_id:
            return wallet
    return None

def list_wallets(data):
    if len(data) == 0:
        print("No wallets available.")
        return

    for wallet in data:
        print(f"{wallet['ID']}: {wallet['name']} – balance: {wallet['balance']:.2f} USD")

        if wallet['stocks']:
            print("  Stocks owned:")
            for stock in wallet['stocks']:
                price = stock['average_price']
                price_now = get_price(stock['ticker'])
                total_value = round(stock['quantity'] * price_now, 2)
                pnl = round((price_now - price) * stock['quantity'], 2)
                pnl_percent = (price_now - price) / price * 100
                print(f"    {stock['quantity']} x {stock['ticker']} @ {price:.2f} – value: {total_value:.2f} USD - pnl: {pnl_percent:.2f}% | {pnl:.2f} USD")

        if wallet['cryptos']:
            print("  Cryptos owned:")
            for crypto in wallet['cryptos']:
                price = crypto['average_price']
                price_now = get_price(crypto['ticker'])
                total_value = round(crypto['quantity'] * price_now, 2)
                pnl = round((price_now - price) * crypto['quantity'], 2)
                pnl_percent = (price_now - price) / price * 100
                print(f"    {crypto['quantity']} x {crypto['ticker']} @ {price:.2f} – value: {total_value:.2f} USD - pnl: {pnl_percent:.2f}% | {pnl:.2f} USD")

def get_price(ticker):
    stock = yf.Ticker(ticker)
    stock_data = stock.history(period="1d")
    if not stock_data.empty:
        return stock_data['Close'].iloc[-1]
    else:
        return None

def read_data():
    if not os.path.exists("data.json"):
        data = []
        return data

    loaded_data = read_json("data.json")
    data = loaded_data if loaded_data else []
    return data

def is_crypto(ticker):
    info = yf.Ticker(ticker).info
    return info.get("quoteType") == "CRYPTOCURRENCY"

def is_float(value):
    try:
        float(value)
        return True
    except ValueError:
        return False


main()