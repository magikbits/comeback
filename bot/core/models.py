class OrderRequest:
    """
    A standard object representing an intent to buy/sell.
    Strategies create these, and Brokers consume them.
    """
    def __init__(self, symbol, quantity, direction, order_type='MARKET', price=None):
        self.symbol = symbol
        self.quantity = quantity
        self.direction = direction  # 'BUY' or 'SELL'
        self.order_type = order_type # 'MARKET' or 'LIMIT'
        self.price = price

    def __str__(self):
        return f"OrderRequest({self.direction} {self.quantity} {self.symbol} @ {self.order_type})"
