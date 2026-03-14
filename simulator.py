import yfinance as yf

balance = 100000
shares = 0
symbol = "RELIANCE.NS"

while True:
    stock = yf.Ticker(symbol)
    price = round(stock.history(period="1d")["Close"].iloc[-1], 2)

    print("\n--- LIVE STOCK SIMULATOR ---")
    print("Stock:", symbol)
    print("Live Price:", price)
    print("Balance:", balance)
    print("Shares:", shares)

    choice = input("\nBuy / Sell / Exit: ").lower()

    if choice == "buy":
        qty = int(input("How many shares? "))
        cost = qty * price

        if cost <= balance:
            balance -= cost
            shares += qty
            print("Bought successfully!")
        else:
            print("Not enough balance!")

    elif choice == "sell":
        qty = int(input("How many shares? "))

        if qty <= shares:
            balance += qty * price
            shares -= qty
            print("Sold successfully!")
        else:
            print("Not enough shares!")

    elif choice == "exit":
        print("Simulation ended.")
        break
